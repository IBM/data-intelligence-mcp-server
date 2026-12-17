# Copyright [2025] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

from typing import Annotated, Any, Optional  # noqa: I001 # Baseline
from pydantic import Field

from app.core.registry import service_registry
from app.services.constants import GENERATE_QUERIES_BASE_ENDPOINT
from app.services.text_to_sql.models.generate_sql_query import (
    GenerateSqlQueryRequest,
    GenerateSqlQueryResponse,
)
from app.services.tool_utils import (
    check_if_container_is_enabled_for_text_to_sql,
    find_catalog_id,
    find_project_id,
)
from app.shared.exceptions.base import ServiceError, ValidationError
from app.shared.logging.generate_context import auto_context
from app.shared.logging.utils import LOGGER
from app.shared.utils.helpers import confirm_uuid, is_uuid_bool
from app.shared.utils.tool_helper_service import tool_helper_service


def _validate_request(request: GenerateSqlQueryRequest) -> None:
    """Validate the generate SQL query request.

    Rules (mirroring the swagger spec for the /generate_queries endpoint):
      - container_id_or_name and container_type must be provided together.
      - container_type must be 'catalog' or 'project'.
      - For SQL context, at most one of connection_ids,
        data_source_definition_asset_id, or document_library_ids may be
        non-empty.  You can provide containers alone, one context field alone,
        or containers with exactly one context field.
      - Populated context fields must contain valid UUIDs.

    Raises:
        ValidationError: If any of the rules above is violated.
    """
    has_container_id = bool(request.container_id_or_name)
    has_container_type = bool(request.container_type)

    if has_container_id and not has_container_type:
        raise ValidationError(
            "container_type is required when container_id_or_name is provided.",
            remediation_steps="Set container_type to either 'catalog' or 'project'.",
            tool="create_sql_query",
        )

    if has_container_type and not has_container_id:
        raise ValidationError(
            "container_id_or_name is required when container_type is provided.",
            remediation_steps="Provide container_id_or_name or omit container_type.",
            tool="create_sql_query",
        )

    if has_container_type and request.container_type not in ("catalog", "project"):
        raise ValidationError(
            f"Invalid container_type '{request.container_type}'. Must be 'catalog' or 'project'.",
            remediation_steps="Set container_type to either 'catalog' or 'project'.",
            tool="create_sql_query",
        )

    # The mutually-exclusive context fields (swagger: exactly one or none)
    context_fields: dict[str, bool] = {
        "connection_ids": bool(request.connection_ids),
        "data_source_definition_asset_id": bool(
            request.data_source_definition_asset_id
        ),
        "document_library_ids": bool(request.document_library_ids),
    }
    non_empty = [name for name, present in context_fields.items() if present]

    if len(non_empty) > 1:
        raise ValidationError(
            f"Only one context field may be provided at a time. "
            f"Found {len(non_empty)} fields: {', '.join(non_empty)}.",
            remediation_steps=(
                "Provide exactly one of connection_ids, "
                "data_source_definition_asset_id, or document_library_ids — "
                "or none to use the full container scope."
            ),
            tool="create_sql_query",
        )

    _validate_context_field_uuids(request, non_empty)


async def _resolve_container_id(request: GenerateSqlQueryRequest) -> Optional[str]:  # noqa: UP045 # Baseline
    """Resolve the container UUID from its id or name.

    Returns the container UUID when container_id_or_name is provided,
    otherwise None.

    Raises:
        ServiceError: If the container cannot be found.
    """
    if not request.container_id_or_name:
        return None

    try:
        return await confirm_uuid(
            request.container_id_or_name,
            find_catalog_id if request.container_type == "catalog" else find_project_id,
        )
    except ServiceError as e:
        raise ServiceError(
            f"'Failure during {request.container_type} {request.container_id_or_name}' lookup.",
            remediation_steps=(
                "If this is a connection name, do NOT pass it as container_id_or_name. "
                "Instead, call search_connection to resolve the "
                "connection name to a UUID, then pass that UUID in the connection_ids parameter."
            ),
            tool="create_sql_query",
        ) from e


