# ARCHITECTURE.md — System Architecture

## 1. System Overview

SLAIT is a **staged pipeline** that transforms raw AI coding session transcripts into structured quality evaluations. The architecture prioritizes simplicity, testability, and extensibility.

```
┌─────────────┐    ┌──────────────┐    ┌─────────────────┐    ┌────────────────┐    ┌────────────────┐
│  Ingestion   │───▶│  Parsing &   │───▶│    Semantic      │───▶│   Evaluation   │───▶│   Reporting    │
│              │    │  Normalizing │    │    Analysis      │    │   Engine       │    │   Engine       │
└─────────────┘    └──────────────┘    └─────────────────┘    └────────────────┘    └────────────────┘
       ▲                                       ▲                      ▲                      │
       │                                       │                      │                      ▼
  ┌─────────┐                           ┌──────────┐          ┌──────────────┐       ┌──────────────┐
  │  Input   │                           │   LLM    │          │   Rubric     │       │   Output     │
  │  Files   │                           │  Adapter │          │   Config     │       │   Files      │
  └─────────┘                           └──────────┘          └──────────────┘       └──────────────┘
```

## 2. Architectural Style

**Pipes and Filters** — each stage:
- Receives a well-typed input
- Produces a well-typed output
- Has no knowledge of other stages' internals
- Can be tested in complete isolation

This was chosen over:
- **Microservices**: overkill for a single-user CLI tool
- **Event-driven**: adds complexity without benefit for a synchronous batch pipeline
- **Monolithic function**: untestable and rigid

## 3. Module Breakdown

### 3.1 Ingestion (`src/slait/ingestion/`)
**Responsibility**: Accept transcripts from various sources and formats, produce a uniform internal representation.

- Reads files from disk (JSON, Markdown, plain text)
- Detects format via heuristics + file extension
- Validates minimum structure (must contain alternating speaker turns)
- Outputs: `RawTranscript` dataclass

**Why it's separate**: Format detection and validation are purely I/O concerns. Decoupling them means adding a new input format (e.g., API endpoint, clipboard) requires zero changes to downstream stages.

### 3.2 Parsing & Normalization (`src/slait/parsing/`)
**Responsibility**: Transform raw transcript into a structured conversation model.

- Splits transcript into turns (user vs. AI)
- Identifies tool usage blocks (code execution, file reads, searches)
- Extracts code blocks, error messages, file references
- Normalizes whitespace, timestamps, metadata
- Outputs: `StructuredTranscript` dataclass (list of `Turn` objects with annotations)

**Why it's separate**: Parsing logic is format-specific and changes frequently. Isolating it prevents churn from rippling into analysis logic.

### 3.3 Semantic Analysis (`src/slait/analysis/`)
**Responsibility**: Extract meaningful signals from the structured transcript using both rules and LLM calls.

Subcomponents:
- **Pattern Detector** (rule-based): identifies structural patterns like "user corrects AI", "AI asks clarifying question", "debugging loop", "solution pivot"
- **LLM Analyzer** (LLM-powered): performs nuanced assessment — reasoning quality, explanation clarity, hallucination likelihood
- **Signal Aggregator**: merges rule-based and LLM-based signals into a unified `AnalysisResult`

**Why hybrid**: Pure rule-based misses nuance. Pure LLM is expensive, slow, and non-deterministic. The hybrid approach uses cheap rules for structural patterns and reserves LLM calls for judgments that genuinely require language understanding.

### 3.4 Evaluation Engine (`src/slait/evaluation/`)
**Responsibility**: Apply the rubric to analysis signals and produce scores.

- Loads rubric definitions from YAML config
- Maps analysis signals to rubric categories
- Computes per-category scores (1–5 scale, weighted)
- Computes overall score (weighted average)
- Generates per-category justifications (text explaining the score)
- Outputs: `EvaluationResult` dataclass

**Why it's separate from analysis**: Analysis extracts *what happened*. Evaluation judges *how good it was*. These are fundamentally different operations — analysis is descriptive, evaluation is normative. Separating them means you can reuse the same analysis with different rubrics.

### 3.5 Reporting Engine (`src/slait/reporting/`)
**Responsibility**: Transform evaluation results into human-readable output.

- Supports multiple output formats: JSON, Markdown, terminal-formatted text
- Generates qualitative summary (narrative paragraph)
- Generates improvement suggestions (actionable, specific)
- Handles single-transcript and batch-comparison modes
- Outputs: formatted string or file

**Why it's separate**: Presentation logic changes for different audiences (developer, manager, CI system). Decoupling it means the same evaluation can be rendered in multiple ways without touching scoring logic.

### 3.6 Configuration Layer (`src/slait/config/`)
**Responsibility**: Load, validate, and provide access to all configuration.

- Loads YAML config files
- Validates against expected schema
- Provides typed access to config values
- Immutable after initialization (no runtime config changes)

### 3.7 LLM Adapter (`src/slait/llm/`)
**Responsibility**: Isolate all LLM provider dependencies behind a stable interface.

- Defines a `LLMClient` protocol: `async def complete(prompt: str, ...) -> str`
- Implements adapters for Anthropic, OpenAI, local models
- Handles retries, rate limiting, cost tracking
- Loads prompt templates from `config/prompts/`

**Why it's isolated**: LLM providers change APIs frequently. Models get deprecated. Costs vary. By isolating the LLM behind a protocol, the rest of the system is immune to provider churn.

### 3.8 CLI Interface (`src/slait/cli/`)
**Responsibility**: Parse user commands and orchestrate the pipeline.

- Uses `click` or `argparse` for argument parsing
- Wires together the pipeline stages
- Handles errors and user-facing messages
- Manages output destination (stdout, file)

## 4. Cross-Cutting Concerns

### Logging
- Structured logging via `structlog`
- Each pipeline stage logs its input/output shapes (not content) for debugging
- LLM calls log prompt length, response length, latency, cost

### Error Handling
- Each stage defines its own exception types
- Pipeline runner catches stage exceptions and produces partial results where possible
- LLM failures degrade gracefully (rule-based fallback scores, flagged as "low confidence")

### Testing Strategy
- **Unit tests**: each stage tested with fixtures, no I/O
- **Integration tests**: full pipeline with recorded LLM responses (no live calls)
- **Golden tests**: known transcripts with expected evaluation outputs

## 5. Key Constraints

1. **No code execution**: SLAIT never runs code found in transcripts. It reasons about code textually.
2. **Stateless pipeline**: no database, no persistent state between runs.
3. **Deterministic given LLM outputs**: if you replay the same LLM responses, you get identical scores.
4. **Single-process**: no async pipeline, no workers. Simplicity over throughput for v1.
