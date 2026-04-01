# SLAIT — Session Log Analysis & Insight Tool

Evaluate the quality of engineering workflows from AI coding session transcripts.

## What It Does

SLAIT takes AI coding session transcripts (chat logs between a developer and an AI assistant), analyzes the engineering workflow quality, and produces structured evaluation reports with actionable improvement suggestions.

## Evaluation Categories

| Category | What It Measures |
|----------|-----------------|
| Problem Understanding | Did the session start with clear comprehension? |
| Decomposition & Planning | Was the problem broken into logical steps? |
| Iteration Quality | Were iterations productive and converging? |
| Debugging Approach | Was debugging systematic? |
| Code Correctness Reasoning | Was the code reasoning sound? |
| Communication Clarity | Was communication effective? |
| Tool Usage | Were tools used appropriately? |
| Factual Reliability | Were claims accurate and hallucinations avoided? |

Each category is scored 1–5 with evidence and justification.

## Usage

```bash
# Evaluate a single transcript
slait evaluate session.json

# Evaluate with a specific rubric
slait evaluate session.json --rubric debugging_session

# Output as JSON
slait evaluate session.json --format json --output results.json

# Rule-based only (no LLM API calls)
slait evaluate session.json --no-llm

# Validate a transcript format
slait validate session.json
```

## Output

- Overall score (1.0–5.0) with confidence level
- Per-category breakdown with evidence
- Qualitative summary
- Top 3 strengths
- Up to 5 actionable improvement suggestions

## Supported Input Formats

- JSON (Claude/ChatGPT export format, generic)
- Markdown (speaker-header format)
- Plain text (speaker-prefix format)

## Configuration

- Default config: `config/default.yaml`
- Evaluation rubrics: `config/rubrics/`
- LLM prompt templates: `config/prompts/`

## Architecture

See `docs/ARCHITECTURE.md` for system design. See `docs/` for complete documentation:

- [Architecture](docs/ARCHITECTURE.md)
- [Evaluation Criteria](docs/EVALUATION_CRITERIA.md)
- [Data Flow](docs/DATA_FLOW.md)
- [Design Decisions](docs/DESIGN_DECISIONS.md)
- [Design Principles](docs/DESIGN_PRINCIPLES.md)
- [Folder Structure](docs/FOLDER_STRUCTURE.md)
- [File Documentation](docs/FILE_DOCUMENTATION.md)
- [Module Interfaces](docs/MODULE_INTERFACES.md)
- [Extensibility](docs/EXTENSIBILITY.md)

## Requirements

- Python 3.11+
- LLM API key (Anthropic or OpenAI) — optional, system works rule-based-only without it
