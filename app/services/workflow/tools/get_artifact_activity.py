# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

"""
Tool for retrieving artifact activity history from a workflow_id or task_id.

Resolves the artifact_id from the workflow variables and returns the full
activity history (user tasks) for that artifact, mirroring the WKC UI
Activity Tracker behaviour.
"""

from typing import Annotated

from fastmcp.server.context import Context
from pydantic import Field

from app.core.registry import service_registry
from app.services.constants import WORKFLOW_BASE_ENDPOINT, WORKFLOW_TASK_ENDPOINT
from app.services.workflow.models.get_artifact_activity import (
    GetArtifactActivityRequest,
    GetArtifactActivityResponse,
)
from app.services.workflow.tools.list_user_tasks_approval_data_for_artifact import (
    _query_user_tasks_by_artifact,
)
from app.services.workflow.utils.task_utils import _convert_variables_to_dict
from app.services.workflow.utils.user_task_formatters import format_user_tasks_as_table
from app.shared.exceptions.base import ExternalAPIError, ServiceError
from app.shared.logging import LOGGER, auto_context
from app.shared.utils.client_detection import supports_rich_text_format
from app.shared.utils.tool_helper_service import tool_helper_service


async def _fetch_workflow_id_from_task(task_id: str) -> str:
    """
    Fetch the workflow_id associated with a given task_id.

    Args:
        task_id: The workflow user task ID.

    Returns:
        The workflow_id extracted from the task metadata.

    Raises:
        ServiceError: If workflow_id is not present in the response.
        ExternalAPIError: On network failures.
    """
    try:
        response = await tool_helper_service.execute_get_request(
            url=f"{tool_helper_service.base_url}{WORKFLOW_TASK_ENDPOINT}/{task_id}",
        )
        if not isinstance(response, dict):
            raise ServiceError(
                f"Unexpected response type '{type(response).__name__}' while fetching task '{task_id}'.",
                service="workflow",
                tool="get_artifact_activity",
                remediation_steps="Verify the task_id is valid and retry the operation.",
            )
        workflow_id = response.get("metadata", {}).get("workflow_id")
        if not workflow_id:
            raise ServiceError(
                f"Could not resolve workflow_id from task '{task_id}'. "
                "The task response did not include a workflow_id in its metadata.",
                service="workflow",
                tool="get_artifact_activity",
                remediation_steps=(
                    "Verify the task_id is correct and belongs to an active or completed workflow. "
                    "Use get_my_workflow_inbox_tasks to retrieve valid task IDs."
                ),
            )
        return workflow_id
    except ServiceError:
        raise
    except (ConnectionError, TimeoutError) as e:
        error_msg = f"Network error while fetching task '{task_id}': {e!s}"
        LOGGER.error(error_msg)
        raise ExternalAPIError(
            error_msg,
            service="workflow",
            tool="get_artifact_activity",
            remediation_steps="Check network connectivity and retry the operation.",
        ) from e
    except Exception as e:
        error_msg = f"Unexpected error fetching task '{task_id}': {e!s}"
        LOGGER.error(error_msg)
        raise ServiceError(
            error_msg,
            service="workflow",
            tool="get_artifact_activity",
            remediation_steps="Verify your authentication credentials and that the task_id is valid.",
        ) from e


async def _fetch_artifact_id_from_workflow(
    workflow_id: str,
) -> tuple[str, str | None, str | None]:
    """
    Fetch artifact_id, artifact_name, and artifact_type from workflow variables.

    Args:
        workflow_id: The workflow ID.

    Returns:
        Tuple of (artifact_id, artifact_name, artifact_type).
        artifact_name and artifact_type may be None if not present in variables.

    Raises:
        ServiceError: If artifact_id is not present in workflow variables.
        ExternalAPIError: On network failures.
    """
    try:
        response = await tool_helper_service.execute_get_request(
            url=f"{tool_helper_service.base_url}{WORKFLOW_BASE_ENDPOINT}/{workflow_id}",
        )
        if not isinstance(response, dict):
            raise ServiceError(
                f"Unexpected response type '{type(response).__name__}' while fetching workflow '{workflow_id}'.",
                service="workflow",
                tool="get_artifact_activity",
                remediation_steps="Verify the workflow_id is valid and retry the operation.",
            )
        variables = _convert_variables_to_dict(
            response.get("entity", {}).get("variables", [])
        )
        artifact_id = variables.get("artifact_id")
        if not artifact_id:
            raise ServiceError(
                f"Could not resolve artifact_id from workflow '{workflow_id}'. "
                "The workflow variables do not contain an artifact_id. "
                "The workflow may not be associated with a glossary artifact.",
                service="workflow",
                tool="get_artifact_activity",
                remediation_steps=(
                    "Verify the workflow_id is correct and is associated with a "
                    "glossary term or data class. Use list_workflows to find valid workflow IDs."
                ),
            )
        artifact_name: str | None = variables.get("artifact_name")
        artifact_type: str | None = variables.get("artifact_type")
        return artifact_id, artifact_name, artifact_type
    except ServiceError:
        raise
    except (ConnectionError, TimeoutError) as e:
        error_msg = f"Network error while fetching workflow '{workflow_id}': {e!s}"
        LOGGER.error(error_msg)
        raise ExternalAPIError(
            error_msg,
            service="workflow",
            tool="get_artifact_activity",
            remediation_steps="Check network connectivity and retry the operation.",
        ) from e
    except Exception as e:
        error_msg = f"Unexpected error fetching workflow '{workflow_id}': {e!s}"
        LOGGER.error(error_msg)
        raise ServiceError(
            error_msg,
            service="workflow",
            tool="get_artifact_activity",
            remediation_steps="Verify your authentication credentials and that the workflow_id is valid.",
        ) from e


