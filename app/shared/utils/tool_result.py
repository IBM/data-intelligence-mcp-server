# Copyright [2026] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

"""Helpers for tools that return raw text content instead of JSON-serialized models."""

from typing import Any

from fastmcp.tools import ToolResult
from mcp_types import TextContent


def is_tool_result_type(return_type: Any) -> bool:
    """Return True if the given return annotation is ToolResult or its subclass."""
    return isinstance(return_type, type) and issubclass(return_type, ToolResult)


def text_tool_result(*texts: str, is_error: bool = False) -> ToolResult:
    """Build a ToolResult made only of text blocks (no structured content)."""
    return ToolResult(
        content=[TextContent(type="text", text=text) for text in texts],
        is_error=is_error,
    )


def error_tool_result(
    error_message: str, remediation_steps: str | None = ""
) -> ToolResult:
    """Build an error ToolResult with a single human-readable text block."""
    lines = [f"error: {error_message}"]
    if remediation_steps:
        lines.append(f"remediation_steps: {remediation_steps}")
    return text_tool_result("\n".join(lines), is_error=True)
