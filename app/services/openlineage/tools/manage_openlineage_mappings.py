# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

from typing import Annotated

from pydantic import Field

from app.core.registry import service_registry
from app.services.constants import LINEAGE_BASE_ENDPOINT
from app.services.openlineage.models.openlineage_mappings import (
    CreateOrUpdateNamespaceMappingResponse,
    CreateOrUpdateTechnologyTemplateResponse,
    HierarchyLayer,
    LayerType,
    ListNamespaceMappingsResponse,
    ListTechnologyTemplatesResponse,
    MatchingMode,
    NamespaceMapping,
    NamespaceType,
    TechnologyTemplate,
    TechnologyTemplateRef,
    TemplateGroup,
)
from app.shared.exceptions.base import ValidationError
from app.shared.logging import LOGGER, auto_context
from app.shared.utils.tool_helper_service import tool_helper_service

MERGE_PATCH_CONTENT_TYPE = "application/merge-patch+json"

# ---------------------------------------------------------------------------
# Endpoint helpers
# ---------------------------------------------------------------------------

OPENLINEAGE_SCANNER_BASE = "/scanner_configuration/openlineage"
TECHNOLOGY_TEMPLATES_PATH = (
    f"{LINEAGE_BASE_ENDPOINT}{OPENLINEAGE_SCANNER_BASE}/technology_templates"
)
NAMESPACE_MAPPINGS_PATH = (
    f"{LINEAGE_BASE_ENDPOINT}{OPENLINEAGE_SCANNER_BASE}/namespace_mappings"
)


def _technology_templates_url() -> str:
    return f"{tool_helper_service.base_url}{TECHNOLOGY_TEMPLATES_PATH}"


def _technology_template_url(template_id: str) -> str:
    return f"{tool_helper_service.base_url}{TECHNOLOGY_TEMPLATES_PATH}/{template_id}"


def _namespace_mappings_url() -> str:
    return f"{tool_helper_service.base_url}{NAMESPACE_MAPPINGS_PATH}"


def _namespace_mapping_url(mapping_id: str) -> str:
    return f"{tool_helper_service.base_url}{NAMESPACE_MAPPINGS_PATH}/{mapping_id}"


# ---------------------------------------------------------------------------
# API response parsers
# ---------------------------------------------------------------------------


def _parse_template(raw: dict) -> TechnologyTemplate:
    layers = [
        HierarchyLayer(type=LayerType(layer["type"]), node_type=layer["node_type"])
        for layer in raw.get("layers", [])
    ]
    return TechnologyTemplate(
        id=raw["id"],
        technology_name=raw["technology_name"],
        branch_name=raw["branch_name"],
        type=raw["type"],
        group=raw["group"],
        layers=layers,
        last_modified_time=raw.get("last_modified_time"),
    )


def _parse_mapping(raw: dict) -> NamespaceMapping:
    tech_ref_raw = raw.get("technology_template")
    tech_ref = None
    if tech_ref_raw:
        tech_ref = TechnologyTemplateRef(
            id=tech_ref_raw.get("id", ""),
            technology_name=tech_ref_raw.get("technology_name"),
            branch_name=tech_ref_raw.get("branch_name"),
        )
    return NamespaceMapping(
        id=raw["id"],
        type=raw.get("type", "custom"),
        namespace=raw["namespace"],
        technology_template=tech_ref,
        matching_mode=MatchingMode(raw["matching_mode"]),
        namespace_type=NamespaceType(raw["namespace_type"]),
        default_port=raw.get("default_port"),
        data_source_definition_asset_id=raw.get("data_source_definition_asset_id"),
    )


def _serialize_layers(layers: list[dict[str, str]]) -> list[dict[str, str]]:
    """Validate raw layer dicts and convert them to the API payload format."""
    parsed = [
        HierarchyLayer(type=LayerType(layer["type"]), node_type=layer["node_type"])
        for layer in layers
    ]
    return [
        {"type": layer.type.value, "node_type": layer.node_type} for layer in parsed
    ]


# ---------------------------------------------------------------------------
# Tool 1: list_technology_templates
# ---------------------------------------------------------------------------


