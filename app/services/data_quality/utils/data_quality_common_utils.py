# Copyright [2026] [IBM]  # noqa: INP001 # Baseline
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

# This file has been modified with the assistance of IBM Bob AI tool

import asyncio  # noqa: I001 # Baseline
from functools import partial  # noqa: F401 # Baseline
from typing import Any, Callable, Dict, List, Literal, Optional  # noqa: UP035 # Baseline

from app.shared.utils.helpers import convert_iso8601_to_human_readable


from app.services.constants import (
    CAMS_ASSETS_BASE_ENDPOINT,
    DATA_QUALITY_BASE_ENDPOINT,
    DATA_QUALITY_BASE_ENDPOINT_V3,
    GS_BASE_ENDPOINT,
)
from app.services.data_quality.models.data_quality import (
    DataQuality,
    DataQualityRule,
    SlaAssessmentSummary,
)

from app.services.tool_utils import (
    ENTITY_ASSETS_PROJECT_ID,
    METADATA_ARTIFACT_TYPE,
    find_asset_id,
    find_catalog_id,
    find_connection_id,
    find_project_id,
)
from app.shared.exceptions.base import ExternalAPIError, ServiceError
from app.shared.logging import LOGGER
from app.shared.utils.helpers import append_context_to_url, is_uuid_bool
from app.shared.utils.tool_helper_service import tool_helper_service

DATA_QUALITY_V3_BASE_URL = (
    str(tool_helper_service.base_url) + DATA_QUALITY_BASE_ENDPOINT_V3
)
DATA_QUALITY_V4_BASE_URL = (
    str(tool_helper_service.base_url) + DATA_QUALITY_BASE_ENDPOINT
)


async def resolve_id_or_name(identifier: str, finder_func: Callable, **kwargs) -> str:  # noqa: ANN003 # Baseline
    """
    Resolves an identifier to its UUID. If the identifier is already a UUID, returns it as-is.

    Args:
        identifier: The ID or name to resolve
        finder_func: Async function to call if identifier is not a UUID
        **kwargs: Keyword arguments to pass to finder_func

    Returns:
        str: The resolved UUID
    """
    if is_uuid_bool(identifier):
        return identifier
    return await finder_func(identifier, **kwargs)


def get_data_quality_rule_ui_url(project_id: str, data_quality_rule_id: str) -> str:
    """
    Constructs the UI URL for a data quality rule.

    Args:
        project_id (str): The ID of the project containing the data quality rule.
        data_quality_rule_id (str): The ID of the data quality rule.

    Returns:
        str: The UI URL for the data quality rule with context appended.
    """
    base_url = f"{tool_helper_service.ui_base_url}/data-quality/data-quality-rule/display/{data_quality_rule_id}?project_id={project_id}"
    return append_context_to_url(base_url)


GET_RELATIONSHIPS_URL = (
    str(tool_helper_service.base_url) + CAMS_ASSETS_BASE_ENDPOINT + "/get_relationships"
)
SET_RELATIONSHIPS_URL = (
    str(tool_helper_service.base_url) + CAMS_ASSETS_BASE_ENDPOINT + "/set_relationships"
)


async def _find_data_quality_rules(
    project_id: str,
    data_quality_rule_name: Optional[str] = None,  # noqa: UP045 # Baseline
    exact_match: Optional[bool] = False,  # noqa: UP045 # Baseline
) -> List[DataQualityRule]:  # noqa: UP006 # Baseline
    """
    Finds and returns the data quality rules within a project. The response is filtered by name if it is provided.

    Args:
        project_id (str): The ID of the project
        data_quality_rule_name (Optional[str]): The name of the data quality rule to search for.
        exact_match (Optional[bool]): If true, the exact match of the data quality rule name is done.

    Returns:
        List[DataQualityRule]: The list of the DataQualityRule objects.

    Raises:
        ToolProcessFailedError: If no data quality rule with the specified name is found in the project.
        ExternalServiceError: If the search service request fails.
    """

    params = {"auth_scope": "project", "auth_cache": True, "tenant_scope": True}
    payload = None
    if data_quality_rule_name:
        if exact_match:
            payload = {
                "query": {
                    "bool": {
                        "must": [
                            {"term": {"metadata.name.keyword": data_quality_rule_name}},
                            {"term": {METADATA_ARTIFACT_TYPE: "data_rule"}},
                            {"term": {ENTITY_ASSETS_PROJECT_ID: project_id}},
                        ]
                    }
                }
            }
        else:
            payload = {
                "query": {
                    "bool": {
                        "must": [
                            {
                                "match": {
                                    "metadata.name": {"query": data_quality_rule_name}
                                }
                            },
                            {"term": {METADATA_ARTIFACT_TYPE: "data_rule"}},
                            {"term": {ENTITY_ASSETS_PROJECT_ID: project_id}},
                        ]
                    }
                }
            }
    else:
        payload = {
            "query": {
                "bool": {
                    "must": [
                        {"term": {METADATA_ARTIFACT_TYPE: "data_rule"}},
                        {"term": {ENTITY_ASSETS_PROJECT_ID: project_id}},
                    ]
                }
            }
        }
    try:
        response = await tool_helper_service.execute_post_request(
            url=str(tool_helper_service.base_url) + GS_BASE_ENDPOINT,
            json=payload,
            params=params,
        )
    except ExternalAPIError as ese:
        LOGGER.error(
            "An unexpected exception occurs during finding data quality rules. (Cause=%s)",
            str(ese),
        )
        raise ServiceError(  # noqa: B904 # Baseline
            f"Finding data quality rules failed due to: {ese!s}",
            remediation_steps=(
                "Invoke the `get_container` tool with container_type 'project' to resolve the correct "
                "project_id from the project name (or `list_containers` to list the projects available "
                "to the user), then retry with that project_id. If the project_id is valid and the error "
                "persists, inform the user that the search service is currently unavailable."
            ),
        )

    response_dict: Dict[str, Any] = response if isinstance(response, dict) else {}  # noqa: UP006 # Baseline
    rows = response_dict.get("rows", [])
    data_quality_rules = []

    for row in rows:
        data_quality_rule_id = row.get("artifact_id")
        data_quality_rules.append(
            DataQualityRule(
                data_quality_rule_id=data_quality_rule_id,
                project_id=project_id,
                data_quality_rule_ui_url=get_data_quality_rule_ui_url(
                    project_id=project_id, data_quality_rule_id=data_quality_rule_id
                ),
                data_quality_rule_name=row["metadata"]["name"],
            )
        )

    return data_quality_rules


