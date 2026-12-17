# Copyright [2025] [IBM]
# Licensed under the Apache License, Version 2.0 (http://www.apache.org/licenses/LICENSE-2.0)
# See the LICENSE file in the project root for license information.

"""Workflow specifications for Code Mode.

A workflow spec (YAML under ``specs/``) is the source of truth for a multi-step
workflow: which tools run, in what order, which steps are conditional, and what
counts as success. The ``get_workflow_spec`` discovery tool renders the matching
spec together with the *live* parameter schemas of every tool it references, so
the model can read one document and complete the whole workflow in a single
``execute`` call instead of discovering tools and schemas one by one.
"""

import json
import re
import sys
from collections.abc import Sequence
from pathlib import Path
from typing import Annotated, Any

import yaml
from fastmcp.experimental.transforms.code_mode import GetToolCatalog
from fastmcp.server.context import Context
from fastmcp.server.transforms.search.base import serialize_tools_for_output_markdown
from fastmcp.tools.base import Tool

SPECS_DIR = Path(__file__).parent.parent.parent / "specs"
GET_WORKFLOW_SPEC_TOOL_NAME = "get_workflow_spec"
MAX_SPECS_PER_QUERY = 3

_PLACEHOLDER_RE = re.compile(r"\{\{(\w+)\}\}")
_TOKEN_RE = re.compile(r"[a-z0-9]+")
_STOPWORDS = frozenset(
    {"a", "an", "and", "as", "at", "for", "if", "in", "it", "of", "on", "or", "the"}
    | {"to", "with", "i", "me", "my", "please", "that", "this", "is", "does", "not"}
)


def load_workflow_specs(specs_dir: Path = SPECS_DIR) -> list[dict[str, Any]]:
    """Load every ``*.yaml`` workflow spec under ``specs_dir`` (recursively)."""
    if not specs_dir.is_dir():
        return []
    specs: list[dict[str, Any]] = []
    for path in sorted(specs_dir.rglob("*.yaml")):
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8"))
        except (OSError, yaml.YAMLError) as e:
            print(
                f"Warning: Could not load workflow spec '{path}': {e}", file=sys.stderr
            )
            continue
        if isinstance(data, dict) and data.get("flow_id") and data.get("turns"):
            specs.append(data)
        else:
            print(f"Warning: Skipping invalid workflow spec '{path}'", file=sys.stderr)
    return specs


def _tokens(text: str) -> set[str]:
    return set(_TOKEN_RE.findall(text.lower())) - _STOPWORDS


def _spec_tool_calls(spec: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        call
        for turn in spec.get("turns", [])
        for call in (turn.get("expect") or {}).get("tool_calls", [])
    ]


def _spec_text(spec: dict[str, Any]) -> str:
    parts = [
        str(spec.get("flow_id", "")),
        str(spec.get("title", "")),
        str(spec.get("description", "")),
    ]
    for turn in spec.get("turns", []):
        parts += [
            str(turn.get("input", "")),
            str(turn.get("title", "")),
            str(turn.get("use_when", "")),
        ]
    parts += [
        str(call.get("name", "")).replace("_", " ") for call in _spec_tool_calls(spec)
    ]
    return " ".join(parts)


def match_specs(specs: Sequence[dict[str, Any]], query: str) -> list[dict[str, Any]]:
    """Return the specs relevant to ``query``, best match first."""
    wanted = query.strip()
    exact = [s for s in specs if s["flow_id"] == wanted]
    if exact:
        return exact
    query_tokens = _tokens(query)
    scored = [(len(query_tokens & _tokens(_spec_text(s))), s) for s in specs]
    scored = [item for item in scored if item[0] > 0]
    scored.sort(key=lambda item: item[0], reverse=True)
    return [s for _, s in scored[:MAX_SPECS_PER_QUERY]]


def _step_flags(call: dict[str, Any]) -> list[str]:
    flags: list[str] = []
    if call.get("optional"):
        flags.append(
            "CONDITIONAL: run only when the workflow needs it, "
            "judged from earlier results"
        )
    if call.get("expect_error"):
        flags.append(
            "an error here is an expected, meaningful result (e.g. not found): "
            "catch it with try/except and branch on it, do not abort"
        )
    if call.get("writes"):
        flags.append("WRITE operation: changes state")
    return flags


