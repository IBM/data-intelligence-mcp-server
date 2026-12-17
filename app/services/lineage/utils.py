# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

"""Common utility functions for lineage services."""

from typing import Callable, TypeVar, Any  # noqa: F401, I001, UP035 # Baseline

from fastmcp.tools import ToolResult
from ldf import json_to_lineage_format

from app.services.lineage.constants import (
    HTTP_STATUS_500_INTERNAL_SERVER_ERROR,
    LDF_EXCLUDE_FIELDS,
    NO_LINEAGE_ASSETS_FOUND_MESSAGE,
)
from app.services.lineage.models.get_lineage_graph import GetLineageGraphResponse
from app.services.lineage.models.search_lineage_assets import (
    SearchLineageAssetsResponse,
)
from app.shared.exceptions.base import ExternalAPIError, ServiceError
from app.shared.logging import LOGGER
from app.shared.utils.tool_result import error_tool_result, text_tool_result

T = TypeVar("T")


def handle_500_error(
    error: ExternalAPIError, error_response_factory: Callable[[], T]
) -> T:
    """
    Check if an ExternalAPIError is a 500 error and return appropriate response.
    """
    error_message_lower = str(error.message).lower()
    status_pattern = f"status: {HTTP_STATUS_500_INTERNAL_SERVER_ERROR}".lower()

    # Check for both formats: "status: 500" and "(status: 500)"
    if (
        f"({status_pattern})" in error_message_lower
        or status_pattern in error_message_lower
    ):
        return error_response_factory()

    # Not a 500 error, re-raise the original exception
    raise error


def graph_to_ldf(graph: dict[str, Any]) -> str:
    """Convert a lineage graph dict to LDF text.

    Applies the standard options (compact, exclude_fields, no_urls, legend).
    Raises ServiceError on any conversion failure.
    """
    try:
        return json_to_lineage_format(
            graph,
            {
                "compact": True,
                "exclude_fields": LDF_EXCLUDE_FIELDS,
                "no_urls": True,
                "legend": True,
            },
        )
    except Exception as e:
        LOGGER.error(f"Failed to convert lineage graph to LDF: {e}")
        raise ServiceError(
            f"Failed to convert the lineage graph to LDF: {e}",
            remediation_steps="Try calling this tool again. If the problem persists, report it to the administrator.",
        ) from e


def _failed_response_to_tool_result(
    response: GetLineageGraphResponse | SearchLineageAssetsResponse,
) -> ToolResult:
    """Build an error ToolResult from a response model with success=False."""
    return error_tool_result(response.error or "", response.remediation_steps)


def get_lineage_graph_tool_result(response: GetLineageGraphResponse) -> ToolResult:
    """
    Convert GetLineageGraphResponse to a ToolResult with raw text blocks.

    Success: block 1 is the raw LDF text, block 2 is `url: <address>`.
    Failure: a single error block with `is_error=True`.
    """
    if not response.success:
        return _failed_response_to_tool_result(response)
    return text_tool_result(response.lineage_graph or "", f"url: {response.url}")


def search_lineage_assets_tool_result(
    response: SearchLineageAssetsResponse,
) -> ToolResult:
    """
    Convert SearchLineageAssetsResponse to a ToolResult with raw text blocks.

    Success: block 1 is the raw LDF text (or a "no assets" message when there is
    nothing to show), block 2 is `response_is_complete: true|false`.
    Failure: a single error block with `is_error=True`.
    """
    if not response.success:
        return _failed_response_to_tool_result(response)
    return text_tool_result(
        response.lineage_graph or NO_LINEAGE_ASSETS_FOUND_MESSAGE,
        f"response_is_complete: {str(response.response_is_complete).lower()}",
    )
