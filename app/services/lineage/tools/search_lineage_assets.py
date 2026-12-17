# Copyright [2025] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

import re  # noqa: I001 # Baseline

from difflib import get_close_matches
from typing import Any, Dict, List, Optional, Annotated  # noqa: UP035 # Baseline
from pydantic import Field

from fastmcp.tools import ToolResult
from app.services.lineage.models.lineage_asset import QualityScore
from app.services.lineage.models.search_lineage_assets import (
    SearchLineageAssetsRequest,
    SearchLineageAssetsResponse,
    SENTINEL_NO_QUALITY_VALUE,
)

from app.core.registry import service_registry
from app.services.constants import LINEAGE_BASE_ENDPOINT
from app.services.lineage.constants import (
    SERVICE_UNAVAILABLE_FLAG,
    SERVICE_UNAVAILABLE_MESSAGE,
)
from app.services.lineage.ldf_guide import LDF_SEARCH_GUIDE
from app.services.lineage.utils import (
    graph_to_ldf,
    handle_500_error,
    search_lineage_assets_tool_result,
)
from app.services.stubs import caller_context, trigger_interrupt_with_ui
from app.shared.exceptions.base import ExternalAPIError, ServiceError, ValidationError
from app.shared.logging import LOGGER, auto_context
from app.shared.utils.tool_helper_service import tool_helper_service
from app.shared.utils.helpers import verify_dates
from app.shared.ui_message.ui_message_context import ui_message_context


def _has_quality_value(value: Optional[float]) -> bool:  # noqa: UP045 # Baseline
    """
    Check if a data quality value was explicitly provided by the user.

    Args:
        value: The data quality value to check

    Returns:
        bool: True if a valid quality value was provided, False if it's the sentinel value
    """
    return value is not None and value != SENTINEL_NO_QUALITY_VALUE


def _check_input_parameters(  # noqa: PLR0913 # Baseline
    name_query,  # noqa: ANN001 # Baseline
    is_operational,  # noqa: ANN001 # Baseline
    tag,  # noqa: ANN001 # Baseline
    data_quality_operator,  # noqa: ANN001 # Baseline
    data_quality_value,  # noqa: ANN001 # Baseline
    business_term,  # noqa: ANN001 # Baseline
    business_classification,  # noqa: ANN001 # Baseline
    technology_name,  # noqa: ANN001 # Baseline
    asset_type,  # noqa: ANN001 # Baseline
    dsd_id,  # noqa: ANN001 # Baseline
    dsd_name,  # noqa: ANN001 # Baseline
) -> bool:
    """
    Checks if at least one parameter is added and does an interrupt.
    Args:
        name_query (str): Search text for asset names - exact matches appear first, followed by partial matches
        is_operational (Optional[bool]): Filters assets based on whether the asset has asset type which belongs to the operational asset types.
        tag (Optional[str]): Filters assets by tags.
        data_quality_operator (Optional): a comparison operator for quality score (greater, lesser, or symbols like >, <, <=). The accepted values are:
            1) equals
            2) greater_than
            3) greater_than_or_equal
            4) less_than
            5) less_than_or_equal
        data_quality_value (Optional[float]): a numerical value assotiated with quality score.
        business_term (Optional[str]): Business term provided by the user.
        business_classification (Optional[str]): Business classification provided by the user.
        technology_name (str): Fill this optional value ONLY with the name of technology passed by the user.
        asset_type (str): Fill this optional value ONLY with the type of asset passed by the user.
        dsd_id (str): Fill this optional value ONLY with the ID of Data Source Definition passed by the user.
        dsd_name (str): Fill this optional value ONLY with the name of Data Source Definition passed by the user.
    Returns:
        bool : true if user did not pass at least one parameter
    """
    if not _has_search_criteria(
        name_query,
        is_operational,
        tag,
        data_quality_operator,
        data_quality_value,
        business_term,
        business_classification,
        technology_name,
        asset_type,
        dsd_id,
        dsd_name,
    ):
        name_query = None
        name_query = trigger_interrupt_with_ui(
            "search_lineage_assets",
            "You have not provided anything to search for. Please provide the name of the asset you are searching for",
        )
        # Use regex to check if name_query is empty or contains only asterisks and whitespace
        return not name_query or re.match(r"^[*\s]*$", name_query) is not None

    return False


