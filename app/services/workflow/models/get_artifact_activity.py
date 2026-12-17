# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

"""
Models for get_artifact_activity tool.

Request and response Pydantic models for resolving artifact activity
from a workflow_id or task_id.
"""

from pydantic import BaseModel, Field, model_validator

from app.services.workflow.models.list_user_tasks_approval_data_for_artifact import (
    UserTask,
)
from app.shared.models import BaseResponseModel


class GetArtifactActivityRequest(BaseModel):
    """Request model for get_artifact_activity."""

    workflow_id: str | None = Field(
        None,
        description="The workflow ID to resolve the artifact from. Mutually exclusive with task_id.",
    )
    task_id: str | None = Field(
        None,
        description="The task ID to resolve the workflow and artifact from. Mutually exclusive with workflow_id.",
    )
    draft: bool = Field(
        True,
        description="True for draft artifacts (active workflows), False for published (completed workflows).",
    )
    max_results: int = Field(
        50,
        description="Maximum number of user tasks to return.",
        ge=1,
        le=100,
    )
    format: str = Field(
        "table",
        description="Output format: 'table' for formatted markdown table, 'json' for raw data.",
    )

    @model_validator(mode="after")
    def validate_exactly_one_id(self) -> "GetArtifactActivityRequest":
        """Exactly one of workflow_id or task_id must be provided."""
        has_workflow = bool(self.workflow_id and self.workflow_id.strip())
        has_task = bool(self.task_id and self.task_id.strip())
        if has_workflow == has_task:  # both True or both False
            raise ValueError(
                "Provide exactly one of workflow_id or task_id, not both and not neither."
            )
        return self


class GetArtifactActivityResponse(BaseResponseModel):
    """Response model for get_artifact_activity."""

    artifact_id: str | None = Field(
        None,
        description="The resolved artifact ID. Can be used in get_artifact_details or list_user_task_approval_data.",
    )
    artifact_name: str | None = Field(
        None,
        description="The resolved artifact name.",
    )
    artifact_type: str | None = Field(
        None,
        description="The artifact type (e.g., 'glossary_term', 'data_class').",
    )
    workflow_id: str = Field(
        ...,
        description="The workflow ID (resolved or passed directly).",
    )
    user_tasks: list[UserTask] | None = Field(
        None,
        description="Activity history as a list of user tasks.",
    )
    total_count: int = Field(
        ...,
        description="Total number of user tasks returned.",
    )
    formatted_output: str | None = Field(
        None,
        description="Formatted markdown table when format='table', None for 'json'.",
    )
