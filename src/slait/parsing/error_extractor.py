"""Extract error messages and stack traces from turn content."""

from __future__ import annotations

import re

_TRACEBACK_RE = re.compile(
    r"(Traceback \(most recent call last\):.*?)(?=\n\n|\Z)",
    re.DOTALL,
)
_ERROR_LINE_RE = re.compile(
    r"^(.*Error|.*Exception|FAIL|FAILED|fatal|error)\s*:.*$",
    re.IGNORECASE | re.MULTILINE,
)
_FILE_PATH_RE = re.compile(
    r"(?:^|[\s(\"'])(/[^\s\"']+|[A-Za-z]:\\[^\s\"']+|\.{0,2}/[^\s\"']+\.[a-zA-Z]{1,6})"
)


def extract_errors(content: str) -> list[str]:
    errors: list[str] = []

    for match in _TRACEBACK_RE.finditer(content):
        errors.append(match.group(0).strip())

    if not errors:
        for match in _ERROR_LINE_RE.finditer(content):
            errors.append(match.group(0).strip())

    return errors


def extract_file_references(content: str) -> list[str]:
    refs: list[str] = []
    seen: set[str] = set()
    for match in _FILE_PATH_RE.finditer(content):
        path = match.group(1).strip()
        if path not in seen and len(path) > 2:
            refs.append(path)
            seen.add(path)
    return refs
