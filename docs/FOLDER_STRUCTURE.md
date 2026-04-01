# FOLDER_STRUCTURE.md — Complete Repository Layout

## Directory Tree

```
slait/
├── CLAUDE.md                           # Project context for AI assistants
├── README.md                           # User-facing project documentation
├── pyproject.toml                      # Project metadata, dependencies, build config
├── .gitignore
│
├── config/
│   ├── default.yaml                    # Default application configuration
│   ├── rubrics/
│   │   ├── default.yaml                # Default evaluation rubric
│   │   ├── debugging_session.yaml      # Rubric tuned for debugging-heavy sessions
│   │   └── mentoring_session.yaml      # Rubric tuned for teaching/mentoring sessions
│   └── prompts/
│       ├── analysis_base.j2            # Base prompt template for semantic analysis
│       ├── category_problem_understanding.j2
│       ├── category_decomposition.j2
│       ├── category_iteration.j2
│       ├── category_debugging.j2
│       ├── category_correctness.j2
│       ├── category_communication.j2
│       ├── category_tool_usage.j2
│       ├── category_hallucination.j2
│       └── summary_generation.j2       # Prompt for generating qualitative summary
│
├── src/
│   └── slait/
│       ├── __init__.py
│       ├── __main__.py                 # Entry point: `python -m slait`
│       ├── models/
│       │   ├── __init__.py
│       │   ├── transcript.py           # RawTranscript, StructuredTranscript, Turn, etc.
│       │   ├── analysis.py             # AnalysisResult, Pattern, Signal, LLMAssessment
│       │   └── evaluation.py           # EvaluationResult, CategoryScore
│       │
│       ├── config/
│       │   ├── __init__.py
│       │   ├── loader.py               # YAML config loading and validation
│       │   └── schema.py               # Config schema definitions (dataclasses)
│       │
│       ├── ingestion/
│       │   ├── __init__.py
│       │   ├── interfaces.py           # FormatHandler protocol
│       │   ├── ingestor.py             # Main ingestion orchestrator
│       │   └── formats/
│       │       ├── __init__.py
│       │       ├── json_handler.py     # JSON transcript format
│       │       ├── markdown_handler.py # Markdown transcript format
│       │       └── plaintext_handler.py# Plain text transcript format
│       │
│       ├── parsing/
│       │   ├── __init__.py
│       │   ├── parser.py              # Main parsing orchestrator
│       │   ├── turn_splitter.py       # Split content into turns
│       │   ├── code_extractor.py      # Extract code blocks
│       │   ├── tool_extractor.py      # Extract tool call blocks
│       │   └── error_extractor.py     # Extract error messages
│       │
│       ├── analysis/
│       │   ├── __init__.py
│       │   ├── interfaces.py          # PatternDetector, Analyzer protocols
│       │   ├── analyzer.py            # Main analysis orchestrator
│       │   ├── signal_aggregator.py   # Merge rule + LLM signals
│       │   ├── patterns/
│       │   │   ├── __init__.py
│       │   │   ├── clarification.py   # Detect clarification patterns
│       │   │   ├── planning.py        # Detect planning patterns
│       │   │   ├── debugging.py       # Detect debugging loops
│       │   │   ├── correction.py      # Detect user corrections
│       │   │   ├── tool_usage.py      # Detect tool usage patterns
│       │   │   └── repetition.py      # Detect repeated errors
│       │   └── llm_analysis/
│       │       ├── __init__.py
│       │       ├── category_analyzer.py   # Per-category LLM evaluation
│       │       └── prompt_builder.py      # Build prompts from templates
│       │
│       ├── evaluation/
│       │   ├── __init__.py
│       │   ├── interfaces.py          # Scorer protocol
│       │   ├── evaluator.py           # Main evaluation orchestrator
│       │   ├── rubric_loader.py       # Load and validate rubric YAML
│       │   ├── scorer.py              # Score computation logic
│       │   └── justification.py       # Generate score justifications
│       │
│       ├── reporting/
│       │   ├── __init__.py
│       │   ├── interfaces.py          # ReportFormatter protocol
│       │   ├── reporter.py            # Main reporting orchestrator
│       │   ├── suggestion_generator.py # Generate improvement suggestions
│       │   └── formatters/
│       │       ├── __init__.py
│       │       ├── json_formatter.py  # JSON output
│       │       ├── markdown_formatter.py  # Markdown output
│       │       └── terminal_formatter.py  # Terminal-formatted output (with colors)
│       │
│       ├── llm/
│       │   ├── __init__.py
│       │   ├── interfaces.py          # LLMClient protocol
│       │   ├── client.py             # LLM client factory and orchestration
│       │   ├── retry.py              # Retry and rate limiting logic
│       │   └── adapters/
│       │       ├── __init__.py
│       │       ├── anthropic.py       # Anthropic Claude adapter
│       │       ├── openai.py          # OpenAI adapter
│       │       └── mock.py            # Mock adapter for testing
│       │
│       ├── cli/
│       │   ├── __init__.py
│       │   ├── main.py               # Click app definition, command groups
│       │   └── commands/
│       │       ├── __init__.py
│       │       ├── evaluate.py        # `slait evaluate` command
│       │       └── validate.py        # `slait validate` command (check transcript format)
│       │
│       └── pipeline/
│           ├── __init__.py
│           └── runner.py              # Wires stages together, runs the pipeline
│
├── tests/
│   ├── __init__.py
│   ├── conftest.py                    # Shared fixtures
│   ├── fixtures/
│   │   ├── transcripts/               # Sample transcripts for testing
│   │   │   ├── simple_bugfix.json
│   │   │   ├── complex_feature.json
│   │   │   ├── poor_debugging.md
│   │   │   └── excellent_session.json
│   │   ├── expected_outputs/          # Golden test expected results
│   │   │   ├── simple_bugfix_eval.json
│   │   │   └── poor_debugging_eval.json
│   │   └── llm_responses/            # Recorded LLM responses for replay
│   │       └── simple_bugfix_responses.json
│   ├── unit/
│   │   ├── test_ingestion.py
│   │   ├── test_parsing.py
│   │   ├── test_analysis_patterns.py
│   │   ├── test_evaluation.py
│   │   ├── test_reporting.py
│   │   └── test_config.py
│   ├── integration/
│   │   ├── test_pipeline.py           # Full pipeline with mocked LLM
│   │   └── test_rubric_loading.py
│   └── golden/
│       └── test_golden.py             # Golden tests (known input → known output)
│
└── examples/
    ├── sample_transcript.json         # Example input for documentation
    ├── sample_output.md               # Example output for documentation
    └── custom_rubric.yaml             # Example custom rubric
```

