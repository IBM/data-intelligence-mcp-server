# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

from enum import StrEnum

from pydantic import BaseModel, Field

from app.shared.models import BaseResponseModel

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class TemplateType(StrEnum):
    CUSTOM = "custom"
    PREDEFINED = "predefined"
    PREDEFINED_WITH_SPECIFIC_HANDLING = "predefined_with_specific_handling"


class MappingType(StrEnum):
    CUSTOM = "custom"
    PREDEFINED = "predefined"


class TemplateGroup(StrEnum):
    DB = "db"
    ETL = "etl"
    BI = "bi"
    FILE = "file"


class LayerType(StrEnum):
    NON_RECURSIVE = "non_recursive"
    RECURSIVE = "recursive"


class MatchingMode(StrEnum):
    EXACT = "exact"
    PREFIX = "prefix"


class NamespaceType(StrEnum):
    JOB = "job"
    DATASET = "dataset"


# ---------------------------------------------------------------------------
# Shared sub-models
# ---------------------------------------------------------------------------


class HierarchyLayer(BaseModel):
    type: LayerType = Field(..., description="Layer type: non_recursive or recursive")
    node_type: str = Field(
        ...,
        description="Name of the hierarchy level, e.g. 'Database', 'Schema', 'Table'",
    )


class TechnologyTemplateRef(BaseModel):
    """Reference to a technology template as returned inside a namespace mapping response."""

    id: str = Field(..., description="UUID of the technology template")
    technology_name: str | None = Field(None, description="Name of the technology")
    branch_name: str | None = Field(None, description="Unique branch identifier")


# ---------------------------------------------------------------------------
# Technology Template models
# ---------------------------------------------------------------------------


class TechnologyTemplate(BaseModel):
    """A single technology template returned by the API."""

    id: str = Field(..., description="Template UUID")
    technology_name: str = Field(..., description="Name of the technology")
    branch_name: str = Field(..., description="Unique branch identifier")
    type: TemplateType = Field(..., description="Template type")
    group: TemplateGroup = Field(..., description="Technology group")
    layers: list[HierarchyLayer] = Field(
        default_factory=list, description="Hierarchy layers"
    )
    last_modified_time: int | None = Field(
        None, description="Last modification timestamp (epoch ms)"
    )


class ListTechnologyTemplatesResponse(BaseResponseModel):
    templates: list[TechnologyTemplate] = Field(default_factory=list)
    total_count: int = Field(0)


class CreateOrUpdateTechnologyTemplateResponse(BaseResponseModel):
    template: TechnologyTemplate | None = Field(None)
    message: str | None = Field(None)


# ---------------------------------------------------------------------------
# Namespace Mapping models
# ---------------------------------------------------------------------------


class NamespaceMapping(BaseModel):
    """A single namespace mapping returned by the API."""

    id: str = Field(..., description="Mapping UUID")
    type: MappingType = Field(..., description="Mapping type: custom or predefined")
    namespace: str = Field(..., description="The namespace string")
    technology_template: TechnologyTemplateRef | None = Field(
        None, description="Associated technology template"
    )
    matching_mode: MatchingMode = Field(..., description="exact or prefix")
    namespace_type: NamespaceType = Field(..., description="job or dataset")
    default_port: int | None = Field(None, description="Optional default port")
    data_source_definition_asset_id: str | None = Field(
        None, description="Optional DSD UUID"
    )


class ListNamespaceMappingsResponse(BaseResponseModel):
    mappings: list[NamespaceMapping] = Field(default_factory=list)
    total_count: int = Field(0)


class CreateOrUpdateNamespaceMappingResponse(BaseResponseModel):
    mapping: NamespaceMapping | None = Field(None)
    message: str | None = Field(None)
