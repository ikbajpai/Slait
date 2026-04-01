# FILE_DOCUMENTATION.md — Detailed File-Level Documentation

This document provides internal documentation for every file in the project. For each file: its purpose, responsibilities, inputs/outputs, dependencies, callers, and an example data flow.

---

## Root Files

### `pyproject.toml`
**Purpose**: Project metadata, dependency declarations, build configuration, and tool settings (pytest, ruff, mypy).
**Responsibilities**: Define installable package, pin dependencies, configure development tools.
**Dependencies**: None (consumed by pip/poetry/hatch).
**Called by**: Package managers, CI pipeline.

### `CLAUDE.md`
**Purpose**: Project context for AI coding assistants working in this repo.
**Responsibilities**: Provide conventions, layout overview, and key design decisions in a format optimized for LLM context.

### `README.md`
**Purpose**: User-facing documentation — installation, usage, examples.

---

## Config Files

### `config/default.yaml`
**Purpose**: Default application settings.
**Responsibilities**: Define LLM provider, model name, API timeout, output format, log level, rubric path.
**Loaded by**: `src/slait/config/loader.py`
**Example content**:
```yaml
llm:
  provider: anthropic
  model: claude-sonnet-4-6
  temperature: 0
  max_tokens: 4096
  timeout_seconds: 30
output:
  format: markdown
  include_evidence: true
rubric: default
log_level: info
```

### `config/rubrics/default.yaml`
**Purpose**: The default evaluation rubric — defines all scoring categories, their weights, and signal definitions.
**Loaded by**: `src/slait/evaluation/rubric_loader.py`
**Example content**:
```yaml
name: Default Engineering Workflow Rubric
version: "1.0"
categories:
  - name: problem_understanding
    display_name: Problem Understanding
    weight: 0.15
    description: "Did the session begin with clear problem comprehension?"
    positive_signals:
      - "Clarifying questions asked before implementation"
      - "Problem restated to confirm understanding"
    negative_signals:
      - "Immediate implementation without understanding"
      - "Misinterpretation requiring user correction"
    evaluation_method: hybrid  # rule_based | llm_based | hybrid
  # ... (7 more categories)
```

### `config/prompts/category_*.j2`
**Purpose**: Jinja2 prompt templates for LLM-based category evaluation.
**Responsibilities**: Define the exact prompt sent to the LLM for each evaluation category.
**Variables received**: `transcript_excerpt`, `category_definition`, `calibration_examples`, `rubric_context`
**Called by**: `src/slait/analysis/llm_analysis/prompt_builder.py`
**Example** (`category_problem_understanding.j2`):
```
You are evaluating an AI coding session transcript for {{ category.display_name }}.

## Category Definition
{{ category.description }}

## Scoring Scale
1 = Poor: {{ category.scale_descriptions[1] }}
3 = Adequate: {{ category.scale_descriptions[3] }}
5 = Excellent: {{ category.scale_descriptions[5] }}

## Transcript Excerpt (first {{ excerpt_turns }} turns)
{{ transcript_excerpt }}

## Your Task
Evaluate this transcript for {{ category.display_name }}. Respond with JSON:
{
  "score": <1-5>,
  "reasoning": "<your reasoning>",
  "evidence": ["<quote or turn reference>", ...],
  "confidence": <0.0-1.0>
}
```

---

## Source: Models (`src/slait/models/`)

### `models/transcript.py`
**Purpose**: Data structures for transcript representation at all stages of processing.
**Responsibilities**: Define `RawTranscript`, `StructuredTranscript`, `Turn`, `ToolCall`, `CodeBlock`, `SessionMetadata`.
**Inputs**: N/A (definitions only).
**Outputs**: N/A (definitions only).
**Dependencies**: Python `dataclasses`, `enum`, `datetime`.
**Called by**: Every pipeline stage.
**Data flow**: These classes are instantiated by ingestion/parsing, passed through analysis/evaluation, and read by reporting.

