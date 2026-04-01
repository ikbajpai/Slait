"""Unit tests for parsing module."""

import json

from slait.models.transcript import Speaker, TranscriptFormat
from slait.parsing.code_extractor import extract_code_blocks
from slait.parsing.error_extractor import extract_errors, extract_file_references
from slait.parsing.parser import parse
from slait.parsing.turn_splitter import split_turns


class TestTurnSplitter:
    def test_splits_json_messages(self):
        content = json.dumps({"messages": [
            {"role": "user", "content": "hello"},
            {"role": "assistant", "content": "hi"},
        ]})
        turns = split_turns(content, TranscriptFormat.json)
        assert len(turns) == 2
        assert turns[0][0] == Speaker.user
        assert turns[1][0] == Speaker.assistant

    def test_splits_markdown_headers(self):
        content = "## User\nhello world\n\n## Assistant\nhi there"
        turns = split_turns(content, TranscriptFormat.markdown)
        assert len(turns) == 2
        assert turns[0][0] == Speaker.user
        assert "hello world" in turns[0][1]

    def test_splits_plaintext_prefixes(self):
        content = "User: what is python?\nAssistant: a programming language"
        turns = split_turns(content, TranscriptFormat.plaintext)
        assert len(turns) == 2

    def test_handles_empty_content(self):
        turns = split_turns("", TranscriptFormat.plaintext)
        assert turns == [] or (len(turns) == 1 and turns[0][1] == "")


class TestCodeExtractor:
    def test_extracts_fenced_code(self):
        content = "Here is the code:\n```python\ndef hello():\n    print('hi')\n```"
        blocks = extract_code_blocks(content)
        assert len(blocks) == 1
        assert blocks[0].language == "python"
        assert "def hello" in blocks[0].content

    def test_handles_no_language_hint(self):
        content = "```\nsome code\n```"
        blocks = extract_code_blocks(content)
        assert len(blocks) == 1
        assert blocks[0].language is None

    def test_ignores_empty_code_blocks(self):
        content = "```python\n```"
        blocks = extract_code_blocks(content)
        assert len(blocks) == 0


class TestErrorExtractor:
    def test_extracts_traceback(self):
        content = "Traceback (most recent call last):\n  File 'foo.py', line 1\nValueError: bad input"
        errors = extract_errors(content)
        assert len(errors) == 1
        assert "Traceback" in errors[0]

    def test_extracts_error_line(self):
        content = "TypeError: unsupported operand type"
        errors = extract_errors(content)
        assert len(errors) >= 1

    def test_extracts_file_references(self):
        content = "See /home/user/project/main.py for the issue"
        refs = extract_file_references(content)
        assert any("main.py" in r for r in refs)


class TestParser:
    def test_parses_simple_json_transcript(self, simple_raw_transcript):
        result = parse(simple_raw_transcript)
        assert result.session_metadata.total_turns == 4
        assert result.session_metadata.user_turns == 2
        assert result.session_metadata.assistant_turns == 2

    def test_extracts_code_blocks(self):
        import json as _json
        from slait.models.transcript import RawTranscript, TranscriptFormat
        content = _json.dumps({"messages": [
            {"role": "user", "content": "show me"},
            {"role": "assistant", "content": "```python\nprint('hi')\n```"},
        ]})
        raw = RawTranscript("test.json", TranscriptFormat.json, content, {}, [])
        result = parse(raw)
        assert result.session_metadata.total_code_blocks == 1

    def test_always_produces_result(self, simple_raw_transcript):
        """Parse should never raise — always produces a result."""
        result = parse(simple_raw_transcript)
        assert result is not None
        assert isinstance(result.turns, list)