def _has_search_criteria(  # noqa: PLR0913 # Baseline
    name_query: str = "*",
    is_operational: Optional[bool] = None,  # noqa: UP045 # Baseline
    tag: Optional[str] = None,  # noqa: UP045 # Baseline
    data_quality_operator: Optional[str] = None,  # noqa: UP045 # Baseline
    data_quality_value: Optional[float] = None,  # noqa: UP045 # Baseline
    business_term: Optional[str] = None,  # noqa: UP045 # Baseline
    business_classification: Optional[str] = None,  # noqa: UP045 # Baseline
    technology_name: str = "",
    asset_type: str = "",
    dsd_id: str = "",
    dsd_name: str = "",
) -> bool:
    """
    Check if at least one search criterion was provided by the user.

    This function determines whether the user has provided any meaningful search criteria
    beyond the defaults. It's used to prompt the user if they haven't specified what to search for.

    Args:
        name_query (str): Search text for asset names
        is_operational (Optional[bool]): Filters assets based on operational status
        tag (Optional[str]): Filters assets by tags
        data_quality_operator (Optional[str]): Comparison operator for quality score
        data_quality_value (Optional[float]): Numerical value for quality score
        business_term (Optional[str]): Business term filter
        business_classification (Optional[str]): Business classification filter
        technology_name (str): Technology name filter
        asset_type (str): Asset type filter
        dsd_id (str): Data Source Definition ID filter
        dsd_name (str): Data Source Definition name filter

    Returns:
        bool: True if at least one search criterion is provided, False otherwise
    """
    # Check if name_query is different from default
    if name_query != "*":
        return True

    # Check if is_operational is different from default
    if is_operational is True:
        return True

    # Check if any of the optional parameters are not None
    if any(
        [
            tag is not None,
            data_quality_operator is not None,
            data_quality_value is not None,
            business_term is not None,
            business_classification is not None,
        ]
    ):
        return True

    # Check if any of the string parameters are not empty
    if any([technology_name != "", asset_type != "", dsd_id != "", dsd_name != ""]):  # noqa: SIM103 # Baseline
        return True

    # If we get here, all parameters are at their default values
    return False


def _create_asset_filter(name: str, values: list[str]):  # noqa: ANN202 # Baseline
    """
    Creates asset filter entry.

    Args:
        name (str): Name of the asset filter
        values (list[str]): List of values for the asset filter

    Returns:
        dict: Asset filter entry
    """
    return {"type": name, "values": values}


def _create_asset_filter_with_operator(name: str, values: list[str], operator: str):  # noqa: ANN202 # Baseline
    """
    Creates asset filter entry with operator.

    Args:
        name (str): Name of the asset filter
        values (list[str]): List of values for the asset filter
        operator (str): Operator for the asset filter

    Returns:
        dict: Asset filter entry
    """
    return {"type": name, "operator": operator, "values": values}