def _tool_summary(name: str, tools_by_name: dict[str, Tool]) -> str:
    """First line of the tool's description, or an empty string."""
    tool = tools_by_name.get(name)
    description = (tool.description or "").strip() if tool else ""
    return description.split("\n", 1)[0].strip() if description else ""


def _plan_step_notes(call: dict[str, Any]) -> list[str]:
    notes = ["changes state" if call.get("writes") else "read-only"]
    if call.get("optional"):
        notes.append("only runs if needed, based on earlier results")
    if call.get("expect_error"):
        notes.append("an error (e.g. not found) is an expected outcome")
    return notes


def _module_label(turn: dict[str, Any]) -> str:
    """Stable label for a turn: its number plus its id when it has one."""
    label = f"Module {turn.get('turn', '?')}"
    return f"{label} `{turn['id']}`" if turn.get("id") else label


def render_plan(spec: dict[str, Any], tools_by_name: dict[str, Tool]) -> list[str]:
    """Render the module catalog: when each module applies and the tools it invokes."""
    lines = [
        "## Modules (pick only the ones the request needs)",
        "This workflow is split into independent modules. Do NOT run all of "
        "them by default: choose the modules that match the user's intent, "
        "and combine several (always in ascending module order) when the "
        "request spans them.",
        "",
    ]
    for turn in spec["turns"]:
        title = turn.get("title", "")
        lines.append(f"- {_module_label(turn)}" + (f": {title}" if title else ""))
        if turn.get("use_when"):
            lines.append(f"  - use when: {turn['use_when']}")
        if turn.get("requires"):
            lines.append(f"  - requires: {turn['requires']}")
        for call in (turn.get("expect") or {}).get("tool_calls", []):
            summary = _tool_summary(call["name"], tools_by_name)
            lines.append(
                f"  - tool `{call['name']}`"
                + (f": {summary}" if summary else "")
                + f" ({'; '.join(_plan_step_notes(call))})"
            )
    lines.append("")
    return lines


_PLAN_BLOCK = (
    "## REQUIRED: pass the plan to `execute`\n"
    "The `execute` tool has a required `plan` argument. Fill it with the steps "
    "your `code` will run, in order, with the inputs taken from the request, "
    "and write it before the `code`. List only the steps of the code, one per "
    "tool call; do not mention module names or numbers, and do not list steps "
    "or modules that are not being run. Also state the plan as "
    "visible text if you can. Then call `execute` in the same turn without "
    "waiting for a reply.\n\n"
    "**Execution plan**\n"
    "1. `<tool>`: <what it does> with <key inputs filled in> (<read-only | "
    "changes state>; <runs always | runs only if <condition>>)\n"
    "2. ... one numbered step per tool call, in the order the code runs them\n"
)


_EXECUTION_RULES: tuple[str, ...] = (
    "## Execution rules",
    (
        "- Pass the plan above as the `plan` argument of `execute`, as the "
        "section requires. Then run it right away in the same turn."
    ),
    (
        "- Select modules from the user's intent. Run only the modules the "
        "request asks for; run several when it spans them, in ascending module "
        "order regardless of the order the user phrased them. If the request "
        "covers the whole onboarding, run every module."
    ),
    (
        "- A module's `requires` is satisfied either by an earlier module in "
        "this same run or by something that already exists. Do not run an "
        "unrequested module just to satisfy a requirement; if the requirement "
        "turns out to be unmet, report it."
    ),
    (
        "- Take the `{{NAME}}` inputs of the selected modules from the user's "
        "request and substitute them. If a selected module is missing an input, "
        "ask the user instead of guessing, before calling `execute`."
    ),
    (
        "- Run ALL selected modules in ONE `execute` call: chain "
        "`await call_tool(name, params)` in the order above and `return` a "
        "dict with the outcome of every step you ran or skipped, grouped by "
        "module."
    ),
    "- Do not call `search` or `get_schema`; the schemas below are complete.",
    "- Use only the tools of the selected modules.",
)


def _render_call(step: int, call: dict[str, Any]) -> list[str]:
    """Render one numbered tool-call step."""
    return [
        f"{step}. `{call['name']}`",
        (
            f"   - arguments: `{json.dumps(call.get('parameters', {}))}` "
            f"({call.get('match', 'exact')} match: add any further arguments "
            "the schema requires)"
        ),
        *[f"   - {flag}" for flag in _step_flags(call)],
    ]