async def _find_data_quality_rule_id(
    data_quality_rule_name: str, project_id: str
) -> str:
    """
    Finds and returns the UUID of a data quality rule by searching for its name within a project.

    Args:
        data_quality_rule_name (str): The name of the data quality rule to search for.
        project_id (str): The unique identifier of the project

    Returns:
        str: The UUID of the found data quality rule.

    Raises:
        ToolProcessFailedError: If no data quality rule with the specified name is found in the project.
        ExternalServiceError: If the search service request fails.
    """

    data_quality_rules = await _find_data_quality_rules(
        project_id, data_quality_rule_name
    )
    if not data_quality_rules:
        raise ServiceError(
            f"Couldn't find any data quality rules with the name '{data_quality_rule_name}' in project with id '{project_id}'.",
            remediation_steps=(
                "Invoke the `list_data_quality_rules` tool for this project to get the exact names and IDs "
                "of the existing data quality rules, then retry with the correct rule name or ID."
            ),
        )
    return data_quality_rules[0].data_quality_rule_id


async def _retrieve_data_quality_id_for_asset(
    asset_id: str, container_id: str, container_type: Literal["project", "catalog"]
) -> str:
    """
    Find id of data quality for data asset

    Args:
        asset_id: str: Asset id
        container_id: str: Container id
        container_type: str: Container type (project or catalog)

    Returns:
        uuid.UUID: Unique identifier of the data quality asset.
    """

    params = {"wkc_asset_id": asset_id, f"{container_type.lower()}_id": container_id}

    LOGGER.info(
        "[DQ] Searching DQ asset for wkc_asset_id=%s, container_id=%s, type=%s",
        asset_id,
        container_id,
        container_type,
    )

    try:
        response = await tool_helper_service.execute_post_request(
            str(tool_helper_service.base_url)
            + DATA_QUALITY_BASE_ENDPOINT
            + "/search_dq_asset",
            params=params,
        )
    except ExternalAPIError:
        raise ServiceError(  # noqa: B904 # Baseline
            f"Tool get_data_quality_for_asset call finishes unsuccessfully. Asset {asset_id} from {container_type} {container_id} has no data quality information.",
            remediation_steps=(
                "Invoke the `search_asset` tool (or `get_asset_details` if the asset name is known) to "
                "resolve the correct asset_id, and the `get_container` tool to resolve the container_id "
                "and its container_type ('project' or 'catalog'), then retry. If the values are correct, "
                "the asset may not have been profiled or assessed yet; inform the user that it has no "
                "data quality information. If the error looks transient (for example a timeout or a "
                "5xx response), retry once before reporting it."
            ),
        )

    response_dict: Dict[str, Any] = response if isinstance(response, dict) else {}  # noqa: UP006 # Baseline
    dq_id = response_dict.get("id")
    if dq_id:
        return dq_id
    raise ServiceError(
        f"Tool get_data_quality_for_asset call finishes unsuccessfully. Invalid data: '{response}'",
        remediation_steps=(
            "Retry the request once. If it fails again, inform the user that the data quality "
            "service returned an unexpected response."
        ),
    )


def _ratio_to_percentage(ratio_str):  # noqa: ANN001, ANN202 # Baseline
    """
    Convert a ratio (0.0-1.0) to a percentage string with smart decimal formatting.

    Shows 1 decimal place if the hundredths place is 0 (e.g., 95.0, 98.5),
    otherwise shows 2 decimal places (e.g., 95.84, 83.38).
    This provides cleaner output while maintaining precision when needed.
    """
    value = float(ratio_str)
    percentage = value * 100
    # Round to 2 decimal places first to handle floating point precision
    rounded_percentage = round(percentage, 2)
    # Check if the value has a non-zero hundredths place
    # by checking if multiplying by 100 and taking modulo 10 gives a non-zero result
    if abs(rounded_percentage * 10 % 10) < 0.01:  # noqa: PLR2004 # Baseline
        return f"{rounded_percentage:.1f}"  # show up to 1 decimal
    return f"{rounded_percentage:.2f}"  # show up to 2 decimals


