# Copyright [2025] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

from app.core.registry import service_registry  # noqa: I001 # Baseline
from app.services.search.models.search_data_source_definition import (
    SearchDataSourceDefinitionRequest,
    SearchDataSourceDefinitionResponse,
)

from typing import List, Optional, Annotated  # noqa: UP035 # Baseline
from pydantic import Field
from urllib.parse import urlencode

from app.shared.exceptions.base import ServiceError
from app.shared.ui_message.ui_message_context import ui_message_context
from app.shared.utils.tool_helper_service import tool_helper_service
from app.services.tool_utils import (
    get_platform_assets_catalog_id,
    find_datasource_type_asset_id,
    get_datasource_type_name,
)
from app.shared.utils.helpers import (
    is_uuid_bool,
    get_closest_match,
    append_context_to_url,
)
from app.shared.logging import LOGGER, auto_context
from app.services.constants import ASSET_TYPE_BASE_ENDPOINT
from app.shared.utils.utils_tools import format_connections_or_dsds_for_table


async def _search_data_source_definition(
    request: SearchDataSourceDefinitionRequest,
) -> List[SearchDataSourceDefinitionResponse]:  # noqa: UP006 # Baseline
    # Validate the request
    _validate_search_dsd_request(request)

    LOGGER.info(
        "Starting Data source definition search with name: '%s', datasource_type: '%s', hostname: '%s', port: '%s' and physical_collection: '%s'",
        request.name,
        request.datasource_type,
        request.hostname,
        request.port,
        request.physical_collection,
    )

    pac_catalog_id = await get_platform_assets_catalog_id()
    params = {"catalog_id": pac_catalog_id, "hide_deprecated_response_fields": False}

    payload = {"limit": 100, "sort": "asset.name<string>", "include": "entity"}

    if request.datasource_type:
        if is_uuid_bool(request.datasource_type):
            datasource_asset_id = request.datasource_type
        else:
            datasource_asset_id = await find_datasource_type_asset_id(
                request.datasource_type
            )
        payload["query"] = f"ibm_data_source.data_source_type_id:{datasource_asset_id}"
    elif request.hostname or request.port or request.physical_collection:
        payload["query"] = retrieve_asset_endpoint_query(
            request.hostname, request.port, request.physical_collection
        )
    else:
        payload["query"] = "*:*"

    response = await tool_helper_service.execute_post_request(
        url=str(tool_helper_service.base_url)
        + ASSET_TYPE_BASE_ENDPOINT
        + "/ibm_data_source/search",
        params=params,
        json=payload,
        tool_name="search_data_source_definition",
    )

    output = []
    dsd_id = ""
    if request.name:
        dsd_id = find_dsd_by_name(response, request.name)

    for result in response.get("results", []):
        if dsd_id and result["metadata"]["asset_id"] != dsd_id:
            continue
        datasource_type_id = result["entity"]["ibm_data_source"]["data_source_type_id"]
        datasource_type_name = await get_datasource_type_name(datasource_type_id)
        dsd = SearchDataSourceDefinitionResponse(
            id=result["metadata"]["asset_id"],
            name=result["metadata"]["name"],
            create_time=result["metadata"]["created_at"],
            creator_id=result["metadata"]["creator_id"],
            datasource_type_id=datasource_type_id,
            datasource_type_name=datasource_type_name,
            url=append_context_to_url(
                _create_dsd_url(result["metadata"]["asset_id"], pac_catalog_id)
            ),
        )
        output.append(dsd)

    if output:
        ui_message_context.add_table_ui_message(
            tool_name="search_data_source_definition",
            formatted_data=format_connections_or_dsds_for_table(output),
            title="Data source definitions",
        )
        return output
    raise ServiceError("Could not find data source definition(s).")


