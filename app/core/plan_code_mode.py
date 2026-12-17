# Copyright [2025] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

"""Code Mode variant whose ``execute`` tool requires a user-facing plan.

Instructions in prose ("show the plan first") are skipped by some models. Making the
plan a required argument of ``execute`` means the model cannot run anything without
writing it, and MCP clients display tool arguments in their approval UI and
transcript, so the plan is always visible to the user.
"""

from typing import Annotated, Any

from fastmcp.experimental.transforms.code_mode import CodeMode
from fastmcp.server.context import Context
from fastmcp.tools.base import Tool
from pydantic import Field

PLAN_MIN_LENGTH = 20

PLAN_DESCRIPTION = (
    "Execution plan shown to the user BEFORE anything runs. A numbered list of "
    "the steps the code runs, in order, one per tool call: the tool, its key "
    "arguments, whether it is read-only or changes state, and any condition "
    "under which it runs. Do not mention module names or numbers, and do not "
    "list steps that are not being run. "
    "Write this first, then the code."
)


class PlanCodeMode(CodeMode):
    """CodeMode whose ``execute`` tool takes a required ``plan`` argument."""

    def _make_execute_tool(self) -> Tool:
        base_tool = super()._make_execute_tool()
        base_fn = base_tool.fn  # type: ignore[attr-defined]

        async def execute(
            plan: Annotated[
                str, Field(min_length=PLAN_MIN_LENGTH, description=PLAN_DESCRIPTION)
            ],
            code: Annotated[
                str,
                Field(
                    description=(
                        "Python async code to execute tool calls via "
                        "call_tool(name, arguments)"
                    )
                ),
            ],
            ctx: Context = None,  # type: ignore[assignment]
        ) -> Any:  # noqa: ANN401 # tool result type is defined by the sandbox
            """Execute tool calls using Python code, after stating the plan."""
            return await base_fn(code=code, ctx=ctx)

        return Tool.from_function(
            fn=execute,
            name=self.execute_tool_name,
            description=self._build_execute_description(),
        )