@service_registry.tool(
    name="list_technology_templates",
    description="""Search for OpenLineage technology templates in watsonx.data intelligence, or
    retrieve a single template by its UUID.

    Use this tool to check whether a technology template already exists before creating a new one.
    A technology template defines the hierarchy structure (layers) used to interpret OpenLineage
    dataset namespaces for a specific technology.

    Call this tool first when preparing to document custom lineage via OpenLineage JobEvents.
    The returned templates include their hierarchy layers — compare these to the user's data
    structure to determine if the existing template is compatible.

    Modes:
    - Search (default): filter with query / types and paginate with limit / offset.
    - Get by ID: provide template_id to retrieve exactly that template (other filters are ignored).

    Template types:
    - 'predefined': System-managed, cannot be modified.
    - 'predefined_with_specific_handling': System-managed with special handling, cannot be modified.
    - 'custom': User-created, can be updated if no other sources depend on it.

    Returns a list of matching templates with their id, technology_name, branch_name, type, group,
    and layers (hierarchy levels from top to bottom).
    """,
    tags={"lineage"},
    meta={"version": "2.0", "service": "openlineage"},
    annotations={
        "readOnlyHint": True,
        "title": "List OpenLineage Technology Templates",
    },
)
@auto_context
async def list_technology_templates(
    query: Annotated[
        str | None,
        Field(
            description="Substring search in technology_name and branch_name. E.g. 'PostgreSQL', 'Snowflake'."
        ),
    ] = None,
    types: Annotated[
        str | None,
        Field(
            description="Filter by template type as a comma-separated string: 'custom', 'predefined', 'predefined_with_specific_handling'. E.g. 'custom,predefined'."
        ),
    ] = None,
    template_id: Annotated[
        str | None,
        Field(
            description="UUID of a single technology template to retrieve. When provided, query/types/limit/offset are ignored."
        ),
    ] = None,
    limit: Annotated[
        int,
        Field(description="Maximum number of results to return (default: 50)."),
    ] = 50,
    offset: Annotated[
        int,
        Field(description="Pagination offset (default: 0)."),
    ] = 0,
) -> ListTechnologyTemplatesResponse:
    """List and search OpenLineage technology templates, or get one by ID."""
    if template_id:
        LOGGER.info("list_technology_templates called with template_id=%s", template_id)
        response = await tool_helper_service.execute_get_request(
            url=_technology_template_url(template_id),
            tool_name="list_technology_templates",
        )
        return ListTechnologyTemplatesResponse(
            templates=[_parse_template(response)], total_count=1
        )

    params: dict = {"limit": limit, "offset": offset}
    if query:
        params["query"] = query
    if types:
        params["types"] = types

    LOGGER.info("list_technology_templates called with params=%s", params)
    response = await tool_helper_service.execute_get_request(
        url=_technology_templates_url(),
        params=params,
        tool_name="list_technology_templates",
    )
    templates = [_parse_template(t) for t in response.get("technology_templates", [])]
    return ListTechnologyTemplatesResponse(
        templates=templates,
        total_count=response.get("total_count", len(templates)),
    )


# ---------------------------------------------------------------------------
# Tool 2: create_or_update_technology_template
# ---------------------------------------------------------------------------