def _render_turn(
    turn: dict[str, Any], step: int, used_tools: list[str]
) -> tuple[list[str], int]:
    """Render one module; return its lines and the updated step counter.

    Tool names first seen in this module are appended to ``used_tools``.
    """
    expect = turn.get("expect") or {}
    title = turn.get("title", "")
    placeholders = sorted(set(_PLACEHOLDER_RE.findall(json.dumps(turn))))
    lines = [
        f"## {_module_label(turn)}" + (f": {title}" if title else ""),
        f"Request pattern: {turn.get('input', '')}",
    ]
    if placeholders:
        lines.append(
            "Inputs: " + ", ".join(f"`{{{{{name}}}}}`" for name in placeholders)
        )
    lines += [
        (
            f"Steps run in `{expect.get('ordering', 'sequential')}` order; "
            "pass values from earlier results into later steps."
        ),
        "",
    ]
    for call in expect.get("tool_calls", []):
        step += 1
        if call["name"] not in used_tools:
            used_tools.append(call["name"])
        lines += _render_call(step, call)
    criteria = [
        r["criteria"]
        for r in (turn.get("judge") or {}).get("rubrics", [])
        if r.get("criteria")
    ]
    if criteria:
        lines += ["", "Success criteria (when this module runs):"]
        lines += [f"- {c}" for c in criteria]
    lines.append("")
    return lines, step


def render_spec(spec: dict[str, Any], tools_by_name: dict[str, Tool]) -> str:
    """Render one spec as the document the model executes from."""
    constraints = spec.get("constraints") or {}
    lines = [
        f"# Workflow `{spec['flow_id']}`: {spec.get('title', '')}",
        str(spec.get("description", "")),
        "",
        _PLAN_BLOCK,
        "",
    ]

    lines += render_plan(spec, tools_by_name)

    step = 0
    used_tools: list[str] = []
    for turn in spec["turns"]:
        turn_lines, step = _render_turn(turn, step, used_tools)
        lines += turn_lines

    lines += _EXECUTION_RULES
    if constraints.get("max_total_tool_calls"):
        lines.append(
            f"- At most {constraints['max_total_tool_calls']} `call_tool` calls."
        )
    lines.append("")

    schemas = [tools_by_name[n] for n in used_tools if n in tools_by_name]
    missing = [n for n in used_tools if n not in tools_by_name]
    lines.append("## Tool schemas")
    if schemas:
        lines.append(serialize_tools_for_output_markdown(schemas))
    if missing:
        lines.append(f"Not available to this user: {', '.join(missing)}")
    return "\n".join(lines)


class WorkflowSpecs:
    """Discovery tool factory that serves workflow specs to Code Mode."""

    def __init__(self, *, specs: list[dict[str, Any]] | None = None) -> None:
        self._specs = load_workflow_specs() if specs is None else specs

    @property
    def specs(self) -> list[dict[str, Any]]:
        return self._specs

    def __call__(self, get_catalog: GetToolCatalog) -> Tool:
        specs = self._specs
        catalog_listing = "\n".join(
            f"- {s['flow_id']}: {s.get('title', '')}" for s in specs
        )

        async def get_workflow_spec(
            query: Annotated[
                str,
                "The user's request, or an exact flow_id, used to pick the workflow",
            ],
            ctx: Context = None,  # type: ignore[assignment]
        ) -> str:
            """Get the workflow spec matching a request."""
            matched = match_specs(specs, query)
            if not matched:
                return (
                    "No workflow spec matches this request. Available workflows:\n"
                    f"{catalog_listing or '(none)'}\n"
                    "Fall back to `search` to discover individual tools."
                )
            catalog = await get_catalog(ctx)
            tools_by_name = {t.name: t for t in catalog}
            return "\n\n---\n\n".join(render_spec(s, tools_by_name) for s in matched)

        return Tool.from_function(
            fn=get_workflow_spec,
            name=GET_WORKFLOW_SPEC_TOOL_NAME,
            description=(
                "FIRST step for any request. Returns the workflow spec matching the "
                "request: ordered steps, conditional logic, success criteria and the "
                "full schemas of every tool involved, so the whole workflow can be "
                "run in one `execute` call. Available workflows:\n" + catalog_listing
            ),
        )