---

## Folder-by-Folder Explanation

### `config/`
**Purpose**: All configuration that controls system behavior without code changes.

**Why it exists**: Separating config from code means rubrics, prompts, and settings can be iterated independently. A product manager can adjust category weights; a prompt engineer can refine LLM prompts — neither needs to touch Python.

**Interactions**: Loaded by `src/slait/config/loader.py` at startup. Referenced by evaluation engine (rubrics) and analysis layer (prompts).

#### `config/rubrics/`
Each YAML file defines a complete evaluation rubric: categories, weights, signal definitions, and scoring guidance. The system loads one rubric per run (default or user-specified).

#### `config/prompts/`
Jinja2 templates for every LLM call. Each category has its own prompt template. Templates receive transcript excerpts and rubric context as variables. This separation allows prompt iteration without code deploys.

---

### `src/slait/models/`
**Purpose**: All data structures that flow between pipeline stages.

**Why it exists**: A single source of truth for data shapes. Every stage imports from here, ensuring type consistency across the pipeline. No stage defines its own ad-hoc data structures.

**Interactions**: Imported by every pipeline stage. Never imports from any other `src/slait/` module (it's a leaf dependency).

---

### `src/slait/ingestion/`
**Purpose**: Accept files from disk, detect format, validate, produce `RawTranscript`.

**Why it exists**: Input handling is messy — format detection, encoding issues, validation edge cases. Isolating this keeps the mess contained and the rest of the pipeline clean.

**Interactions**: Called by `pipeline/runner.py`. Outputs `RawTranscript` consumed by `parsing/`. Uses `config/` for format-specific settings.

#### `src/slait/ingestion/formats/`
One handler per input format. Each implements `FormatHandler` protocol. Adding a new format means adding one file here and registering it — zero changes elsewhere.

---

### `src/slait/parsing/`
**Purpose**: Transform `RawTranscript` into `StructuredTranscript` — split turns, extract code blocks, tool calls, errors.

**Why it exists**: Parsing is format-specific, fiddly, and changes frequently as new transcript formats emerge. Isolating it prevents parsing churn from affecting analysis logic.

**Interactions**: Called by `pipeline/runner.py`. Receives `RawTranscript` from ingestion. Outputs `StructuredTranscript` consumed by analysis.

---

### `src/slait/analysis/`
**Purpose**: Extract signals from the structured transcript — both rule-based patterns and LLM-powered assessments.

**Why it exists**: This is the "intelligence" layer. It's the most complex module and the most likely to grow. Isolating it (and further splitting into `patterns/` and `llm_analysis/`) keeps each detection strategy independently testable.

**Interactions**: Called by `pipeline/runner.py`. Receives `StructuredTranscript`. Outputs `AnalysisResult`. Uses `llm/` for LLM calls. Uses `config/` for prompt templates.

#### `src/slait/analysis/patterns/`
One file per structural pattern type. Each implements `PatternDetector` protocol. Purely rule-based — no LLM calls, no I/O, fully deterministic. These are the cheapest and most reliable signals.

#### `src/slait/analysis/llm_analysis/`
LLM-powered analysis. Constructs prompts from templates, sends to LLM, parses structured responses. Handles failures gracefully (returns empty assessments, not exceptions).

---

### `src/slait/evaluation/`
**Purpose**: Apply rubric to analysis signals and produce scores.

**Why it exists**: Scoring logic is distinct from signal detection. The same signals might produce different scores under different rubrics. This separation enables rubric-swapping without touching analysis code.

**Interactions**: Called by `pipeline/runner.py`. Receives `AnalysisResult` + rubric config. Outputs `EvaluationResult`. Uses `config/` for rubric definitions.

---

### `src/slait/reporting/`
**Purpose**: Transform `EvaluationResult` into human-readable output.

**Why it exists**: Presentation varies by audience and context. Terminal output needs colors; CI needs JSON; humans want Markdown. Isolating reporting means adding a format is one file.

**Interactions**: Called by `pipeline/runner.py`. Receives `EvaluationResult` + `StructuredTranscript` (for context). Outputs formatted string.

#### `src/slait/reporting/formatters/`
One formatter per output format. Each implements `ReportFormatter` protocol.

---

### `src/slait/llm/`
**Purpose**: Abstract all LLM provider dependencies behind a stable interface.

**Why it exists**: LLM APIs are the most volatile dependency in this system. Models get deprecated, APIs change, new providers emerge. This layer absorbs all that volatility.

**Interactions**: Called by `analysis/llm_analysis/`. Never called directly by other modules. Uses `config/` for API keys and provider settings.

#### `src/slait/llm/adapters/`
One adapter per LLM provider. Each implements `LLMClient` protocol. The `mock.py` adapter is critical for testing — it replays recorded responses deterministically.

---

### `src/slait/cli/`
**Purpose**: User-facing command-line interface.

**Why it exists**: Separates user interaction concerns (argument parsing, help text, error display) from business logic. The pipeline doesn't know it's being run from a CLI.

**Interactions**: Entry point. Calls `config/loader.py` to load config, then `pipeline/runner.py` to execute. Handles output display.

---

### `src/slait/pipeline/`
**Purpose**: Wire pipeline stages together and execute them in sequence.

**Why it exists**: The "glue" layer. Individual stages don't know about each other. The runner knows the order and passes outputs to inputs. This is the only place that imports from multiple stage modules.

**Interactions**: Called by `cli/`. Imports from all stage modules. Orchestrates the full flow.

---

### `tests/`
**Purpose**: All test code, organized to mirror the source structure.

#### `tests/fixtures/`
Sample data for tests. Transcripts of varying quality, expected evaluation outputs, and recorded LLM responses for deterministic replay.

#### `tests/unit/`
One test file per source module. Each test is isolated — no I/O, no LLM calls, no cross-module dependencies.

#### `tests/integration/`
Tests that exercise multiple stages together. Use mock LLM adapter for determinism.

#### `tests/golden/`
Known-good input/output pairs. If the output changes, the test fails. These catch unintended behavior changes during refactoring.

---

### `examples/`
**Purpose**: Sample files for documentation and onboarding.

Shows users what a transcript looks like, what the output looks like, and how to write a custom rubric. Not used by the application itself.