@service_registry.tool(
    name="create_or_update_technology_template",
    description="""Create a new custom OpenLineage technology template, or update an existing one.

    Mode is auto-detected: if template_id is omitted a new template is created (POST); if
    template_id is provided the existing template is updated (merge-patch PATCH).

    CREATE mode — use when no existing template matches the technology or hierarchy the user is
    documenting. technology_name, branch_name, group and layers are all required.
    A technology template tells watsonx.data intelligence how to interpret the hierarchy facet in
    OpenLineage dataset events for a given technology.

    Layers define the hierarchy from the most general level (top) to the most specific (bottom).
    Each layer has a 'type' ('non_recursive' for fixed levels, 'recursive' for variable-depth
    levels like folders) and a 'node_type' (the name of the level, e.g. 'Database', 'Schema',
    'Table', 'Bucket', 'Folder', 'File').

    The branch_name must be unique across all templates. Use a descriptive format such as
    'Dataset Mapping for PostgreSQL'. If creation fails because the branch_name already exists,
    append a timestamp and retry.

    group values: 'db' (databases), 'etl' (ETL/ELT tools), 'bi' (BI tools), 'file' (file systems).

    UPDATE mode — provide template_id plus at least one of technology_name, branch_name, group,
    layers. IMPORTANT RESTRICTIONS — only update when BOTH conditions are true:
    1. The template type is 'custom' (NOT 'predefined' or 'predefined_with_specific_handling').
       Predefined templates are system-managed and cannot be modified.
    2. No other lineage sources are currently using this template.
       Modifying layers of a template that other sources depend on will break their lineage
       interpretation. Always confirm with the user before proceeding.
    When a hierarchy mismatch is detected, prefer asking the user to adjust their hierarchy
    before resorting to updating the template.

    Returns the created/updated template. The template UUID is needed for
    create_or_update_namespace_mapping.
    """,
    tags={"lineage"},
    meta={"version": "2.0", "service": "openlineage"},
    annotations={
        "destructiveHint": True,
        "title": "Create or Update OpenLineage Technology Template",
    },
)
@auto_context
async def create_or_update_technology_template(
    template_id: Annotated[
        str | None,
        Field(
            description="UUID of an existing custom technology template to update. Omit to create a new template."
        ),
    ] = None,
    technology_name: Annotated[
        str | None,
        Field(
            description="Name of the technology (e.g. 'PostgreSQL', 'Snowflake'). Required in create mode; in update mode only provide when renaming."
        ),
    ] = None,
    branch_name: Annotated[
        str | None,
        Field(
            description="Unique branch identifier (e.g. 'Dataset Mapping for PostgreSQL'). Required in create mode; in update mode only provide when renaming."
        ),
    ] = None,
    group: Annotated[
        str | None,
        Field(
            description="Technology group: 'db' (databases), 'etl' (ETL tools), 'bi' (BI tools), 'file' (file systems/cloud storage). Required in create mode; in update mode only provide when changing."
        ),
    ] = None,
    layers: Annotated[
        list[dict[str, str]] | None,
        Field(
            description='Hierarchy layers ordered from top (general) to bottom (specific). Each layer: {"type": "non_recursive"|"recursive", "node_type": "<level name>"}. Example: [{"type": "non_recursive", "node_type": "Database"}, {"type": "non_recursive", "node_type": "Schema"}, {"type": "non_recursive", "node_type": "Table"}]. Required in create mode.'
        ),
    ] = None,
) -> CreateOrUpdateTechnologyTemplateResponse:
    """Create (POST) or update (merge-PATCH) an OpenLineage technology template."""
    if template_id:
        patch_body: dict = {}
        if technology_name is not None:
            patch_body["technology_name"] = technology_name
        if branch_name is not None:
            patch_body["branch_name"] = branch_name
        if group is not None:
            patch_body["group"] = TemplateGroup(group).value
        if layers is not None:
            patch_body["layers"] = _serialize_layers(layers)

        if not patch_body:
            raise ValidationError(
                "No fields provided to update for technology template. Provide at least one of "
                "technology_name, branch_name, group, layers.",
                remediation_steps=(
                    "Ask the user which attribute of the technology template should change, then retry with at "
                    "least one of technology_name, branch_name, group or layers."
                ),
            )

        LOGGER.info(
            "create_or_update_technology_template UPDATE id=%s patch_body=%s",
            template_id,
            patch_body,
        )
        response = await tool_helper_service.execute_patch_request(
            url=_technology_template_url(template_id),
            headers={"Content-Type": MERGE_PATCH_CONTENT_TYPE},
            json=patch_body,
            tool_name="create_or_update_technology_template",
        )
        return CreateOrUpdateTechnologyTemplateResponse(
            template=_parse_template(response),
            message=f"Updated technology template '{template_id}'.",
        )

    missing = [
        name
        for name, value in (
            ("technology_name", technology_name),
            ("branch_name", branch_name),
            ("group", group),
            ("layers", layers),
        )
        if not value
    ]
    if missing:
        raise ValidationError(
            f"Missing required field(s) to create a technology template: {', '.join(missing)}.",
            remediation_steps=(
                "Provide values for the missing field(s), asking the user if they are not known, and retry. "
                "To update an existing custom template instead, provide template_id "
                "(use list_technology_templates to find it)."
            ),
        )

    payload = {
        "technology_name": technology_name,
        "branch_name": branch_name,
        "group": TemplateGroup(group).value,
        "layers": _serialize_layers(layers),
    }
    LOGGER.info("create_or_update_technology_template CREATE payload=%s", payload)
    response = await tool_helper_service.execute_post_request(
        url=_technology_templates_url(),
        json=payload,
        tool_name="create_or_update_technology_template",
    )
    template = _parse_template(response)
    return CreateOrUpdateTechnologyTemplateResponse(
        template=template,
        message=f"Created technology template '{template.technology_name}' with id '{template.id}'.",
    )