@service_registry.tool(
    name="search_data_source_definition",
    annotations={
        "readOnlyHint": True,
        "title": "Query and Search Data Source Definitions with Advanced Filtering",
    },
    description="""Use this tool when you need to find data source definitions (DSDs) by name, type, endpoint, or physical collection.
                    Understand user's request about searching data source definitions aka DSD
                    and return a list of retrieved DSDs. Users can choose to filter the
                    results based on the optional input parameters: name, data source type,
                    hostname, port, or physical collection. If no filters are provided, then
                    all available DSDs are retrieved.
                    Example: Find all dsds.
                    In this case, all input parameters will be None.
                    Example: Find DSDs with datasource type postgresql.
                    In this case, datasource_type parameter will be 'postgresql', and hostname, port, physical_collection will be None.
                    Example: Find dsds with endpoint localhost:0000 and database db1.
                    In this case, hostname parameter will be 'localhost', port parameter will be '0000', physical_collection parameter will be 'db1' and datasource_type parameter will be None.
                    Example: Find data source definitons with hostname someendpoint and bucket testbucket.
                    In this case, hostname parameter will be 'someendpoint', physical_collection parameter will be 'testbucket', and port and datasource_type parameters will be None.
                    Example: Find dsd azure.
                    In this case, name parameter will be 'azure' and all other parameters will be None.
                    Example: Find dsd named c3 with datasource type postgresql.
                    In this case, name parameter will be 'c3', datasource_type parameter will be 'postgresql', and hostname, port, physical_collection will be None.

                    IMPORTANT CONSTRAINTS:
                    - All possible combinations of input parameters include:
                        - Only name
                        - Only data source type
                        - Only hostname
                        - Only physical collection (database name, bucket name, or project id)
                        - Data source type + name
                        - Physical collection + name
                        - Hostname + port
                        - Hostname + port + name
                        - Hostname + port + physical collection
                        - Hostname + port + physical collection + name
                    - Invalid values will result in errors
                    Return: A list of objects, each containing data source definition details including ID, name, creation time, creator ID, datasource type information, and URL.""",
    tags={"search", "data_source_definition", "metadata_management_and_governance"},
    meta={"version": "1.0", "service": "search"},
)
@auto_context
async def search_data_source_definition(
    name: Annotated[
        Optional[str],  # noqa: UP045 # Baseline
        Field(description="Name of the data source definition to search for."),
    ],
    datasource_type: Annotated[
        Optional[str],  # noqa: UP045 # Baseline
        Field(
            description="Datasource type name or UUID to filter data source definitions by."
        ),
    ],
    hostname: Annotated[
        Optional[str],  # noqa: UP045 # Baseline
        Field(
            description="Hostname/IP address of the data source to filter data source definitions by."
        ),
    ],
    port: Annotated[
        Optional[str],  # noqa: UP045 # Baseline
        Field(
            description="Port number of the hostname of the data source to filter data source definitions by."
        ),
    ],
    physical_collection: Annotated[
        Optional[str],  # noqa: UP045 # Baseline
        Field(
            description="Database name, bucket name, or project ID of the data source to filter data source definitions by."
        ),
    ],
) -> List[SearchDataSourceDefinitionResponse]:  # noqa: UP006 # Baseline
    """Wrapper that expands SearchDataSourceDefinitionRequest object into individual parameters."""

    request = SearchDataSourceDefinitionRequest(
        name=name,
        datasource_type=datasource_type,
        hostname=hostname,
        port=port,
        physical_collection=physical_collection,
    )

    # Call the original search_data_source_definition function
    return await _search_data_source_definition(request)


def _validate_search_dsd_request(request: SearchDataSourceDefinitionRequest) -> None:
    if request.port and not request.hostname:
        error_msg = "Port cannot be provided as a solo filter. Please provide the hostname with it."
        LOGGER.error(error_msg)
        raise ServiceError(
            error_msg, remediation_steps="Provide 'hostname' with 'port' filter."
        )

    if request.datasource_type and (
        request.hostname or request.port or request.physical_collection
    ):
        error_msg = "Datasource type filter cannot be provided with endpoint or physical collection filter."
        LOGGER.error(error_msg)
        raise ServiceError(
            error_msg,
            remediation_steps="Either provide 'datasource_type' only or provide 'endpoint' and/ or 'hostname' and/or 'port'",
        )


def retrieve_asset_endpoint_query(
    hostname: Optional[str],  # noqa: UP045 # Baseline
    port: Optional[str],  # noqa: UP045 # Baseline
    physical_collection: Optional[str],  # noqa: UP045 # Baseline
) -> str:
    """
    Format endpoint query parameters for data source definition search.

    Creates a properly formatted query string for the DSD search API based on the provided
    hostname, port, and physical collection parameters.

    Args:
        hostname (Optional[str]): Hostname or IP address of the data source.
        port (Optional[str]): Port number of the data source.
        physical_collection (Optional[str]): Database name, bucket name, or project ID.

    Returns:
        str: Formatted query string for the DSD search API.
    """

    query_str = ""
    if physical_collection and not hostname:
        query_str = f"asset.endpoint:{physical_collection}"
    elif hostname:
        if port:
            query_str = f"asset.endpoint:{hostname}_{port}_"
        else:
            query_str = f"asset.endpoint:{hostname}*_"
        if physical_collection:
            query_str += f"{physical_collection}"
    return query_str


def find_dsd_by_name(response: dict, dsd_name: str) -> str:
    """
    Filters the DSD results by the given name.

    Args:
        response (dict): Results retrieved from DSD search.
        dsd_name (str): The name of the DSD to to find.

    Returns:
        str: The ID of the found DSD.
    """
    data_source_definitions = [
        {"name": dsd["metadata"]["name"], "id": dsd["metadata"]["asset_id"]}
        for dsd in response.get("results", [])
    ]

    result_id = get_closest_match(data_source_definitions, dsd_name)

    if result_id:
        return result_id
    raise ServiceError(
        f"Couldn't find any matching data source definition with name '{dsd_name}'"
    )


def _create_dsd_url(dsd_id: str, catalog_id: str) -> str:
    """
    Creates the URL for a data source definition.
    Args:
        dsd_id (str): The ID of the data source definition.
        catalog_id (str): The ID of the catalog.
    Returns:
        str: The URL for the data source definition.
    """
    dsd_url_prefix = str(tool_helper_service.ui_base_url) + "/data/catalogs/"
    url = dsd_url_prefix + catalog_id + "/asset/" + dsd_id
    query_params = {"ds_gov_summary": "true"}
    return f"{url}?{urlencode(query_params)}"