async def _retrieve_sla_from_cams(
    asset_id: str,
    container_id: str,
    container_type: Literal["project", "catalog"],
) -> Optional[SlaAssessmentSummary]:  # noqa: UP045 # Baseline
    """
    Extract SLA assessment information from CAMS asset response.

    Args:
        asset_id: Asset id
        container_id: Container id
        container_type: Container type (project or catalog)

    Returns:
        Optional[SlaAssessmentSummary]: SLA summary extracted from CAMS, or None if not found
    """
    try:
        cams_params = {f"{container_type.lower()}_id": container_id}

        cams_response = await tool_helper_service.execute_get_request(
            str(tool_helper_service.base_url)
            + CAMS_ASSETS_BASE_ENDPOINT
            + f"/{asset_id}",
            params=cams_params,
        )

        cams_dict: Dict[str, Any] = (  # noqa: UP006 # Baseline
            cams_response if isinstance(cams_response, dict) else {}
        )

        # Extract SLA data from entity.data_profile.attribute_quality
        entity = cams_dict.get("entity", {})
        data_profile = entity.get("data_profile", {})
        attribute_quality = data_profile.get("attribute_quality", {})

        # Extract SLA fields from attribute_quality
        slas_not_violated = attribute_quality.get("slas_not_violated", [])
        slas_violated = attribute_quality.get("slas_violated", [])
        total_slas = len(slas_not_violated) + len(slas_violated)
        total_violations = attribute_quality.get("total_dq_sla_violations", 0)
        last_assessment_date = attribute_quality.get("last_dq_sla_assessment_date")

        if total_slas > 0:
            LOGGER.info(
                "[DQ] Extracted SLA summary from CAMS: %d SLAs, %d violations",
                total_slas,
                total_violations,
            )
            # Convert ISO 8601 timestamp to human-readable format
            human_readable_time = None
            if last_assessment_date:
                human_readable_time = convert_iso8601_to_human_readable(
                    last_assessment_date
                )

            return SlaAssessmentSummary(
                matching_data_quality_slas=total_slas,
                total_data_quality_sla_violations=total_violations,
                last_assessment_time=human_readable_time,
            )
        LOGGER.info("[DQ] No SLA assessment data found in CAMS asset")
        return None

    except (KeyError, TypeError, AttributeError) as e:
        LOGGER.warning(
            "[DQ] Failed to extract SLA data from CAMS response structure: %s",
            str(e),
        )
        return None
    except Exception as e:
        LOGGER.warning(
            "[DQ] Unexpected error while fetching SLA summary from CAMS: %s",
            str(e),
        )
        return None


async def _retrieve_data_quality(
    data_quality_id: str,
    asset_id: str,
    container_id: str,
    container_type: Literal["project", "catalog"],
) -> DataQuality:
    """
    Retrieve data quality scores for a given data quality asset.

    Args:
        data_quality_id: str: Data quality asset id
        asset_id: str: Asset id
        container_id: str: Container id
        container_type: str: Container type (project or catalog)

    Returns:
        DataQuality: Data quality asset object
    """

    params = {"asset_id": data_quality_id, f"{container_type.lower()}_id": container_id}
    response = await tool_helper_service.execute_get_request(
        str(tool_helper_service.base_url) + DATA_QUALITY_BASE_ENDPOINT + "/scores",
        params=params,
    )

    response_dict: Dict[str, Any] = response if isinstance(response, dict) else {}  # noqa: UP006 # Baseline
    scores = [
        score
        for score in response_dict.get("scores", [])
        if score.get("status", "").lower() == "actual"
    ]
    if len(scores) == 0:
        raise ServiceError(
            "Tool get_data_quality_for_asset call finishes unsuccessfully. Data quality score not found.",
            remediation_steps=(
                "The asset has no current data quality score. Inform the user that data quality "
                "analysis needs to be run on this asset before scores are available. "
                "Do not retry the same request."
            ),
        )
    score = scores[0]

    dimension_scores = score.get("dimension_scores", [])

    # Build scores_by_dimension dictionary dynamically from all available dimension scores
    scores_by_dimension = {}
    for dimension in dimension_scores:
        dimension_name = dimension["dimension"].get("name", "").lower()
        if dimension_name:
            scores_by_dimension[dimension_name] = _ratio_to_percentage(
                dimension["score"]
            )

    report_url = (
        f"{tool_helper_service.ui_base_url}/data/catalogs/{container_id}/asset/{asset_id}/data-quality"
        if container_type == "catalog"
        else f"{tool_helper_service.ui_base_url}/projects/{container_id}/data-assets/{asset_id}/data-quality"
    )

    return DataQuality(
        overall=_ratio_to_percentage(score["score"]),
        scores_by_dimension=scores_by_dimension,
        report_url=report_url,
        sla_assessment_summary=None,
    )


async def get_data_quality_for_asset(
    asset_id_or_name: str,
    container_id_or_name: str,
    container_type: Literal["catalog", "project"],
    dimensions: Optional[List[str]] = None,  # noqa: UP006, UP045 # Baseline
) -> DataQuality:
    """
    Retrieve data quality metrics and information for a specific asset.

    REQUIRED: ALL THREE parameters are mandatory. Ask for any missing information:
    1. asset_id_or_name - The specific data asset name/ID (e.g., "CustomerTable") - REQUIRED
    2. container_id_or_name - The project or catalog name/ID (e.g., "AgentsDemo") - REQUIRED
    3. container_type - Either "project" or "catalog" - REQUIRED

    When asking for missing information:
    - If asset name is missing: Ask "Which asset would you like to check?"
    - If container is missing: Ask "Which project or catalog contains this asset?"
    - If container type is missing: Ask "Is this in a project or catalog?"
    - If user mentions "project" or "catalog", use that value directly

    Args:
        asset_id_or_name (str): The asset's UUID or name.
        container_id_or_name (str): The project or catalog's UUID or name.
        container_type (Literal["project", "catalog"]): Either "project" or "catalog".
        dimensions (Optional[List[str]]): List of dimension names to retrieve.
                                          Defaults to ['consistency', 'validity', 'completeness']

    Returns:
        DataQuality: Quality metrics including overall, dimension scores and report URL.

    Raises:
        ToolProcessFailedError: If the asset has no data quality information or data quality scores cannot be retrieved.
    """

    LOGGER.info(
        "[DQ] Calling get_data_quality_for_asset with asset_id_or_name=%s, container_id_or_name=%s, container_type=%s",
        asset_id_or_name,
        container_id_or_name,
        container_type,
    )
    # Resolve container ID
    container_id = await resolve_id_or_name(
        container_id_or_name,
        find_project_id if container_type == "project" else find_catalog_id,
    )

    # Resolve data asset ID
    asset_id = await resolve_id_or_name(
        asset_id_or_name,
        find_asset_id,
        container_id=container_id,
        container_type=container_type,
    )

    LOGGER.info("[DQ] Fetching data_quality_id for asset_id=%s", asset_id)
    data_quality_id = await _retrieve_data_quality_id_for_asset(
        asset_id=asset_id,
        container_id=container_id,
        container_type=container_type,
    )

    # Fetch SLA summary from CAMS asset
    sla_assessment_summary = await _retrieve_sla_from_cams(
        asset_id=asset_id,
        container_id=container_id,
        container_type=container_type,
    )

    LOGGER.info("[DQ] Fetching data quality for data_quality_id=%s", data_quality_id)
    data_quality = await _retrieve_data_quality(
        data_quality_id=data_quality_id,
        asset_id=asset_id,
        container_id=container_id,
        container_type=container_type,
    )

    # Add SLA assessment summary after retrieving data quality
    data_quality.sla_assessment_summary = sla_assessment_summary

    data_quality_model = DataQuality.model_validate(data_quality)

    return data_quality_model


