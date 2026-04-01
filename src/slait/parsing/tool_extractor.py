"""Extract tool call representations from turn content."""

from __future__ import annotations

import re

from slait.models.transcript import ToolCall

# Matches tool call blocks in various transcript formats
_TOOL_BLOCK_RE = re.compile(
    r"<tool_use>\s*<name>(.*?)</name>.*?<input>(.*?)</input>.*?</tool_use>",
    re.DOTALL,
)
_TOOL_RESULT_RE = re.compile(
    r"<tool_result>\s*<content>(.*?)</content>",
    re.DOTALL,
)
# Claude Code style: function name + JSON args on next line
_FUNC_CALL_RE = re.compile(
    r"\[(?:Tool|Function):\s*(\w+)\]([^\[]*)",
    re.DOTALL,
)


def extract_tool_calls(content: str) -> list[ToolCall]:
    tools: list[ToolCall] = []

    # XML-style tool blocks (Anthropic API format)
    for match in _TOOL_BLOCK_RE.finditer(content):
        name = match.group(1).strip()
        inp = match.group(2).strip()[:200]  # Summarize, don't store full input
        tools.append(ToolCall(tool_name=name, input_summary=inp, output_summary="", success=None))

    # Function-call style markers
    if not tools:
        for match in _FUNC_CALL_RE.finditer(content):
            name = match.group(1).strip()
            args = match.group(2).strip()[:200]
            tools.append(ToolCall(tool_name=name, input_summary=args, output_summary="", success=None))

    return tools