# ---------------------------------------------------------------------------
# Tool 3: list_namespace_mappings
# ---------------------------------------------------------------------------


@service_registry.tool(
    name="list_namespace_mappings",
    description="""Search for OpenLineage namespace mappings in watsonx.data intelligence, or
    retrieve a single mapping by its UUID.

    Use this tool to check whether a namespace (or namespace prefix) is already mapped to a
    technology template before creating a new mapping.

    IMPORTANT: Check for both exact and prefix matches in the results. A prefix mapping
    (e.g. 'postgresql://') covers all namespaces starting with that prefix, so
    'postgresql://prod-db:5432' is already covered by an existing 'postgresql://' prefix mapping
    and no new mapping is needed.

    Modes:
    - Search (default): filter with query / technology_names / namespace_types and paginate with
      limit / offset.
    - Get by ID: provide mapping_id to retrieve exactly that mapping (other filters are ignored).

    Returns a list of matching mappings with their namespace, matching_mode (exact/prefix),
    namespace_type (job/dataset), associated technology template, optional default_port and
    data_source_definition_asset_id.
    """,
    tags={"lineage"},
    meta={"version": "2.0", "service": "openlineage"},
    annotations={"readOnlyHint": True, "title": "List OpenLineage Namespace Mappings"},
)
@auto_context
async def list_namespace_mappings(  # noqa: PLR0913, PLR0917 # Baseline
    query: Annotated[
        str | None,
        Field(
            description="Substring search in namespace. E.g. 'postgresql://', 'oracle://crm-prod'."
        ),
    ] = None,
    technology_names: Annotated[
        str | None,
        Field(
            description="Filter results by technology name(s) as a comma-separated string (e.g. 'PostgreSQL,Oracle')."
        ),
    ] = None,
    namespace_types: Annotated[
        str | None,
        Field(
            description="Filter by namespace type as a comma-separated string: 'job', 'dataset', or 'job,dataset'."
        ),
    ] = None,
    mapping_id: Annotated[
        str | None,
        Field(
            description="UUID of a single namespace mapping to retrieve. When provided, all filters and pagination are ignored."
        ),
    ] = None,
    limit: Annotated[
        int,
        Field(description="Maximum number of results to return (default: 50)."),
    ] = 50,
    offset: Annotated[
        int,
        Field(description="Pagination offset (default: 0)."),
    ] = 0,
) -> ListNamespaceMappingsResponse:
    """List and search OpenLineage namespace mappings, or get one by ID."""
    if mapping_id:
        LOGGER.info("list_namespace_mappings called with mapping_id=%s", mapping_id)
        response = await tool_helper_service.execute_get_request(
            url=_namespace_mapping_url(mapping_id),
            tool_name="list_namespace_mappings",
        )
        return ListNamespaceMappingsResponse(
            mappings=[_parse_mapping(response)], total_count=1
        )

    params: dict = {"limit": limit, "offset": offset}
    if query:
        params["query"] = query
    if technology_names:
        params["technology_names"] = technology_names
    if namespace_types:
        params["namespace_types"] = namespace_types

    LOGGER.info("list_namespace_mappings called with params=%s", params)
    response = await tool_helper_service.execute_get_request(
        url=_namespace_mappings_url(),
        params=params,
        tool_name="list_namespace_mappings",
    )
    mappings = [_parse_mapping(m) for m in response.get("namespace_mappings", [])]
    return ListNamespaceMappingsResponse(
        mappings=mappings,
        total_count=response.get("total_count", len(mappings)),
    )


