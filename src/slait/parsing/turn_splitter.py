"""Split raw transcript content into (speaker, content) pairs."""

from __future__ import annotations

import json
import re

from slait.models.transcript import Speaker, TranscriptFormat

_USER_LABELS = {"user", "human"}
_ASSISTANT_LABELS = {"assistant", "ai", "claude", "chatgpt", "model"}

_HEADER_RE = re.compile(
    r"^#{1,3}\s*(user|human|assistant|ai|claude|chatgpt|model)\s*$",
    re.IGNORECASE | re.MULTILINE,
)
_BOLD_RE = re.compile(
    r"^\*\*(user|human|assistant|ai|claude|chatgpt|model)\*\*\s*:?\s*",
    re.IGNORECASE | re.MULTILINE,
)
_PREFIX_RE = re.compile(
    r"^(user|human|assistant|ai|claude|chatgpt|model)\s*:\s*",
    re.IGNORECASE | re.MULTILINE,
)


def _label_to_speaker(label: str) -> Speaker:
    l = label.lower()
    if l in _USER_LABELS:
        return Speaker.user
    if l in _ASSISTANT_LABELS:
        return Speaker.assistant
    return Speaker.assistant  # default unknown to assistant


def split_turns(
    raw_content: str,
    fmt: TranscriptFormat,
) -> list[tuple[Speaker, str]]:
    """Split raw content into (speaker, content) pairs."""
    if fmt == TranscriptFormat.json:
        return _split_json(raw_content)
    if fmt == TranscriptFormat.markdown:
        return _split_markdown(raw_content)
    return _split_plaintext(raw_content)


def _split_json(content: str) -> list[tuple[Speaker, str]]:
    data = json.loads(content)
    messages: list[dict] = []

    if isinstance(data, list):
        messages = data
    elif isinstance(data, dict):
        messages = (
            data.get("messages")
            or data.get("conversation")
            or data.get("turns")
            or []
        )

    results: list[tuple[Speaker, str]] = []
    for msg in messages:
        if not isinstance(msg, dict):
            continue
        role = msg.get("role", msg.get("speaker", ""))
        text = msg.get("content", msg.get("text", msg.get("message", "")))
        if isinstance(text, list):
            # Claude API multi-content format
            parts = [
                block.get("text", "") if isinstance(block, dict) else str(block)
                for block in text
            ]
            text = "\n".join(p for p in parts if p)
        if role and text:
            results.append((_label_to_speaker(str(role)), str(text).strip()))

    return results


def _split_markdown(content: str) -> list[tuple[Speaker, str]]:
    # Try header-style first
    if _HEADER_RE.search(content):
        return _split_by_regex(_HEADER_RE, content)
    # Try bold markers
    if _BOLD_RE.search(content):
        return _split_by_regex(_BOLD_RE, content)
    # Fall back to prefix style
    return _split_plaintext(content)


def _split_plaintext(content: str) -> list[tuple[Speaker, str]]:
    if _PREFIX_RE.search(content):
        return _split_by_regex(_PREFIX_RE, content)
    # Last resort: treat entire content as single assistant turn
    return [(Speaker.assistant, content.strip())]


def _split_by_regex(pattern: re.Pattern, content: str) -> list[tuple[Speaker, str]]:
    matches = list(pattern.finditer(content))
    if not matches:
        return []

    results: list[tuple[Speaker, str]] = []
    for i, match in enumerate(matches):
        label = match.group(1)
        speaker = _label_to_speaker(label)
        start = match.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(content)
        text = content[start:end].strip()
        if text:
            results.append((speaker, text))

    return results
