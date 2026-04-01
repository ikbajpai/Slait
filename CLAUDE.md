# CLAUDE.md — SLAIT Project

## Project Name
**SLAIT** — Session Log Analysis & Insight Tool

## What This Project Is
A lightweight application that evaluates engineering workflow quality from AI coding session transcripts. It ingests chat logs between a user and an AI coding assistant, analyzes them across multiple quality dimensions, and produces structured evaluation reports with actionable improvement suggestions.

## Project Status
Architecture and design phase. No implementation code exists yet. All files in this repository are design documents and architectural specifications.

## Key Design Decisions
- **Python 3.11+** as the implementation language (ecosystem strength for NLP/LLM work)
- **Hybrid evaluation**: rule-based heuristics + LLM-as-judge for nuanced assessment
- **Pipeline architecture**: linear staged pipeline with clearly defined stage contracts
- **Plugin-based rubric system**: evaluation criteria are data-driven, not hardcoded
- **CLI-first interface**: no web UI in v1; structured JSON/Markdown output

## Repository Layout
```
src/slait/          — Core application code (all modules)
config/             — YAML configuration and rubric definitions
docs/               — Architecture and design documentation
tests/              — Test structure (mirrors src/)
examples/           — Sample transcripts and expected outputs
```

## Conventions
- All module interfaces are defined in `interfaces.py` files using Python Protocols
- Data flows through the pipeline as typed dataclasses defined in `src/slait/models/`
- Configuration is YAML-based, loaded once at startup, immutable during a run
- Every pipeline stage is stateless: input → output, no side effects
- Evaluation criteria are defined in `config/rubrics/`, not in source code

## Running the Project (future)
```bash
slait evaluate transcript.json                    # Single transcript
slait evaluate transcripts/ --format markdown     # Directory, markdown output
slait evaluate transcript.json --rubric custom    # Custom rubric
```

## Important Notes for Contributors
- This project does NOT execute or lint code found in transcripts. It reasons about code quality from the conversation text only.
- LLM calls are isolated behind an adapter interface — the system must work with any provider.
- All LLM prompts are stored as templates in `config/prompts/`, never hardcoded.
- Scoring is deterministic given the same LLM outputs; randomness is confined to the LLM layer.