def _build_namespace_mapping_patch_body(  # noqa: PLR0913, PLR0917
    namespace: str | None,
    technology_template_id: str | None,
    matching_mode: str | None,
    namespace_type: str | None,
    default_port: int | None,
    data_source_definition_asset_id: str | None,
) -> dict:
    """Build the merge-patch body from the provided fields; raise if nothing to update."""
    patch_body: dict = {}
    if namespace is not None:
        patch_body["namespace"] = namespace
    if technology_template_id is not None:
        patch_body["technology_template"] = {"id": technology_template_id}
    if matching_mode is not None:
        patch_body["matching_mode"] = MatchingMode(matching_mode).value
    if namespace_type is not None:
        patch_body["namespace_type"] = NamespaceType(namespace_type).value
    if default_port is not None:
        patch_body["default_port"] = default_port
    if data_source_definition_asset_id is not None:
        patch_body["data_source_definition_asset_id"] = data_source_definition_asset_id

    if not patch_body:
        raise ValidationError(
            "No fields provided to update for namespace mapping.",
            remediation_steps=(
                "Ask the user which attribute of the namespace mapping should change, then retry with at least one of "
                "namespace, technology_template_id, matching_mode, namespace_type, default_port or "
                "data_source_definition_asset_id."
            ),
        )
    return patch_body


def _build_namespace_mapping_create_payload(  # noqa: PLR0913, PLR0917
    namespace: str | None,
    technology_template_id: str | None,
    matching_mode: str | None,
    namespace_type: str | None,
    default_port: int | None,
    data_source_definition_asset_id: str | None,
) -> dict:
    """Validate required fields and build the POST payload for a new mapping."""
    missing = [
        name
        for name, value in (
            ("namespace", namespace),
            ("technology_template_id", technology_template_id),
            ("matching_mode", matching_mode),
            ("namespace_type", namespace_type),
        )
        if not value
    ]
    if missing:
        raise ValidationError(
            f"Missing required field(s) to create a namespace mapping: {', '.join(missing)}.",
            remediation_steps=(
                "Provide values for the missing field(s), asking the user if they are not known, and retry. "
                "technology_template_id can be found with list_technology_templates. To update an existing "
                "mapping instead, provide mapping_id (use list_namespace_mappings to find it)."
            ),
        )

    payload: dict = {
        "namespace": namespace,
        "technology_template": {"id": technology_template_id},
        "matching_mode": MatchingMode(matching_mode).value,
        "namespace_type": NamespaceType(namespace_type).value,
    }
    if default_port is not None:
        payload["default_port"] = default_port
    if data_source_definition_asset_id:
        payload["data_source_definition_asset_id"] = data_source_definition_asset_id
    return payload


# ---------------------------------------------------------------------------
# Tool 4: create_or_update_namespace_mapping
# ---------------------------------------------------------------------------