async def _call_search_lineage_assets(  # noqa: PLR0913 # Baseline
    name_query: str,
    technology_names: list[str] | None,
    asset_types: list[str] | None,
    is_operational: list[bool] | None,
    tag: list[str] | None,
    data_quality: QualityScore | None,
    business_terms: list[str] | None,
    business_classifications: list[str] | None,
    dsd_ids: list[str] | None,
    dsd_names: list[str] | None,
    dates: list[str] | None,
) -> Dict[str, Any]:  # noqa: UP006 # Baseline
    """
    This function returns search lineage assets response.

    Args:
        name_query (str): Search text for asset names - exact matches appear first, followed by partial matches
        technology_names (Optional[list[str]]): List of names of technologies.
        asset_types (Optional[list[str]]): List of types of assets.
        is_operational (Optional[list[bool]]): List with information if to filter assets based on whether the asset has asset type which belongs to the operational asset types.
        tag (Optional[list[str]]): List of tags.
        data_quality (Optional[QualityScore]): Quality score object.
        business_terms (Optional[list[str]]): List of business terms.
        business_classifications (Optional[list[str]]): List of business classifications.
        dsd_ids (Optional[list[str]]): List of Data Source Definition IDs.
        dsd_names (Optional[list[str]]): List of Data Source Definition names.

    Returns:
        dict[str, Any]: Response from the lineage service.

    Raises:
        ExternalAPIError: If the call finishes unsuccessfully
    """
    filters = []
    if technology_names:
        filters.append(_create_asset_filter("technology_name", technology_names))
    if asset_types:
        filters.append(_create_asset_filter("asset_type", asset_types))
    if is_operational:
        filters.append(_create_asset_filter("is_operational", is_operational))
    if tag:
        filters.append(_create_asset_filter("tag", tag))
    if data_quality:
        filters.append(
            _create_asset_filter_with_operator(
                "data_quality_score", [data_quality.value], data_quality.operator
            )
        )
    if business_terms:
        filters.append(_create_asset_filter("business_term", business_terms))
    if business_classifications:
        filters.append(
            _create_asset_filter("business_classification", business_classifications)
        )
    if dsd_ids:
        filters.append(_create_asset_filter("data_source_definition_asset_id", dsd_ids))
    if dsd_names:
        filters.append(
            _create_asset_filter("data_source_definition_asset_name", dsd_names)
        )

    payload = {
        "query": name_query,
        "filters": filters,
    }
    if dates:
        payload["lineage_version_datetimes"] = dates
    try:
        response = await tool_helper_service.execute_post_request(
            url=str(tool_helper_service.base_url)
            + LINEAGE_BASE_ENDPOINT
            + "/search_lineage_assets",
            json=payload,
            tool_name="search_lineage_assets",
        )
        return response
    except ExternalAPIError as e:
        return handle_500_error(
            e,
            lambda: {
                "lineage_assets": [],
                "total_count": 0,
                SERVICE_UNAVAILABLE_FLAG: True,
            },
        )


async def _get_lineage_technology_type(
    technology_type: str,
    filters_not_found: Optional[List[str]],  # noqa: UP006, UP045 # Baseline
) -> str:
    """
    Find technology type for filtering search_lineage_asset.

    Searches for technology types using llm.

    Args:
        technology_type (str): The name of the technology type
        filters_not_found (Optional[List[str]]): List of filters that could not be used

    Returns:
        str: The mapped name of technology type.

    Raises:
        ServiceError: If technology type was not found
    """

    params = {
        "order": "-name",
        "offset": 0,
        "limit": 100,
    }
    technology_types_list = await tool_helper_service.execute_get_request(
        url=str(tool_helper_service.base_url) + "/gov_lineage/v2/technologies",
        params=params,
        tool_name="search_lineage_assets",
    )
    technology_types = technology_types_list.get("technologies", [])
    if len(technology_types) == 0:
        raise ServiceError(
            f"Couldn't find any technology types with the name '{technology_type}'. No technology types available.",
            remediation_steps="Verify if technology name does not contain typos or do not pass technology type",
        )
    """
    closest_technology = chat_llm_request(
        lineage_get_proper_technology_from_list.format(list_of_technologies=technology_types,user_provided_technology=technology_type)
    )
    closest_technology_str = closest_technology.content if not isinstance(closest_technology, str) else closest_technology
    """

    closest_technology = get_close_matches(
        word=technology_type.lower(),
        possibilities=[
            tech_type.get("name", "").lower() for tech_type in technology_types
        ],
        n=1,
        cutoff=0.8,
    )

    if closest_technology:
        for words in technology_types:
            if str(words.get("name")).lower() == closest_technology[0].lower():
                return words.get("name")
    else:
        filters_not_found.append("technology_name")
    return ""