### `models/analysis.py`
**Purpose**: Data structures for analysis outputs.
**Responsibilities**: Define `AnalysisResult`, `Pattern`, `Signal`, `LLMAssessment`.
**Dependencies**: `dataclasses`, `enum`.
**Called by**: Analysis stage (writes), evaluation stage (reads).

### `models/evaluation.py`
**Purpose**: Data structures for evaluation outputs.
**Responsibilities**: Define `EvaluationResult`, `CategoryScore`.
**Dependencies**: `dataclasses`.
**Called by**: Evaluation stage (writes), reporting stage (reads).

---

## Source: Config (`src/slait/config/`)

### `config/loader.py`
**Purpose**: Load YAML configuration files, validate them, and return typed config objects.
**Responsibilities**:
- Read YAML from disk
- Merge default config with user overrides
- Validate required fields exist
- Return immutable config dataclass
**Inputs**: File path to YAML config (or defaults to `config/default.yaml`).
**Outputs**: `AppConfig` dataclass.
**Dependencies**: `pyyaml`, `config/schema.py`.
**Called by**: `cli/main.py` at startup.
**Data flow**: CLI calls `load_config(path)` → reads YAML → validates → returns `AppConfig` → passed to pipeline runner.

### `config/schema.py`
**Purpose**: Define the expected shape of all config files as Python dataclasses.
**Responsibilities**: `AppConfig`, `LLMConfig`, `OutputConfig`, `RubricConfig` dataclass definitions.
**Dependencies**: `dataclasses`.
**Called by**: `config/loader.py`.

---

## Source: Ingestion (`src/slait/ingestion/`)

### `ingestion/interfaces.py`
**Purpose**: Define the `FormatHandler` protocol.
**Responsibilities**: Single protocol class with `can_handle()` and `parse()` methods.
**Dependencies**: `typing.Protocol`, `models/transcript.py`.
**Called by**: Format handler implementations, `ingestion/ingestor.py`.

### `ingestion/ingestor.py`
**Purpose**: Orchestrate format detection and transcript loading.
**Responsibilities**:
- Accept a file path
- Try each registered `FormatHandler` until one claims the file
- Invoke the handler to produce `RawTranscript`
- Validate minimum requirements (non-empty, has turns)
- Return `RawTranscript` or raise `IngestionError`
**Inputs**: `Path` to transcript file.
**Outputs**: `RawTranscript`.
**Dependencies**: `ingestion/interfaces.py`, all `formats/*_handler.py`.
**Called by**: `pipeline/runner.py`.
**Data flow**: `runner.py` calls `ingest(path)` → tries handlers → returns `RawTranscript`.

### `ingestion/formats/json_handler.py`
**Purpose**: Parse JSON-formatted transcripts.
**Responsibilities**:
- Detect JSON format (file extension + valid JSON parse)
- Extract turns from JSON array or object structure
- Handle common JSON transcript schemas (Claude export, ChatGPT export, generic)
- Populate `RawTranscript` metadata from JSON fields
**Inputs**: File content as string.
**Outputs**: `RawTranscript`.
**Dependencies**: `json`, `models/transcript.py`.
**Called by**: `ingestion/ingestor.py` via `FormatHandler` protocol.

### `ingestion/formats/markdown_handler.py`
**Purpose**: Parse Markdown-formatted transcripts (common in blog posts, documentation).
**Responsibilities**:
- Detect Markdown format (headers, speaker markers like `## User:`, `**Assistant:**`)
- Split on speaker markers
- Preserve code blocks and formatting within turns
**Inputs/Outputs**: Same pattern as `json_handler.py`.

### `ingestion/formats/plaintext_handler.py`
**Purpose**: Parse plain text transcripts with minimal formatting.
**Responsibilities**:
- Detect plain text (fallback handler — lowest priority)
- Split on common speaker markers ("User:", "Human:", "Assistant:", "AI:")
- Best-effort extraction — least reliable handler
**Inputs/Outputs**: Same pattern as `json_handler.py`.

