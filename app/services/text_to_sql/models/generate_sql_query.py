# Copyright [2025] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

from typing import Optional  # noqa: I001 # Baseline
from pydantic import BaseModel
from pydantic import Field
from app.shared.models import BaseResponseModel


class GenerateSqlQueryRequest(BaseModel):
    """Request model for generating SQL query."""

    container_id_or_name: Optional[str] = Field(  # noqa: UP045 # Baseline
        default=None,
        description="The id or name of the container containing the data to query.",
    )
    container_type: Optional[str] = Field(  # noqa: UP045 # Baseline
        default=None,
        description='Type of the container, either "catalog" or "project".',
    )
    request: str = Field(..., description="The question the user raised.")
    connection_ids: Optional[list[str]] = Field(  # noqa: UP045 # Baseline
        default=None,
        description="When specified, only assets that were imported through these specific connections and belong to the current project are considered.",
    )
    data_source_definition_asset_id: Optional[str] = Field(  # noqa: UP045 # Baseline
        default=None,
        description="When specified, all assets in the current container that are associated (directly or indirectly) with this data source definition will be included.",
    )
    document_library_ids: Optional[list[str]] = Field(  # noqa: UP045 # Baseline
        default=None,
        description="(For Lakehouse only) Restricts schema linking to assets within the specified document libraries.",
    )
    instructions: Optional[list[str]] = Field(  # noqa: UP045 # Baseline
        default=None,
        description="Optional field to provide generic instructions to the generation model. These instructions can be used to format the generated output in a desired way.",
    )


class GenerateSqlQueryResponse(BaseResponseModel):
    generated_sql_query: str = Field(..., description="Generated SQL query")
    message: str = Field(
        default=(
            "SQL query generated successfully. "
            "Return the SQL to the user and let them know they can save it as a data asset using the create_asset_from_sql_query tool if they wish. "
        ),
        description="Status message with guidance on what to do after receiving the generated SQL query.",
    )