async def _get_lineage_asset_type(
    asset_type: str,
    filters_not_found: Optional[List[str]],  # noqa: UP006, UP045 # Baseline
) -> str:
    """
    Find asset type for filtering search_lineage_asset.

    Args:
        asset_type (str): The name of the asset type
        filters_not_found (Optional[List[str]]): List of filters that could not be used

    Returns:
        str: The mapped name of asset type.

    Raises:
        ServiceError: If asset type was not found
    """

    params = {
        "order": "-asset_type",
        "offset": 0,
        "limit": 100,
    }
    asset_types_list = await tool_helper_service.execute_get_request(
        url=str(tool_helper_service.base_url) + "/gov_lineage/v2/lineage_asset_types",
        params=params,
        tool_name="search_lineage_assets",
    )
    asset_types = asset_types_list.get("lineage_asset_types", [])

    if len(asset_types) == 0:
        raise ServiceError(
            "Couldn't find any asset types to filter by",
            remediation_steps="Pick another asset type or do not pass this value",
        )

    closest_name = get_close_matches(
        word=asset_type.lower(),
        possibilities=[name.lower() for name in asset_types],
        n=1,
        cutoff=0.8,
    )
    if closest_name:
        for asset_type_name in asset_types:
            if str(asset_type_name).lower() == closest_name[0].lower():
                return asset_type_name
        # If we found a close match but couldn't find it in asset_types (shouldn't happen, but just in case)
        raise ServiceError(
            f"Found a close match for '{asset_type}' but couldn't retrieve the asset type details",
            remediation_steps="Try to call this tool again",
        )
    if filters_not_found is not None:
        filters_not_found.append("asset_type")
    return ""


def _get_business_terms_or_classifications_payload(
    business: str,
    type: str,  # noqa: A002 # Baseline
) -> dict[str, Any]:
    """
    Creates a payload for searching business terms or classifications.

    Args:
        business (str): The business for which to create payload.
        type (str): The type of business terms or classifications to creat payload for.

    Returns:
        dict[str, Any]: The payload for searching business terms or classifications.
    """

    payload = {
        "query": {
            "bool": {
                "must": [
                    {"term": {"metadata.artifact_type": f"{type}"}},
                    {"gs_user_query": {"search_string": f"({business})"}},
                ]
            }
        }
    }

    return payload


async def _get_business_terms_or_classifications(business: str, type: str) -> list[str]:  # noqa: A002 # Baseline
    """
    Creates a list of business terms or classifications for a given business and type.

    Args:
        business (str): The business for which to retrieve the terms or classifications.
        type (str): The type of business terms or classifications to retrieve.

    Returns:
        list[str]: A list of business terms or classifications for the given business and type.
    """
    payload = _get_business_terms_or_classifications_payload(business, type)

    response = await tool_helper_service.execute_post_request(
        url=str(tool_helper_service.base_url) + "/v3/search",
        json=payload,
        tool_name="search_lineage_assets",
        params={"auth_cache": True, "tenant_scope": True},
    )
    name = ""
    business_id = ""
    list_of_names = [
        row["metadata"]["name"]
        for row in response["rows"]
        if "metadata" in row and "name" in row["metadata"]
    ]
    if len(list_of_names) == 0:
        # No results found
        return []
    # Always skipped as mcp has no UI and interrupts
    if len(list_of_names) > 1 and caller_context.get() != "mcp":
        printable_list = "\n".join(str(value) for value in list_of_names)
        res = trigger_interrupt_with_ui(
            "search_lineage_assets",
            f"Found more than one filter value fits the criteria. Which one did you mean?\n **{printable_list}**",
        )
    else:
        res = list_of_names[0]

    if response:
        closest_name = get_close_matches(
            word=res.lower(),
            possibilities=[name.lower() for name in list_of_names],
            n=1,
            cutoff=0.8,
        )
        for resp in response["rows"]:
            name = resp["metadata"]["name"]
            business_id = resp["entity"]["artifacts"]["global_id"]
            if name.lower() == closest_name[0].lower():
                return [business_id]

    return []