@service_registry.tool(
    name="create_or_update_namespace_mapping",
    description="""Create a new OpenLineage namespace mapping, or update an existing one.

    Mode is auto-detected: if mapping_id is omitted a new mapping is created (POST); if mapping_id
    is provided the existing mapping is updated (merge-patch PATCH).

    A namespace mapping links a namespace (or prefix) to a technology template so the system can
    correctly interpret OpenLineage JobEvents whose dataset or job namespaces match.

    CREATE mode requires namespace, technology_template_id, matching_mode and namespace_type.
    UPDATE mode requires mapping_id plus at least one field to change (e.g. to correct a mapping
    that points to the wrong technology template). Unchanged fields can be omitted.

    matching_mode:
    - 'prefix': Preferred for technology-wide coverage. E.g. 'postgresql://' matches all
      PostgreSQL namespaces. Use this whenever possible to minimise the number of mappings.
    - 'exact': For specific connection instances. E.g. 'snowflake://acme-inc-xyz12345'.

    namespace_type:
    - 'dataset': For input/output dataset namespaces (most common). Use for data sources and targets.
    - 'job': For job/ETL process namespaces (less common).

    default_port: Include when the port is NOT part of the namespace string in OpenLineage events
    and is needed for dynamic DSD resolution (e.g. 5432 for PostgreSQL, 1521 for Oracle).

    data_source_definition_asset_id: Leave null for dynamic DSD mapping (recommended). Only set
    when the host and port are missing from events and a specific DSD is required.

    If creation fails with 'namespace already mapped', call list_namespace_mappings with the
    exact namespace to retrieve the existing mapping and verify it points to the correct template.

    Returns the created/updated mapping.
    """,
    tags={"lineage"},
    meta={"version": "2.0", "service": "openlineage"},
    annotations={
        "destructiveHint": True,
        "title": "Create or Update OpenLineage Namespace Mapping",
    },
)
@auto_context
async def create_or_update_namespace_mapping(  # noqa: PLR0913, PLR0917 # Baseline
    mapping_id: Annotated[
        str | None,
        Field(
            description="UUID of an existing namespace mapping to update. Omit to create a new mapping."
        ),
    ] = None,
    namespace: Annotated[
        str | None,
        Field(
            description="Namespace string following OpenLineage conventions (e.g. 'postgresql://', 'snowflake://acme-inc-xyz12345', 'oracle://'). Required in create mode; in update mode only provide when changing the namespace itself."
        ),
    ] = None,
    technology_template_id: Annotated[
        str | None,
        Field(
            description="UUID of the technology template to link this namespace to. Obtain from list_technology_templates or create_or_update_technology_template. Required in create mode."
        ),
    ] = None,
    matching_mode: Annotated[
        str | None,
        Field(
            description="'prefix' (recommended, covers all namespaces starting with this string) or 'exact' (must match exactly). Required in create mode."
        ),
    ] = None,
    namespace_type: Annotated[
        str | None,
        Field(
            description="'dataset' for data source/target namespaces (most common), 'job' for ETL job namespaces. Required in create mode."
        ),
    ] = None,
    default_port: Annotated[
        int | None,
        Field(
            description="Default port number when not included in the namespace (e.g. 5432 for PostgreSQL, 1521 for Oracle, 3306 for MySQL). Omit if port is already in the namespace."
        ),
    ] = None,
    data_source_definition_asset_id: Annotated[
        str | None,
        Field(
            description="UUID of an existing Data Source Definition asset. Leave null for dynamic mapping (recommended)."
        ),
    ] = None,
) -> CreateOrUpdateNamespaceMappingResponse:
    """Create (POST) or update (merge-PATCH) an OpenLineage namespace mapping."""
    if mapping_id:
        patch_body = _build_namespace_mapping_patch_body(
            namespace,
            technology_template_id,
            matching_mode,
            namespace_type,
            default_port,
            data_source_definition_asset_id,
        )
        LOGGER.info(
            "create_or_update_namespace_mapping UPDATE id=%s patch_body=%s",
            mapping_id,
            patch_body,
        )
        response = await tool_helper_service.execute_patch_request(
            url=_namespace_mapping_url(mapping_id),
            headers={"Content-Type": MERGE_PATCH_CONTENT_TYPE},
            json=patch_body,
            tool_name="create_or_update_namespace_mapping",
        )
        return CreateOrUpdateNamespaceMappingResponse(
            mapping=_parse_mapping(response),
            message=f"Updated namespace mapping '{mapping_id}'.",
        )

    payload = _build_namespace_mapping_create_payload(
        namespace,
        technology_template_id,
        matching_mode,
        namespace_type,
        default_port,
        data_source_definition_asset_id,
    )
    LOGGER.info("create_or_update_namespace_mapping CREATE payload=%s", payload)
    response = await tool_helper_service.execute_post_request(
        url=_namespace_mappings_url(),
        json=payload,
        tool_name="create_or_update_namespace_mapping",
    )
    mapping = _parse_mapping(response)
    return CreateOrUpdateNamespaceMappingResponse(
        mapping=mapping,
        message=f"Created namespace mapping for '{mapping.namespace}' with id '{mapping.id}'.",
    )