async def _retrieve_data_quality_ids_for_assets_bulk(
    asset_ids: List[str],  # noqa: UP006 # Baseline
    container_id: str,
    container_type: Literal["project", "catalog"],
) -> Dict[str, Optional[str]]:  # noqa: UP006, UP045 # Baseline
    """
    Find data quality IDs for multiple data assets in bulk

    Args:
        asset_ids: List[str]: List of asset IDs to retrieve data quality IDs for
        container_id: str: Container id
        container_type: str: Container type ("project" or "catalog")

    Returns:
        Dict[str, Optional[str]]: Dictionary mapping each asset_id to its corresponding
            data_quality_id. Returns None as the value for assets that don't have
            associated data quality records.
    """
    params: dict[str, str] = {
        "wkc_asset_ids": ",".join(asset_ids),
        f"{container_type.lower()}_id": container_id,
    }

    LOGGER.info(
        "[DQ] Searching DQ assets for %d assets in container_id=%s, type=%s",
        len(asset_ids),
        container_id,
        container_type,
    )

    try:
        response = await tool_helper_service.execute_post_request(
            str(tool_helper_service.base_url)
            + DATA_QUALITY_BASE_ENDPOINT
            + "/search_dq_assets_bulk",
            params=params,
        )
    except ExternalAPIError:
        LOGGER.info(
            "[DQ] No DQ assets found for the provided asset IDs (API returned error)"
        )
        return dict.fromkeys(asset_ids)

    items: list = response if isinstance(response, list) else []

    asset_dq_ids: Dict[str, Optional[str]] = {}  # noqa: UP006, UP045 # Baseline
    for item in items:
        asset_id = item.get("wkc_asset_id")
        dq_id = item.get("id")
        if asset_id:
            asset_dq_ids[asset_id] = dq_id

    for asset_id in asset_ids:
        if asset_id not in asset_dq_ids:
            asset_dq_ids[asset_id] = None
            LOGGER.warning(
                "[DQ] No data quality ID found for asset %s",
                asset_id,
            )

    return asset_dq_ids


def _build_data_quality_entry(
    asset_id: str,
    dq_id: str,
    scores_by_dq_id: Dict[str, Any],  # noqa: UP006 # Baseline
    container_id: str,
    container_type: str,
) -> Optional[DataQuality]:  # noqa: UP045 # Baseline
    """Build a DataQuality object for one asset from the bulk-scores response."""
    score_entry = scores_by_dq_id.get(dq_id)
    if not score_entry:
        LOGGER.warning("[DQ] No score entry in bulk response for asset %s", asset_id)
        return None

    entries = score_entry if isinstance(score_entry, list) else [score_entry]
    actual_scores = [s for s in entries if s.get("status", "").lower() == "actual"]
    if not actual_scores:
        LOGGER.warning("[DQ] No actual score for asset %s", asset_id)
        return None

    score = actual_scores[0]
    scores_by_dimension: Dict[str, str] = {  # noqa: UP006 # Baseline
        dimension["dimension"].get("name", "").lower(): _ratio_to_percentage(
            dimension["score"]
        )
        for dimension in score.get("dimension_scores", [])
        if dimension["dimension"].get("name", "").lower()
    }

    report_url = (
        f"{tool_helper_service.ui_base_url}/data/catalogs/{container_id}/asset/{asset_id}/data-quality"
        if container_type == "catalog"
        else f"{tool_helper_service.ui_base_url}/projects/{container_id}/data-assets/{asset_id}/data-quality"
    )

    return DataQuality(
        overall=_ratio_to_percentage(score["score"]),
        scores_by_dimension=scores_by_dimension,
        report_url=report_url,
    )