def _check_quality_filter(  # noqa: ANN202 # Baseline
    data_quality_operator,  # noqa: ANN001 # Baseline
    data_quality_value,  # noqa: ANN001 # Baseline
    filter_not_found_list,  # noqa: ANN001 # Baseline
):
    """
    Validate that data quality filter parameters are consistent.

    Both operator and value must be provided together, or neither should be provided.
    This is set by the model validator (search_lineage_assets.py) to work around
    MCP framework serialization of optional parameters.

    Args:
        data_quality_operator: Comparison operator for quality score
        data_quality_value: Numerical value for quality score
        filter_not_found_list: List to append error messages to
    """
    if bool(data_quality_operator) ^ _has_quality_value(data_quality_value):
        filter_not_found_list.append("data_quality")


def clean_str(val: Optional[str], default: str = "") -> str:  # noqa: UP045 # Baseline
    """Converts None or 'null' (case-insensitive) to a safe string."""
    if val is None:
        return default
    if isinstance(val, str) and val.strip().lower() == "null":
        return default
    return val.strip()


def _warn_about_unused_filters(filter_not_found_list: list[str]) -> None:
    """Show a UI message listing the filters that could not be applied."""
    if filter_not_found_list:
        ui_message_context.add_text_ui_message(
            tool_name="search_lineage_assets",
            text=f"We could not use filter(s): {', '.join(filter_not_found_list)}",
        )


def _prepare_cleaned_parameters(request: SearchLineageAssetsRequest) -> dict:
    """
    Extract and clean all string parameters from the request.

    Args:
        request: The search request containing parameters to clean

    Returns:
        dict: Dictionary containing cleaned parameter values
    """
    return {
        "tag": clean_str(request.tag),
        "data_quality_operator": clean_str(request.data_quality_operator),
        "business_term": clean_str(request.business_term),
        "business_classification": clean_str(request.business_classification),
        "technology_name": clean_str(request.technology_name),
        "asset_type": clean_str(request.asset_type),
        "dsd_id": clean_str(request.dsd_id),
        "dsd_name": clean_str(request.dsd_name),
    }


def _validate_dates(dates: Optional[str]) -> Optional[list]:  # noqa: UP045 # Baseline
    """
    Validate and verify the dates parameter.

    Args:
        dates: Optional ISO 8601 dates string

    Returns:
        Optional[list]: Verified dates list or None

    Raises:
        ServiceError: If dates parameter doesn't contain exactly 2 dates
    """
    if not dates:
        return None

    verified_dates = verify_dates(dates=dates)
    if verified_dates and len(verified_dates) != 2:  # noqa: PLR2004 # Baseline
        raise ValidationError(
            f"dates parameter must contain exactly 2 ISO 8601 dates, got {len(verified_dates)} dates",
            remediation_steps="Pass two dates with ISO-8601 format",
        )
    return verified_dates


async def _prepare_search_filters(
    request: SearchLineageAssetsRequest, params: dict, filter_not_found_list: list
) -> dict:
    """
    Prepare all search filters for the lineage assets search.

    Args:
        request: The search request
        params: Cleaned parameters dictionary
        filter_not_found_list: List to collect filters that were not found

    Returns:
        dict: Dictionary containing all prepared filters
    """
    _check_quality_filter(
        params["data_quality_operator"],
        request.data_quality_value,
        filter_not_found_list,
    )

    # Prepare data quality filter
    data_quality = None
    if params["data_quality_operator"] and _has_quality_value(
        request.data_quality_value
    ):
        data_quality = QualityScore(
            operator=params["data_quality_operator"],
            value=str(request.data_quality_value),
        )

    # Prepare technology filter
    technology_filter = None
    if params["technology_name"]:
        technology_filter = await _get_lineage_technology_type(
            params["technology_name"], filter_not_found_list
        )

    technology_names = [technology_filter] if technology_filter else None

    # Prepare asset types filter
    asset_types = None
    if request.asset_type:
        asset_type = await _get_lineage_asset_type(
            params["asset_type"], filter_not_found_list
        )
        asset_types = [asset_type]

    # Prepare simple filters
    is_operational_list = [request.is_operational] if request.is_operational else None
    tag_list = [params["tag"]] if params["tag"] else None

    # Prepare business terms filter
    business_terms = None
    if params["business_term"]:
        business_terms = await _get_business_terms_or_classifications(
            params["business_term"], "glossary_term"
        )

    # Prepare business classifications filter
    business_classifications = None
    if params["business_classification"]:
        business_classifications = await _get_business_terms_or_classifications(
            params["business_classification"], "classification"
        )

    # Prepare DSD filters
    dsd_ids = [params["dsd_id"]] if params["dsd_id"] else None
    dsd_names = [params["dsd_name"]] if params["dsd_name"] else None

    return {
        "data_quality": data_quality,
        "technology_names": technology_names,
        "asset_types": asset_types,
        "is_operational_list": is_operational_list,
        "tag_list": tag_list,
        "business_terms": business_terms,
        "business_classifications": business_classifications,
        "dsd_ids": dsd_ids,
        "dsd_names": dsd_names,
    }