get_artifact_activity_description = """
Get the activity history (user tasks) of a glossary artifact from a workflow_id or task_id.
Resolves the artifact_id internally — never ask the user for it.
Returns the activity history plus resolved artifact_id, artifact_name, and artifact_type
for use in follow-up calls to get_artifact_details or list_user_task_approval_data.
Make sure to use a request json object for the parameters.
"""


async def _get_artifact_activity(
    request: GetArtifactActivityRequest,
    ctx: Context | None,
) -> GetArtifactActivityResponse:
    """
    Get activity history for an artifact identified by workflow_id or task_id.

    Args:
        request: GetArtifactActivityRequest with workflow_id or task_id.
        ctx: Optional MCP Context for client detection.

    Returns:
        GetArtifactActivityResponse with resolved artifact fields and user tasks.
    """
    LOGGER.info(
        f"Calling get_artifact_activity with workflow_id={request.workflow_id}, "
        f"task_id={request.task_id}, draft={request.draft}, format={request.format}"
    )

    # Auto-downgrade table format for non-rich-text clients
    if (
        ctx is not None
        and not supports_rich_text_format(ctx)
        and request.format == "table"
    ):
        LOGGER.info(
            "Client without rich text support detected: switching format from 'table' to 'json'"
        )
        request.format = "json"

    # Step 1: resolve workflow_id if task_id was provided
    workflow_id = request.workflow_id
    if not (workflow_id and workflow_id.strip()):
        workflow_id = await _fetch_workflow_id_from_task(request.task_id)  # type: ignore[arg-type]

    # Step 2: resolve artifact_id (and optional name/type) from workflow variables
    artifact_id, artifact_name, artifact_type = await _fetch_artifact_id_from_workflow(
        workflow_id
    )

    # Step 3: fetch the activity history
    user_tasks = await _query_user_tasks_by_artifact(
        artifact_id=artifact_id,
        draft=request.draft,
        max_results=request.max_results,
    )

    # Step 4: build response
    formatted_output: str | None = None
    if request.format == "table":
        formatted_output = format_user_tasks_as_table(
            user_tasks=user_tasks,
            base_url=str(tool_helper_service.base_url),
        )

    return GetArtifactActivityResponse(
        artifact_id=artifact_id,
        artifact_name=artifact_name,
        artifact_type=artifact_type,
        workflow_id=workflow_id,
        user_tasks=user_tasks,
        total_count=len(user_tasks),
        formatted_output=formatted_output,
    )


@service_registry.tool(
    name="get_artifact_activity",
    annotations={
        "readOnlyHint": True,
        "title": "Get Activity History for an Artifact from a Workflow or Task",
    },
    description=get_artifact_activity_description,
    tags={
        "workflow",
        "glossary",
        "artifacts",
        "governance",
        "metadata_management_and_governance",
    },
    meta={"version": "1.0", "service": "workflow"},
)
@auto_context
async def get_artifact_activity(  # noqa: PLR0913  # ctx injected by @auto_context, not a real arg
    workflow_id: Annotated[
        str | None,
        Field(
            description="The workflow ID to resolve the artifact from. Mutually exclusive with task_id."
        ),
    ] = None,
    task_id: Annotated[
        str | None,
        Field(
            description="The task ID to resolve the workflow and artifact from. Mutually exclusive with workflow_id."
        ),
    ] = None,
    draft: Annotated[
        bool,
        Field(
            description="True for draft artifacts (active workflows), False for published (completed workflows)."
        ),
    ] = True,
    max_results: Annotated[
        int,
        Field(description="Maximum number of user tasks to return.", ge=1, le=100),
    ] = 50,
    format: Annotated[  # noqa: A002  # shadows built-in; name required by MCP tool schema
        str,
        Field(
            description="Output format: 'table' for formatted markdown table, 'json' for raw data."
        ),
    ] = "table",
    ctx: Context | None = None,
) -> GetArtifactActivityResponse:
    """Wrapper version of get_artifact_activity."""
    request = GetArtifactActivityRequest(
        workflow_id=workflow_id,
        task_id=task_id,
        draft=draft,
        max_results=max_results,
        format=format,
    )
    return await _get_artifact_activity(request, ctx)
