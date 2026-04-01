"""Extract code blocks from turn content."""

from __future__ import annotations

import re

from slait.models.transcript import CodeBlock, CodeContext

_FENCED_RE = re.compile(r"```(\w*)\n(.*?)```", re.DOTALL)
_INDENTED_RE = re.compile(r"(?:^|\n)((?:    .+\n?)+)", re.MULTILINE)

_ERROR_LANGUAGES = {"traceback", "error", "stderr", "shell", "bash", "sh", "console"}


def extract_code_blocks(content: str, is_assistant: bool = True) -> list[CodeBlock]:
    blocks: list[CodeBlock] = []

    for match in _FENCED_RE.finditer(content):
        lang = match.group(1).strip().lower() or None
        code = match.group(2).rstrip()
        if not code:
            continue
        context = _infer_context(lang, code, is_assistant)
        blocks.append(CodeBlock(language=lang, content=code, context=context))

    if not blocks:
        for match in _INDENTED_RE.finditer(content):
            code = match.group(1).rstrip()
            if len(code.strip()) > 20:  # Ignore tiny indented snippets
                blocks.append(CodeBlock(language=None, content=code, context=CodeContext.discussed))

    return blocks


def _infer_context(lang: str | None, code: str, is_assistant: bool) -> CodeContext:
    if lang in _ERROR_LANGUAGES:
        return CodeContext.error_output
    if not is_assistant:
        return CodeContext.discussed
    # Heuristic: if code contains "Error:" or "Traceback" it's error output
    first_line = code.split("\n")[0]
    if "Traceback" in first_line or "Error:" in first_line or "Exception" in first_line:
        return CodeContext.error_output
    return CodeContext.written