async def _search_lineage_assets(
    request: SearchLineageAssetsRequest,
) -> SearchLineageAssetsResponse:

    LOGGER.info(
        f"search_lineage_assets called with name_query={request.name_query}, technology_name={request.technology_name}, asset_type={request.asset_type}, dsd_id={request.dsd_id}, dsd_name={request.dsd_name}"
    )

    # Clean all string parameters
    params = _prepare_cleaned_parameters(request)

    # Validate dates parameter
    verified_dates = _validate_dates(request.dates)

    # Check if at least one parameter is provided
    if _check_input_parameters(
        request.name_query,
        request.is_operational,
        params["tag"],
        params["data_quality_operator"],
        request.data_quality_value,
        params["business_term"],
        params["business_classification"],
        params["technology_name"],
        params["asset_type"],
        params["dsd_id"],
        params["dsd_name"],
    ):
        return SearchLineageAssetsResponse(response_is_complete=True)

    # Prepare filters
    filter_not_found_list = []
    filters = await _prepare_search_filters(request, params, filter_not_found_list)

    # Execute search
    response = await _call_search_lineage_assets(
        request.name_query,
        filters["technology_names"],
        filters["asset_types"],
        filters["is_operational_list"],
        filters["tag_list"],
        filters["data_quality"],
        filters["business_terms"],
        filters["business_classifications"],
        filters["dsd_ids"],
        filters["dsd_names"],
        verified_dates,
    )

    # Check if service is unavailable (500 error)
    if response.get(SERVICE_UNAVAILABLE_FLAG):
        return SearchLineageAssetsResponse(
            success=False,
            error=SERVICE_UNAVAILABLE_MESSAGE,
        )

    # Process results
    lineage_assets = response.get("lineage_assets", [])
    response_count = response.get("total_count", 0)
    response_is_complete = response_count <= 10  # noqa: PLR2004 # Baseline

    _warn_about_unused_filters(filter_not_found_list)

    # Map search response to LDF format: wrap assets under assets_in_view key
    # (graph_to_ldf expects assets_in_view + edges_in_view).
    # With no assets the converter would return an empty graph skeleton, so skip it.
    ldf_text = None
    if lineage_assets:
        ldf_text = graph_to_ldf({"assets_in_view": lineage_assets, "edges_in_view": []})

    return SearchLineageAssetsResponse(
        lineage_graph=ldf_text,
        response_is_complete=response_is_complete,
    )