---

## Source: Parsing (`src/slait/parsing/`)

### `parsing/parser.py`
**Purpose**: Orchestrate the transformation of `RawTranscript` into `StructuredTranscript`.
**Responsibilities**:
- Split raw content into turns
- Run extractors (code, tools, errors) on each turn
- Build `Turn` objects with all annotations
- Compute `SessionMetadata`
**Inputs**: `RawTranscript`.
**Outputs**: `StructuredTranscript`.
**Dependencies**: `turn_splitter.py`, `code_extractor.py`, `tool_extractor.py`, `error_extractor.py`.
**Called by**: `pipeline/runner.py`.

### `parsing/turn_splitter.py`
**Purpose**: Split transcript content into individual turns with speaker attribution.
**Responsibilities**:
- Identify turn boundaries (speaker changes)
- Attribute each turn to user or assistant
- Handle edge cases (multi-paragraph turns, nested quotes)
**Inputs**: Raw text content + format hints.
**Outputs**: List of `(speaker, content)` tuples.
**Called by**: `parsing/parser.py`.

### `parsing/code_extractor.py`
**Purpose**: Extract code blocks from turn content.
**Responsibilities**:
- Find fenced code blocks (``` markers)
- Detect language hints (```python, ```js)
- Classify context: written (new code), discussed (referenced code), error output, example
**Inputs**: Turn content string.
**Outputs**: List of `CodeBlock`.
**Called by**: `parsing/parser.py`.

### `parsing/tool_extractor.py`
**Purpose**: Extract tool call representations from turn content.
**Responsibilities**:
- Detect tool call markers (varies by transcript format)
- Extract tool name, inputs, outputs
- Determine success/failure status
**Inputs**: Turn content string.
**Outputs**: List of `ToolCall`.
**Called by**: `parsing/parser.py`.

### `parsing/error_extractor.py`
**Purpose**: Extract error messages and stack traces from turn content.
**Responsibilities**:
- Detect error patterns (Traceback, Error:, Exception, FAIL)
- Extract full stack traces
- Normalize error formats
**Inputs**: Turn content string.
**Outputs**: List of error strings.
**Called by**: `parsing/parser.py`.

---

## Source: Analysis (`src/slait/analysis/`)

### `analysis/interfaces.py`
**Purpose**: Define `PatternDetector` and `Analyzer` protocols.
**Responsibilities**: Protocol definitions for pluggable analysis components.
**Called by**: Pattern implementations, `analysis/analyzer.py`.

### `analysis/analyzer.py`
**Purpose**: Orchestrate all analysis — run pattern detectors, run LLM analysis, aggregate results.
**Responsibilities**:
- Run all registered `PatternDetector` instances
- Run LLM category analysis (if LLM is available)
- Merge results via `signal_aggregator.py`
- Return complete `AnalysisResult`
**Inputs**: `StructuredTranscript`, `AppConfig`.
**Outputs**: `AnalysisResult`.
**Dependencies**: All `patterns/*.py`, `llm_analysis/`, `signal_aggregator.py`, `llm/`.
**Called by**: `pipeline/runner.py`.

### `analysis/signal_aggregator.py`
**Purpose**: Merge rule-based patterns and LLM assessments into unified per-category signal lists.
**Responsibilities**:
- Map patterns to evaluation categories
- Convert LLM assessments to signals
- Tag each signal with source (rule vs. LLM) and polarity (positive vs. negative)
**Inputs**: List of `Pattern`, list of `LLMAssessment`, rubric category definitions.
**Outputs**: `dict[str, list[Signal]]` (category name → signals).
**Called by**: `analysis/analyzer.py`.

### `analysis/patterns/clarification.py`
**Purpose**: Detect whether the session began with clarifying questions.
**Responsibilities**:
- Scan early turns for question patterns
- Check if user's request was restated
- Check for scope/constraint identification
**Inputs**: `StructuredTranscript`.
**Outputs**: List of `Pattern` (type: `clarification_asked` or `no_clarification`).
**Called by**: `analysis/analyzer.py`.

### `analysis/patterns/planning.py`
**Purpose**: Detect whether a plan was formulated before/during implementation.
**Responsibilities**:
- Look for numbered lists, step-by-step language
- Detect plan-then-execute vs. ad-hoc patterns
**Inputs**: `StructuredTranscript`.
**Outputs**: List of `Pattern`.

### `analysis/patterns/debugging.py`
**Purpose**: Detect debugging loops and their quality.
**Responsibilities**:
- Identify error → response → result cycles
- Measure cycle count and convergence
- Detect when the same error repeats without approach change
**Inputs**: `StructuredTranscript`.
**Outputs**: List of `Pattern`.

### `analysis/patterns/correction.py`
**Purpose**: Detect when the user corrects the AI.
**Responsibilities**:
- Identify correction language ("no", "that's wrong", "not what I meant")
- Track correction frequency
- Note whether corrections were addressed
**Inputs**: `StructuredTranscript`.
**Outputs**: List of `Pattern`.

### `analysis/patterns/tool_usage.py`
**Purpose**: Analyze tool call patterns for efficiency and appropriateness.
**Responsibilities**:
- Count tool calls per type
- Detect redundant calls (same tool, same input)
- Detect available-but-unused tools
**Inputs**: `StructuredTranscript`.
**Outputs**: List of `Pattern`.

### `analysis/patterns/repetition.py`
**Purpose**: Detect repeated errors or unproductive cycles.
**Responsibilities**:
- Compare error messages across turns (exact and fuzzy match)
- Flag repeated identical errors
- Measure cycle length between repetitions
**Inputs**: `StructuredTranscript`.
**Outputs**: List of `Pattern`.

### `analysis/llm_analysis/category_analyzer.py`
**Purpose**: Run LLM-based evaluation for each rubric category.
**Responsibilities**:
- For each category: build prompt, call LLM, parse response
- Handle LLM failures gracefully (return empty assessment)
- Validate LLM output structure and score bounds
**Inputs**: `StructuredTranscript`, rubric category definitions, `LLMClient`.
**Outputs**: List of `LLMAssessment`.
**Dependencies**: `llm_analysis/prompt_builder.py`, `llm/client.py`.
**Called by**: `analysis/analyzer.py`.

### `analysis/llm_analysis/prompt_builder.py`
**Purpose**: Construct prompts from Jinja2 templates and transcript data.
**Responsibilities**:
- Load appropriate template for category
- Select relevant transcript excerpt (not full transcript — token efficiency)
- Inject rubric context and calibration examples
- Render final prompt string
**Inputs**: Category name, `StructuredTranscript`, rubric definition.
**Outputs**: Prompt string.
**Dependencies**: `jinja2`, config/prompts templates.
**Called by**: `analysis/llm_analysis/category_analyzer.py`.

---

## Source: Evaluation (`src/slait/evaluation/`)

### `evaluation/interfaces.py`
**Purpose**: Define `Scorer` protocol.
**Called by**: `evaluation/scorer.py`, `evaluation/evaluator.py`.

### `evaluation/evaluator.py`
**Purpose**: Orchestrate the evaluation process.
**Responsibilities**:
- Load rubric via `rubric_loader.py`
- For each category: invoke `scorer.py` with relevant signals
- Compute overall score
- Determine confidence level
- Generate justifications
**Inputs**: `AnalysisResult`, `AppConfig`.
**Outputs**: `EvaluationResult`.
**Dependencies**: `rubric_loader.py`, `scorer.py`, `justification.py`.
**Called by**: `pipeline/runner.py`.

### `evaluation/rubric_loader.py`
**Purpose**: Load and validate rubric YAML files.
**Responsibilities**:
- Read rubric YAML
- Validate required fields (name, categories, weights)
- Verify weights sum to ~1.0
- Return typed rubric definition
**Inputs**: Rubric name or path.
**Outputs**: Typed rubric dataclass.
**Dependencies**: `pyyaml`, `config/schema.py`.
**Called by**: `evaluation/evaluator.py`.

### `evaluation/scorer.py`
**Purpose**: Compute a score for a single category from its signals.
**Responsibilities**:
- If LLM and rules agree: use LLM score
- If they disagree: weighted blend + warning
- If rules only: heuristic scoring from signal counts
- Clamp to [1, 5], flag out-of-bounds
**Inputs**: List of `Signal` for one category, rubric category definition.
**Outputs**: `CategoryScore`.
**Called by**: `evaluation/evaluator.py`.

### `evaluation/justification.py`
**Purpose**: Generate human-readable justification text for each category score.
**Responsibilities**:
- Summarize positive and negative evidence
- Explain how the score was derived
- Keep justifications concise (2–4 sentences)
**Inputs**: `CategoryScore`, signals.
**Outputs**: Justification string (added to `CategoryScore.justification`).
**Called by**: `evaluation/evaluator.py`.

---

## Source: Reporting (`src/slait/reporting/`)

### `reporting/reporter.py`
**Purpose**: Orchestrate report generation.
**Responsibilities**:
- Select formatter based on config
- Generate improvement suggestions
- Invoke formatter
- Handle output destination (stdout vs. file)
**Inputs**: `EvaluationResult`, `StructuredTranscript`, `AppConfig`.
**Outputs**: Formatted report string.
**Dependencies**: `suggestion_generator.py`, `formatters/*.py`.
**Called by**: `pipeline/runner.py`.

### `reporting/suggestion_generator.py`
**Purpose**: Generate actionable improvement suggestions from evaluation results.
**Responsibilities**:
- Identify lowest-scored categories
- Map common issues to specific, actionable advice
- Prioritize suggestions (max 5)
- Ensure suggestions are specific, not generic ("When debugging, read the error message before changing code" not "Debug better")
**Inputs**: `EvaluationResult`.
**Outputs**: List of suggestion strings.
**Called by**: `reporting/reporter.py`.

### `reporting/formatters/json_formatter.py`
**Purpose**: Output evaluation as structured JSON.
**Responsibilities**: Serialize `EvaluationResult` to JSON with all fields.
**Inputs**: `EvaluationResult`, `StructuredTranscript`.
**Outputs**: JSON string.
**Called by**: `reporting/reporter.py`.

### `reporting/formatters/markdown_formatter.py`
**Purpose**: Output evaluation as a readable Markdown document.
**Responsibilities**:
- Render header with session metadata
- Render overall score with label
- Render category table
- Render detailed per-category analysis
- Render strengths and suggestions sections
**Inputs**: `EvaluationResult`, `StructuredTranscript`.
**Outputs**: Markdown string.

### `reporting/formatters/terminal_formatter.py`
**Purpose**: Output evaluation with terminal formatting (colors, alignment).
**Responsibilities**: Same content as Markdown but with ANSI color codes, box-drawing characters, and terminal-width-aware formatting.
**Inputs**: `EvaluationResult`, `StructuredTranscript`.
**Outputs**: Terminal-formatted string.

---

## Source: LLM (`src/slait/llm/`)

### `llm/interfaces.py`
**Purpose**: Define the `LLMClient` protocol and `LLMResponse` dataclass.
**Responsibilities**: Single protocol: `complete(prompt, temperature, max_tokens) -> LLMResponse`.
**Called by**: All adapters, `analysis/llm_analysis/category_analyzer.py`.

### `llm/client.py`
**Purpose**: LLM client factory — select and instantiate the right adapter based on config.
**Responsibilities**:
- Read provider setting from config
- Instantiate appropriate adapter
- Wrap with retry logic
- Provide a unified interface to callers
**Inputs**: `AppConfig`.
**Outputs**: `LLMClient` instance.
**Called by**: `pipeline/runner.py` (creates client once, passes to analysis stage).

### `llm/retry.py`
**Purpose**: Retry and rate limiting logic for LLM API calls.
**Responsibilities**:
- Exponential backoff on rate limit errors
- Configurable max retries
- Timeout enforcement
- Cost tracking (token counts)
**Called by**: `llm/client.py` (wraps adapter calls).

### `llm/adapters/anthropic.py`
**Purpose**: Anthropic Claude API adapter.
**Responsibilities**: Translate `LLMClient.complete()` calls into Anthropic SDK calls.
**Dependencies**: `anthropic` SDK.

### `llm/adapters/openai.py`
**Purpose**: OpenAI API adapter.
**Dependencies**: `openai` SDK.

### `llm/adapters/mock.py`
**Purpose**: Mock adapter for testing — replays recorded responses.
**Responsibilities**:
- Load recorded responses from JSON file
- Match prompts to responses (exact or fuzzy)
- Return deterministic results
- Essential for integration and golden tests
**Dependencies**: None (no external API calls).

---

## Source: CLI (`src/slait/cli/`)

### `cli/main.py`
**Purpose**: Click application definition and command group setup.
**Responsibilities**:
- Define top-level CLI group (`slait`)
- Register subcommands
- Set up global options (verbosity, config path)
**Called by**: `__main__.py`.

### `cli/commands/evaluate.py`
**Purpose**: The `slait evaluate` command.
**Responsibilities**:
- Accept transcript path(s) and options (rubric, format, output file)
- Load config
- Create pipeline runner
- Execute pipeline
- Display results
**Inputs**: CLI arguments.
**Outputs**: Evaluation report to stdout or file.
**Dependencies**: `config/loader.py`, `pipeline/runner.py`.
**Data flow**: User types command → Click parses args → config loaded → pipeline runs → output displayed.

### `cli/commands/validate.py`
**Purpose**: The `slait validate` command — check if a transcript file is parseable.
**Responsibilities**:
- Run ingestion + parsing only (no analysis/evaluation)
- Report any warnings or errors
- Useful for debugging format issues
**Inputs**: Transcript file path.
**Outputs**: Validation result (pass/fail + details).

---

## Source: Pipeline (`src/slait/pipeline/`)

### `pipeline/runner.py`
**Purpose**: The glue — wires all pipeline stages together and executes them in sequence.
**Responsibilities**:
- Accept config + input path
- Instantiate stage objects
- Call stages in order: ingest → parse → analyze → evaluate → report
- Handle stage failures (produce partial results or clear error messages)
- Log stage durations for performance visibility
**Inputs**: `AppConfig`, transcript file `Path`.
**Outputs**: Formatted report string.
**Dependencies**: All stage modules.
**Called by**: `cli/commands/evaluate.py`.

This is the ONLY file that imports from multiple stage modules. All other modules have narrow dependency scopes.

---

## Tests

### `tests/conftest.py`
**Purpose**: Shared pytest fixtures — sample transcripts, mock LLM client, default config.

### `tests/fixtures/transcripts/*.json`
**Purpose**: Sample transcripts of varying quality for testing. Each represents a different scenario (simple bugfix, complex feature, poor debugging).

### `tests/fixtures/expected_outputs/*.json`
**Purpose**: Golden test expected outputs — the exact evaluation result expected for a given transcript + rubric.

### `tests/fixtures/llm_responses/*.json`
**Purpose**: Recorded LLM responses keyed by prompt hash. Used by mock adapter for deterministic testing.

### `tests/unit/test_*.py`
**Purpose**: One test file per source module. Tests individual functions with mocked dependencies. No I/O, no LLM calls.

### `tests/integration/test_pipeline.py`
**Purpose**: End-to-end pipeline test with mock LLM. Verifies that all stages connect correctly.

### `tests/golden/test_golden.py`
**Purpose**: Golden tests — run pipeline on fixture transcripts, compare output to expected. Catches unintended behavior changes.