async def _retrieve_data_quality_bulk(
    asset_dq_ids: Dict[str, Optional[str]],  # noqa: UP006, UP045 # Baseline
    container_id: str,
    container_type: Literal["project", "catalog"],
) -> Dict[str, Optional[DataQuality]]:  # noqa: UP006, UP045 # Baseline
    """
    Retrieve data quality scores for multiple assets in parallel.

    Args:
        asset_dq_ids: Dict[str, Optional[str]]: Dictionary mapping each asset_id to its
            corresponding data_quality_id (obtained from bulk search). None values indicate
            assets without data quality records.
        container_id: str: Container id
        container_type: str: Container type ("project" or "catalog")

    Returns:
        Dict[str, Optional[DataQuality]]: Dictionary mapping asset_id to DataQuality object,
            or None if no data quality data exists or retrieval fails.
    """
    dq_ids_with_records = {
        asset_id: dq_id for asset_id, dq_id in asset_dq_ids.items() if dq_id is not None
    }

    if not dq_ids_with_records:
        LOGGER.warning("[DQ] No DQ IDs available; skipping bulk scores fetch")
        return dict.fromkeys(asset_dq_ids)

    params: dict[str, str] = {
        "asset.ids": ",".join(dq_ids_with_records.values()),
        f"{container_type.lower()}_id": container_id,
    }

    LOGGER.info("[DQ] Fetching bulk scores for %d assets", len(dq_ids_with_records))
    try:
        response = await tool_helper_service.execute_get_request(
            str(tool_helper_service.base_url)
            + DATA_QUALITY_BASE_ENDPOINT
            + "/bulk_scores",
            params=params,
        )
    except ExternalAPIError:
        raise ServiceError(  # noqa: B904 # Baseline
            "[DQ] Failed to retrieve bulk data quality scores.",
            remediation_steps=(
                "Fall back to calling `get_data_quality` individually for each asset."
            ),
        )

    items: list = response if isinstance(response, list) else []
    scores_by_dq_id: Dict[str, Any] = {  # noqa: UP006 # Baseline
        entry["asset"]["id"]: entry.get("scores", [])
        for entry in items
        if entry.get("asset", {}).get("id")
    }

    data_quality_map: Dict[str, Optional[DataQuality]] = {  # noqa: UP006, UP045 # Baseline
        asset_id: _build_data_quality_entry(
            asset_id, dq_id, scores_by_dq_id, container_id, container_type
        )
        for asset_id, dq_id in dq_ids_with_records.items()
    }

    # Fill in None for assets that had no DQ record
    for asset_id in asset_dq_ids:
        data_quality_map.setdefault(asset_id, None)

    success_count = sum(1 for v in data_quality_map.values() if v is not None)
    LOGGER.info(
        "[DQ] Successfully retrieved quality for %d/%d assets",
        success_count,
        len(asset_dq_ids),
    )

    return data_quality_map


async def get_data_quality_for_assets(
    asset_ids_or_names: List[str],  # noqa: UP006 # Baseline
    container_id_or_name: str,
    container_type: Literal["catalog", "project"],
) -> Dict[str, Optional[DataQuality]]:  # noqa: UP006, UP045 # Baseline
    """
    Retrieve data quality metrics for multiple assets in bulk.

    REQUIRED: ALL THREE parameters are mandatory. Ask for any missing information:
    1. asset_ids_or_names - List of data asset names/IDs (e.g., ["CustomerTable", "OrdersTable"]) - REQUIRED
    2. container_id_or_name - The project or catalog name/ID (e.g., "AgentsDemo") - REQUIRED
    3. container_type - Either "project" or "catalog" - REQUIRED

    When asking for missing information:
    - If asset names are missing: Ask "Which assets would you like to check?"
    - If container is missing: Ask "Which project or catalog contains these assets?"
    - If container type is missing: Ask "Are these in a project or catalog?"
    - If user mentions "project" or "catalog", use that value directly

    Args:
        asset_ids_or_names: List[str]: List of asset UUIDs or names to retrieve quality metrics for
        container_id_or_name: str: Project or catalog UUID or name where the assets are located
        container_type: str: Container type ("project" or "catalog")

    Returns:
        Dict[str, Optional[DataQuality]]: Dictionary mapping each original asset name/ID to its
            DataQuality object (overall score, dimension scores, report URL), or None if the asset
            could not be resolved or has no quality data.
    """

    LOGGER.info(
        "[DQ] Calling get_data_quality_for_assets with %d assets, container_id_or_name=%s, container_type=%s",
        len(asset_ids_or_names),
        container_id_or_name,
        container_type,
    )

    container_id = await resolve_id_or_name(
        container_id_or_name,
        find_project_id if container_type == "project" else find_catalog_id,
    )

    async def _resolve_asset_id(asset_id_or_name: str) -> tuple[str, Optional[str]]:  # noqa: UP045 # Baseline
        """Helper to resolve a single asset ID."""
        try:
            asset_id = await resolve_id_or_name(
                asset_id_or_name,
                find_asset_id,
                container_id=container_id,
                container_type=container_type,
            )
            return (asset_id_or_name, asset_id)
        except Exception:
            return (asset_id_or_name, None)

    asset_resolution_results = await asyncio.gather(
        *[_resolve_asset_id(name) for name in asset_ids_or_names],
        return_exceptions=False,
    )

    name_to_id_map = dict(asset_resolution_results)
    resolved_ids = [aid for aid in name_to_id_map.values() if aid is not None]

    if not resolved_ids:
        LOGGER.error("[DQ] No assets could be resolved")
        return dict.fromkeys(asset_ids_or_names)

    asset_dq_ids: Dict[  # noqa: UP006 # Baseline
        str, str | None
    ] = await _retrieve_data_quality_ids_for_assets_bulk(
        asset_ids=resolved_ids,
        container_id=container_id,
        container_type=container_type,
    )

    quality_map = await _retrieve_data_quality_bulk(
        asset_dq_ids=asset_dq_ids,
        container_id=container_id,
        container_type=container_type,
    )

    result: Dict[str, Optional[DataQuality]] = {}  # noqa: UP006, UP045 # Baseline
    for original_name in asset_ids_or_names:
        resolved_id = name_to_id_map.get(original_name)
        result[original_name] = quality_map.get(resolved_id) if resolved_id else None

    return result