def _validate_context_field_uuids(
    request: GenerateSqlQueryRequest, non_empty: list[str]
) -> None:
    """Validate that the populated SQL context fields contain valid UUID values."""
    for field_name in non_empty:
        value = getattr(request, field_name)
        values = value if isinstance(value, list) else [value]
        invalid = next((v for v in values if not is_uuid_bool(v)), None)
        if invalid is not None:
            raise ValidationError(
                f"'{invalid}' in {field_name} is not a valid UUID.",
                remediation_steps=f"Provide valid UUID values for {field_name}.",
                tool="create_sql_query",
            )


def _raise_422_error(error_str: str, scope: str) -> None:
    """Raise a descriptive ServiceError for a 422 response based on the error code."""
    _422_errors: dict[str, tuple[str, str]] = {
        "SAL0363E": (
            "No relevant schema information was found for the requested assets.",
            (
                "Ensure that the data assets (especially CSV or file assets) have been profiled "
                "or metadata enriched in the project or catalog before generating SQL queries."
            ),
        ),
        "SAL0249E": (
            f"Please check if your question can be answered using {scope}'s assets.",
            f"Verify that the assets in {scope} contain data relevant to your question.",
        ),
        "SAL0248E": (
            "DDL/DML operations detected in the question are not supported. Please try rephrasing your question.",
            "Try again with rephrased question",
        ),
        "SAL0298E": (
            "Invalid query was generated. Please try rephrasing your question.",
            "Try again with rephrased question",
        ),
    }
    for code, (message, remediation) in _422_errors.items():
        if code in error_str:
            raise ServiceError(
                f"SQL query generation failed for {scope}. {message}",
                remediation_steps=remediation,
                tool="create_sql_query",
                service="semantic-automation-service",
            )
    raise ServiceError(
        f"SQL query generation failed for {scope}.",
        tool="create_sql_query",
        service="semantic-automation-service",
    )


def _build_scope(request: GenerateSqlQueryRequest) -> str:
    """Build a human-readable scope label for error messages."""
    if request.container_id_or_name:
        return f"'{request.container_id_or_name}'"
    if request.connection_ids:
        return f"connection(s) {request.connection_ids}"
    if request.data_source_definition_asset_id:
        return f"data source definition '{request.data_source_definition_asset_id}'"
    if request.document_library_ids:
        return f"document library id(s) '{request.document_library_ids}'"
    return "the provided scope"


def _enhance_context(
    request: GenerateSqlQueryRequest, context: dict[str, Any]
) -> dict[str, Any]:
    """Enhance /generate_queries request context"""
    if request.connection_ids:
        context["connection_ids"] = request.connection_ids
    if request.data_source_definition_asset_id:
        context["data_source_definition_asset_id"] = (
            request.data_source_definition_asset_id
        )
    if request.document_library_ids:
        context["document_library_ids"] = request.document_library_ids
    return context


async def _generate_sql_query(
    request: GenerateSqlQueryRequest,
) -> GenerateSqlQueryResponse:
    _validate_request(request)
    container_id = await _resolve_container_id(request)
    context: dict[str, Any] = {}

    if container_id:
        await check_if_container_is_enabled_for_text_to_sql(
            container_id, request.container_type
        )
        context["containers"] = [
            {
                "container_id": container_id,
                "container_type": request.container_type,
            }
        ]
    context = _enhance_context(request, context)

    payload = {
        "input_question": request.request,
        "include_raw_model_input_output": True,
        "parameters": {
            "sql_dialect": "presto",
            "type": "sql",
            "instructions": request.instructions or [],
            "context": context,
        },
    }

    LOGGER.info("Calling generate_sql_query with payload: %s", payload)

    scope = _build_scope(request)

    try:
        response = await tool_helper_service.execute_post_request(
            url=str(tool_helper_service.base_url) + GENERATE_QUERIES_BASE_ENDPOINT,
            json=payload,
            tool_name="create_sql_query",
        )
    except Exception as e:
        if "422" in str(e):
            _raise_422_error(str(e), scope)
        raise

    results = response.get("results") if isinstance(response, dict) else None
    if not results:
        raise ServiceError(
            f"No SQL query was generated for {scope}.",
            remediation_steps="Try again with a rephrased question or verify provided context carefully.",
            tool="create_sql_query",
            service="semantic-automation-service",
        )
    generated_sql_query = results[0].get("generated_query", "")

    return GenerateSqlQueryResponse(
        generated_sql_query=generated_sql_query,
    )