@service_registry.tool(
    name="search_lineage_assets",
    annotations={
        "readOnlyHint": True,
        "title": "Search and Filter Lineage Assets by Multiple Criteria",
    },
    tags={"lineage"},
    description="""Use this tool when you need to search for assets in the Lineage system based on name and optional filters.

This tool finds lineage assets matching the provided name query, with filtering by technology name, asset type, and Data Source Definition (DSD). Results are sorted by relevance, with exact matches first.
Use filters only if user mentions them. Try to find the best match for filters.
Do not shorten the results.
If user did not specify a filter do not send 'null' as string - use None or '' instead.

**REQUIRED FIRST STEP**: Searches for assets by name and returns their lineage IDs.
This tool MUST be called before get_lineage_graph when you have asset names, partial names, search patterns or any other identifier that is not a lineage ID.
It converts human-readable asset names into the lineage IDs (64-character hexadecimal or UUID format, depending on the deployment) required by get_lineage_graph.
User can ask to compare the state of the asset between two versions returned by list_lineage_versions - use the dates fields then. Otherwise the dates field should be none.

Workflow:
1. Call this tool with asset name -> get the lineage ID from the ID: section of the results
2. Pass the lineage ID to get_lineage_graph -> get lineage graph

Returns: Two text blocks:
- 1st block: Matching assets in LDF (Lineage Data Format) as raw text, with full metadata. The text `No lineage assets found` is returned instead when nothing matched.
- 2nd block: `response_is_complete: true|false` - whether all results are included

Notes:
- Returns `No lineage assets found` if no query or filters are provided
- Use None or empty string for unspecified optional filters (not "null" string)
- Apply filters only when explicitly mentioned by the user
- If user wants related assets call get_lineage_graph after this tool
"""
    + LDF_SEARCH_GUIDE,
)
@auto_context
async def search_lineage_assets(  # noqa: PLR0913 # Baseline
    name_query: Annotated[
        str,
        Field(
            description="Search pattern for asset names. Use '*' to match all assets. Exact matches are prioritized over partial matches"
        ),
    ],
    is_operational: Annotated[
        Optional[bool],  # noqa: UP045 # Baseline
        Field(description="Filter for operational asset types only. Default: False"),
    ] = None,
    tag: Annotated[
        Optional[str], Field(description="Filter assets by specific tag")  # noqa: UP045 # Baseline
    ] = None,
    data_quality_operator: Annotated[
        Optional[str],  # noqa: UP045 # Baseline
        Field(
            description="Comparison operator for data quality score ('equals', 'greater_than', 'greater_than_or_equal', 'less_than', 'less_than_or_equal')"
        ),
    ] = None,
    data_quality_value: Annotated[
        Optional[float],  # noqa: UP045 # Baseline
        Field(
            description="Numerical threshold for data quality filtering (valid range: 0.0-100.0). Used with data_quality_operator. Note: The internal sentinel value -0.01 is reserved and automatically set when no value is provided"
        ),
    ] = None,
    business_term: Annotated[
        Optional[str], Field(description="Filter by business glossary term")  # noqa: UP045 # Baseline
    ] = None,
    business_classification: Annotated[
        Optional[str], Field(description="Filter by business classification")  # noqa: UP045 # Baseline
    ] = None,
    technology_name: Annotated[
        Optional[str],  # noqa: UP045 # Baseline
        Field(
            description="Filter by technology name (e.g., 'PostgreSQL'). Only use when explicitly specified by user"
        ),
    ] = None,
    asset_type: Annotated[
        Optional[str],  # noqa: UP045 # Baseline
        Field(
            description="Filter by asset type (e.g., 'Table', 'Column'). Only use when explicitly specified by user"
        ),
    ] = None,
    dsd_id: Annotated[
        Optional[str],  # noqa: UP045 # Baseline
        Field(
            description="Filter by Data Source Definition ID. Only use when explicitly specified by user"
        ),
    ] = None,
    dsd_name: Annotated[
        Optional[str],  # noqa: UP045 # Baseline
        Field(
            description="Filter by Data Source Definition name. Only use when explicitly specified by user"
        ),
    ] = None,
    dates: Annotated[
        Optional[str],  # noqa: UP045 # Baseline
        Field(
            description="ISO 8601 dates to validate if assets were available in that version. Used when comparing versions"
        ),
    ] = None,
) -> ToolResult:
    """Wrapper for search_lineage_assets. Returns raw LDF text and completeness flag as text blocks."""

    request = SearchLineageAssetsRequest(
        name_query=name_query,
        is_operational=is_operational,
        tag=tag,
        data_quality_operator=data_quality_operator,
        data_quality_value=data_quality_value,
        business_term=business_term,
        business_classification=business_classification,
        technology_name=technology_name,
        asset_type=asset_type,
        dsd_id=dsd_id,
        dsd_name=dsd_name,
        dates=dates,
    )

    # Call the original search_lineage_assets function
    response = await _search_lineage_assets(request)
    return search_lineage_assets_tool_result(response)