async def list_data_quality_rules(
    project_id_or_name: str,
    data_quality_rule_name: Optional[str] = None,  # noqa: UP045 # Baseline
) -> List[DataQualityRule]:  # noqa: UP006 # Baseline
    """
    Find data quality rules in the given project id or name. If data quality rule name is not provided,
    then return all the data quality rules from this project. This is typically used when the user asks to view, describe, inspect, or reference
    existing data quality rules. We shout not use this When the user is asking to execute/run a rule (use the run tool instead) or When the user wants to create/update/delete a rule

    Args:
        project_id_or_name (str): The ID or name of the project.
        data_quality_rule_name (Optional[str]): The name of the data quality rule to find. If this is not provided, return all the data quality rules.

    Returns:
        List[DataQualityRule]: The list of the DataQualityRule objects. Returns empty list if no rules found.
            Each DataQualityRule contains:
                - data_quality_rule_id: The ID of the data quality rule
                - project_id: The ID of the project
                - data_quality_rule_ui_url: URL to view the data quality rule in the UI
                - data_quality_rule_name: The name of the data quality rule

    Raises:
        ToolProcessFailedError: If the data quality rule find fails.
        ExternalServiceError: If the data quality rule find service request fails.
    """

    LOGGER.info(
        "Calling list_data_quality_rules, data_quality_rule_name: %s, project_id_or_name: %s",
        data_quality_rule_name,
        project_id_or_name,
    )

    project_id = await resolve_id_or_name(project_id_or_name, find_project_id)
    dq_rules = await _find_data_quality_rules(project_id, data_quality_rule_name)
    return dq_rules  # Returns empty list if no rules found


async def run_data_quality_rule(
    project_id_or_name: str, data_quality_rule_id_or_name: str
) -> DataQualityRule:
    """
    Executes a specific data quality rule and returns details about the execution. Use when the user wants to re-run a rule.
    Do NOT use when the user only wants to view rule. Do NOT use for creating, updating, or deleting rules. Do NOT call this tool for descibe data quality rules.
    Do NOT use when required parameters (project_id, rule_id) are missing.

    Args:
        project_id_or_name (str): The ID or name of the project containing the data quality rule.
        data_quality_rule_id_or_name (str): The ID or name of the data quality rule to execute.

    Returns:
        DataQualityRule: An object containing complete information about the data quality rule:
            - data_quality_rule_id: The ID of the data quality rule
            - project_id: The ID of the project
            - data_quality_rule_ui_url: URL to view the data quality rule in the UI
            - data_quality_rule_name: The name of the data quality rule

    Raises:
        ToolProcessFailedError: If the data quality rule run fails.
        ExternalServiceError: If the data quality rule service request fails.
    """

    LOGGER.info(
        "Calling run_data_quality_rule, project_id_or_name: %s, data_quality_rule_id_or_name: %s",
        project_id_or_name,
        data_quality_rule_id_or_name,
    )

    project_id = await resolve_id_or_name(project_id_or_name, find_project_id)

    data_quality_rule_id = await resolve_id_or_name(
        data_quality_rule_id_or_name, _find_data_quality_rule_id, project_id=project_id
    )

    url = f"{DATA_QUALITY_V3_BASE_URL}/projects/{project_id}/rules/{data_quality_rule_id}/execute"

    try:
        await tool_helper_service.execute_post_request(
            url=url, tool_name="run_data_quality_rule"
        )

    except ExternalAPIError as ese:
        LOGGER.error(
            "An unexpected exception occurs during running data quality rule. (Cause=%s)",
            str(ese),
        )
        raise ServiceError(  # noqa: B904 # Baseline
            f"The execution of data quality rule '{data_quality_rule_id}' failed due to: {ese!s}",
            remediation_steps=(
                "Verify the rule ID using the `list_data_quality_rules` tool and make sure the user "
                "has permission to run rules in this project, then retry."
            ),
        )

    # Get the rule name if it was provided as a name (not UUID)
    rule_name = None
    if data_quality_rule_id_or_name != data_quality_rule_id:
        rule_name = data_quality_rule_id_or_name

    return DataQualityRule(
        data_quality_rule_id=data_quality_rule_id,
        project_id=project_id,
        data_quality_rule_ui_url=get_data_quality_rule_ui_url(
            project_id=project_id, data_quality_rule_id=data_quality_rule_id
        ),
        data_quality_rule_name=rule_name,
    )