@service_registry.tool(
    name="create_sql_query",
    description="""Use this tool when you need to generate the SQL query which addresses the request of the user.
  For SQL context, the parameters.context object supports:
  - containers: optional, specify a project or catalog by id/name.
  - Exactly one of the following (with or without containers): connection_ids, data_source_definition_asset_id, document_library_ids.
  You can provide containers alone, one context field alone, or containers with exactly one context field.
  - instructions can be used for additional guidance for query generation model or for required additional aggregations. 
  IMPORTANT CONSTRAINTS:
  - container_id_or_name and container_type are both optional; omit them when using connection_ids or other context fields directly
  - container_type must be either 'catalog' or 'project' when container_id_or_name is provided
  - ONLY ONE of connection_ids, data_source_definition_asset_id, document_library_ids may be provided at a time
  - connection_ids, data_source_definition_asset_id and document_library_ids must be UUIDs (not names); use other tools to look up IDs when only names are known
  - optional parameters should be set to None if not provided
  - CONNECTION NAMES are NOT containers: if the user specifies a connection by name (e.g. "check in connection BirdDB"), do NOT pass it as container_id_or_name. Instead, call search_connection first to resolve the connection name to a UUID, then pass that UUID in connection_ids. The search_connection tool requires a container type and id (connections with the same name can exist in different containers), so if the user did not specify the project or catalog, ask them for it before calling search_connection. This tool itself does not require a container.
  Query API Reference: https://api.dataplatform.cloud.ibm.com/semantic_automation/v1/swagger-ui/index.html
  Returns: The SQL query generated from the natural language question, which can be executed against data assets in the specified project or catalog.""",  # noqa: W291 # Baseline
    annotations={
        "readOnlyHint": True,
        "title": "Generate SQL Query from Natural Language",
    },
    tags={"generative_ai"},
)
@auto_context
async def generate_sql_query(  # noqa: PLR0913 # Baseline
    request: Annotated[str, Field(description="The question the user raised.")],
    instructions: Annotated[
        Optional[list[str]],  # noqa: UP045 # Baseline
        Field(
            description="Optional field to provide generic instructions to the generation model. These instructions can be used to format the generated output in a desired way."
        ),
    ] = None,
    container_id_or_name: Annotated[
        Optional[str],  # noqa: UP045 # Baseline
        Field(
            description="Optional. The id or name of the container (project or catalog) to query. MUST be a project or catalog name — never a connection name. If the user specifies a connection by name, call search_connection first to resolve it to a UUID, then pass that UUID in connection_ids instead."
        ),
    ] = None,
    container_type: Annotated[
        Optional[str],  # noqa: UP045 # Baseline
        Field(
            description="Optional. Type of the container, either 'catalog' or 'project'. Required only when container_id_or_name is provided."
        ),
    ] = None,
    connection_ids: Annotated[
        Optional[list[str]],  # noqa: UP045 # Baseline
        Field(
            description="When specified, only assets imported through these specific connections are considered. Must be UUIDs — if the user provides a connection name, call search_connection first to resolve it to a UUID."
        ),
    ] = None,
    data_source_definition_asset_id: Annotated[
        Optional[str],  # noqa: UP045 # Baseline
        Field(
            description="When specified, all assets associated with this data source definition will be included. Must be a UUID."
        ),
    ] = None,
    document_library_ids: Annotated[
        Optional[list[str]],  # noqa: UP045 # Baseline
        Field(
            description="(For Lakehouse only) Restricts schema linking to assets within the specified document libraries."
        ),
    ] = None,
) -> GenerateSqlQueryResponse:
    """Wrapper version that expands GenerateSqlQueryRequest object into individual parameters."""

    req = GenerateSqlQueryRequest(
        request=request,
        instructions=instructions,
        container_id_or_name=container_id_or_name,
        container_type=container_type,
        connection_ids=connection_ids,
        data_source_definition_asset_id=data_source_definition_asset_id,
        document_library_ids=document_library_ids,
    )

    return await _generate_sql_query(req)
