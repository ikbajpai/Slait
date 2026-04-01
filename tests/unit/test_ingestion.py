"""Unit tests for ingestion module."""

import json
from pathlib import Path

import pytest

from slait.ingestion.formats.json_handler import JsonHandler
from slait.ingestion.formats.markdown_handler import MarkdownHandler
from slait.ingestion.formats.plaintext_handler import PlaintextHandler
from slait.ingestion.ingestor import IngestionError, ingest
from slait.models.transcript import TranscriptFormat


class TestJsonHandler:
    def test_can_handle_json_extension(self, tmp_path):
        path = tmp_path / "test.json"
        content = json.dumps({"messages": []})
        assert JsonHandler().can_handle(path, content)

    def test_can_handle_json_content(self, tmp_path):
        path = tmp_path / "test.txt"
        content = json.dumps([{"role": "user", "content": "hello"}])
        assert JsonHandler().can_handle(path, content)

    def test_cannot_handle_invalid_json(self, tmp_path):
        path = tmp_path / "test.json"
        assert not JsonHandler().can_handle(path, "{not valid json")

    def test_parse_messages_array(self):
        content = json.dumps({"messages": [{"role": "user", "content": "hi"}]})
        result = JsonHandler().parse(content, "test.json")
        assert result.format_detected == TranscriptFormat.json
        assert result.raw_content == content

    def test_parse_plain_array(self):
        content = json.dumps([{"role": "user", "content": "hi"}])
        result = JsonHandler().parse(content, "test.json")
        assert result.format_detected == TranscriptFormat.json


class TestMarkdownHandler:
    def test_can_handle_md_extension(self, tmp_path):
        path = tmp_path / "test.md"
        assert MarkdownHandler().can_handle(path, "## User\nhello")

    def test_can_handle_header_markers(self, tmp_path):
        path = tmp_path / "test.txt"
        content = "## User\nHello\n\n## Assistant\nHi"
        assert MarkdownHandler().can_handle(path, content)

    def test_cannot_handle_plain_text(self, tmp_path):
        path = tmp_path / "test.txt"
        assert not MarkdownHandler().can_handle(path, "just some text here")


class TestPlaintextHandler:
    def test_can_handle_any_non_empty(self, tmp_path):
        path = tmp_path / "test.txt"
        assert PlaintextHandler().can_handle(path, "anything")

    def test_warns_no_speaker_markers(self):
        result = PlaintextHandler().parse("some random text without speakers", "test.txt")
        assert any("speaker" in w.lower() for w in result.validation_warnings)


class TestIngestor:
    def test_raises_on_missing_file(self, tmp_path):
        with pytest.raises(IngestionError, match="not found"):
            ingest(tmp_path / "nonexistent.json")

    def test_raises_on_empty_file(self, tmp_path):
        path = tmp_path / "empty.txt"
        path.write_text("")
        with pytest.raises(IngestionError):
            ingest(path)

    def test_ingests_json_file(self, tmp_path):
        path = tmp_path / "session.json"
        path.write_text(json.dumps({"messages": [
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "hi"},
        ]}))
        result = ingest(path)
        assert result.format_detected == TranscriptFormat.json
        assert result.source_path == str(path)

    def test_ingests_markdown_file(self, tmp_path):
        path = tmp_path / "session.md"
        path.write_text("## User\nhello\n\n## Assistant\nhi")
        result = ingest(path)
        assert result.format_detected == TranscriptFormat.markdown