async def set_validates_data_quality_of_relation(
    project_id_or_name: str,
    data_quality_rule_id_or_name: str,
    data_asset_id_or_name: str,
    column_name: str,
) -> DataQualityRule:
    """
    Sets a validates data quality of relationship from a data quality rule to a column from a data asset in a project.
    This relationship is used to report data quality score for the given column using logic present in data quality rule.

    Args:
        project_id_or_name (str): The ID or name of the project containing the data quality rule.
        data_quality_rule_id_or_name (str): The ID or name of the data quality rule to execute.
        data_asset_id_or_name (str): The ID or name of the data asset.
        column_name (str): The name of column.

    Returns:
        DataQualityRule: An object containing complete information about the data quality rule:
            - data_quality_rule_id: The ID of the data quality rule
            - project_id: The ID of the project
            - data_quality_rule_ui_url: URL to view the data quality rule in the UI
            - data_quality_rule_name: The name of the data quality rule

    Raises:
        ToolProcessFailedError: If the data quality rule relation set operation fails.
        ExternalServiceError: If the data quality rule service request fails.
    """

    LOGGER.info(
        "Calling set_data_quality_of_relation, project_id_or_name: %s, data_quality_rule_id_or_name: %s, data_asset_id_or_name: %s, column_name: %s",
        project_id_or_name,
        data_quality_rule_id_or_name,
        data_asset_id_or_name,
        column_name,
    )

    project_id = await resolve_id_or_name(project_id_or_name, find_project_id)

    data_quality_rule_name = None
    data_quality_rule_id = await resolve_id_or_name(
        data_quality_rule_id_or_name, _find_data_quality_rule_id, project_id=project_id
    )
    if not is_uuid_bool(data_quality_rule_id_or_name):
        data_quality_rule_name = data_quality_rule_id_or_name

    data_asset_id = await resolve_id_or_name(
        data_asset_id_or_name,
        find_asset_id,
        container_id=project_id,
        container_type="project",
    )
    found_column_name = await find_dataset_column(
        column_name, data_asset_id, project_id
    )

    url = GET_RELATIONSHIPS_URL
    query_params = {
        "asset_id": data_quality_rule_id,
        "project_id": project_id,
        "related_asset_types": "data_asset#_column",
        "relationship_names": "validates_data_quality_of",
        "include_target_columns": True,
    }
    try:
        response = await tool_helper_service.execute_post_request(
            url=url,
            params=query_params,
            tool_name="set_validates_data_quality_of_relation",
        )
    except ExternalAPIError as ese:
        raise ServiceError(  # noqa: B904 # Baseline
            f"setting validates_data_quality_of relation failed due to {ese!s}.",
            remediation_steps=(
                "Verify that the data quality rule and the data asset exist in the project and that the "
                "column name is valid, then retry."
            ),
        )
    response_dict: Dict[str, Any] = response if isinstance(response, dict) else {}  # noqa: UP006 # Baseline
    existing_relationship_found = False
    target_asset_id = data_asset_id + "#COLUMN#" + found_column_name
    for resource in response_dict.get("resources", []):
        if project_id == resource.get("project_id") and target_asset_id == resource.get(
            "asset_id"
        ):
            existing_relationship_found = True
            break

    if not existing_relationship_found:
        url = SET_RELATIONSHIPS_URL
        payload = {
            "relationships": [
                {
                    "relationship_name": "validates_data_quality_of",
                    "source": {
                        "asset_id": data_quality_rule_id,
                        "project_id": project_id,
                    },
                    "target": {"asset_id": target_asset_id, "project_id": project_id},
                }
            ]
        }
        await tool_helper_service.execute_post_request(
            url=url, json=payload, tool_name="set_validates_data_quality_of_relation"
        )
    else:
        LOGGER.info(
            "A relationship of type 'validates_data_quality_of' from data quality rule %s to column %s already exists.",
            data_quality_rule_name if data_quality_rule_name else data_quality_rule_id,
            found_column_name,
        )

    return DataQualityRule(
        data_quality_rule_id=data_quality_rule_id,
        project_id=project_id,
        data_quality_rule_ui_url=get_data_quality_rule_ui_url(
            project_id=project_id, data_quality_rule_id=data_quality_rule_id
        ),
        data_quality_rule_name=data_quality_rule_name,
    )


async def find_data_quality_dimension_id(data_quality_dimension_name: str) -> str:
    """
    Find id of data quality dimension based on data quality dimension name.

    Args:
        data_quality_dimension_name (str): The name of the data quality dimension.

    Returns:
        str: Unique identifier of the data quality dimension.
    """
    from app.shared.utils.helpers import get_closest_match

    response = await tool_helper_service.execute_get_request(
        str(tool_helper_service.base_url) + DATA_QUALITY_BASE_ENDPOINT + "/dimensions"
    )
    response_dict: Dict[str, Any] = response if isinstance(response, dict) else {}  # noqa: UP006 # Baseline
    dimensions = [
        {"name": dimension["name"], "id": dimension["id"]}
        for dimension in response_dict.get("dimensions", [])
    ]
    result_id = get_closest_match(dimensions, data_quality_dimension_name)
    if result_id:
        return result_id
    raise ServiceError(
        f"Couldn't find any data quality dimension with the name '{data_quality_dimension_name}'",
        remediation_steps=(
            "Retry `create_data_quality_rule` without data_quality_dimension_name, or with a standard "
            "dimension name such as 'Completeness' or 'Validity'."
        ),
    )


async def find_dataset_column(
    column_name: str, dataset_id: str, project_id: str
) -> str:
    """
    Find closest matching column name from dataset in specified project.

    Args:
        column_name (str): The name of the column.
        dataset_id (str): The ID of the data asset.
        project_id (str): The unique identifier of the project.

    Returns:
        str: The matching column name
    """
    from app.shared.utils.helpers import get_closest_match

    params = {"auth_scope": "project", "auth_cache": True, "tenant_scope": True}
    payload = {
        "query": {
            "bool": {
                "must": [
                    {"term": {"artifact_id": dataset_id}},
                    {"term": {METADATA_ARTIFACT_TYPE: "data_asset"}},
                    {"term": {ENTITY_ASSETS_PROJECT_ID: project_id}},
                ]
            }
        }
    }

    response = await tool_helper_service.execute_post_request(
        url=str(tool_helper_service.base_url) + GS_BASE_ENDPOINT,
        json=payload,
        params=params,
    )

    response_dict: Dict[str, Any] = response if isinstance(response, dict) else {}  # noqa: UP006 # Baseline
    columns = []
    for row in response_dict.get("rows", []):
        columns = [
            {"name": column, "id": column}
            for column in row.get("entity").get("assets").get("column_names", [])
        ]
    result_id = get_closest_match(columns, column_name)
    if result_id:
        return result_id
    raise ServiceError(
        f"Couldn't find any matching column with the name '{column_name}' in data asset '{dataset_id}' in project '{project_id}'",
        remediation_steps=(
            "Check the column names of the data asset (for example with the search tools) and retry "
            "with an exact column name. If the column name is unknown, ask the user to provide it."
        ),
    )


def unescape_sql_quotes(input_str: str) -> str:
    """
    Unescape SQL quotes in the input string.

    Args:
        input_str (str): The input string with escaped quotes.

    Returns:
        str: The string with unescaped quotes.
    """
    return input_str.replace("\\'", "'").replace('\\"', '"')


def get_data_quality_rule_payload(
    rule_name: str,
    connection_id: str,
    sql_query: str,
    dimension_id: Optional[str] = None,  # noqa: UP045 # Baseline
) -> Dict:  # noqa: UP006 # Baseline
    """
    Build the payload for creating a data quality rule.

    Args:
        rule_name (str): The name of the data quality rule.
        connection_id (str): The ID of the connection.
        sql_query (str): The SQL query for the rule.
        dimension_id (Optional[str]): The ID of the data quality dimension.

    Returns:
        Dict: The payload for creating the rule.
    """
    # Build payload with correct structure based on semantic-agent-service
    if dimension_id:
        return {
            "name": rule_name,
            "dimension": {"id": dimension_id},
            "input": {
                "sql": {
                    "connection": {"id": connection_id},
                    "select_statement": sql_query,
                }
            },
            "apply_all_present_dimensions": False,
        }

    return {
        "name": rule_name,
        "input": {
            "sql": {"connection": {"id": connection_id}, "select_statement": sql_query}
        },
    }


async def create_data_quality_rule_from_sql_query(
    project_id_or_name: str,
    connection_id_or_name: str,
    sql_query: str,
    data_quality_rule_name: str,
    data_quality_dimension_name: Optional[str] = None,  # noqa: UP045 # Baseline
) -> DataQualityRule:
    """
    Create a new data quality rule in a project using the provided SQL.
    Create or configure a Data Quality Rule using SQL query.
    This tool creates a data quality rule in the specified project using the provided SQL query.

    Args:
        project_id_or_name (str): ID or name of the project where the data quality rule will be created.
        connection_id_or_name (str): ID or name of the connection to associate with the SQL query.
        sql_query (str): The SQL query to save in the data quality rule.
        data_quality_rule_name (str): The name of the data quality rule.
        data_quality_dimension_name (Optional[str]): The name of the data quality dimension.

    Returns:
        DataQualityRule: An object containing complete information about the newly created data quality rule:
            - data_quality_rule_id: The ID of the data quality rule
            - project_id: The ID of the project
            - data_quality_rule_ui_url: URL to view the data quality rule in the UI
            - data_quality_rule_name: The name of the data quality rule

    Raises:
        ToolProcessFailedError: If the data quality rule creation fails fails.
        ExternalServiceError: If the data quality rule service request fails.

    Note:
        This tool requires confirmation before execution as it creates a new resource.
    """

    LOGGER.info(
        "Calling create_data_quality_rule_from_sql_query, project_id_or_name: %s, connection_id_or_name: %s, sql_query: %s, data_quality_rule_name: %s",
        project_id_or_name,
        connection_id_or_name,
        sql_query,
        data_quality_rule_name,
    )

    project_id = await resolve_id_or_name(project_id_or_name, find_project_id)

    connection_id = await resolve_id_or_name(
        connection_id_or_name,
        find_connection_id,
        container_id=project_id,
        container_type="project",
    )

    if await _find_data_quality_rules(project_id, data_quality_rule_name, True):
        raise ServiceError(
            f"A data quality rule with name '{data_quality_rule_name}' already exists in project with '{project_id_or_name}'. Please provide a different name.",
            remediation_steps=(
                "Retry with a different data_quality_rule_name. If the user intended to use the existing "
                "rule, invoke `run_data_quality_rule` with that rule name instead."
            ),
        )

    data_quality_dimension_id = None
    if data_quality_dimension_name:
        data_quality_dimension_id = await find_data_quality_dimension_id(
            data_quality_dimension_name
        )

    sql_query = unescape_sql_quotes(sql_query)
    payload = get_data_quality_rule_payload(
        data_quality_rule_name, connection_id, sql_query, data_quality_dimension_id
    )

    url = f"{DATA_QUALITY_V3_BASE_URL}/projects/{project_id}/rules"
    try:
        response = await tool_helper_service.execute_post_request(
            url=url,
            json=payload,
            tool_name="create_data_quality_rule",
        )
    except ExternalAPIError as ese:
        LOGGER.error(
            "An unexpected exception occurs during creating data quality rule. (Cause=%s)",
            str(ese),
        )
        raise ServiceError(  # noqa: B904 # Baseline
            f"Creation of data quality rule: '{data_quality_rule_name}' failed due to {ese!s}.",
            remediation_steps=(
                "Invoke the `search_connection` tool to verify that the connection exists in the project "
                "and to get its exact name, and the `get_container` tool to verify the project, then "
                "retry. If both are valid, ask the user to confirm the SQL query is correct for the "
                "data source, then retry."
            ),
        )

    response_dict: Dict[str, Any] = response if isinstance(response, dict) else {}  # noqa: UP006 # Baseline
    data_quality_rule_id = response_dict.get("id")
    if not data_quality_rule_id:
        raise ServiceError(
            f"Failed to create data quality rule: '{data_quality_rule_name}'. No rule ID returned.",
            remediation_steps=(
                "Invoke `list_data_quality_rules` for the project to check whether the rule was created "
                "before retrying, to avoid creating a duplicate."
            ),
        )

    return DataQualityRule(
        data_quality_rule_id=data_quality_rule_id,
        project_id=project_id,
        data_quality_rule_ui_url=get_data_quality_rule_ui_url(
            project_id=project_id, data_quality_rule_id=data_quality_rule_id
        ),
        data_quality_rule_name=data_quality_rule_name,
    )
