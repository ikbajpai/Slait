# MODULE_INTERFACES.md — Core Module Interface Specifications

This document defines the public interface for each module — what it accepts, what it returns, and the protocols that enable extensibility.

---

## 1. Ingestion Module

### Public Interface

```
ingest(path: Path) -> RawTranscript
    Raises: IngestionError (file not found, empty, unparseable)
```

### FormatHandler Protocol

```
class FormatHandler(Protocol):
    name: str                                    # e.g., "json", "markdown"
    priority: int                                # Higher = tried first (0–100)

    def can_handle(path: Path, content: str) -> bool
        """Return True if this handler can parse the given content."""

    def parse(content: str, metadata: dict) -> RawTranscript
        """Parse content into a RawTranscript. May raise FormatError."""
```

### Internal Components

| Component | Responsibility |
|-----------|---------------|
| `ingestor.py` | Orchestrate: read file, try handlers, validate result |
| `formats/json_handler.py` | Parse JSON transcripts (priority: 90) |
| `formats/markdown_handler.py` | Parse Markdown transcripts (priority: 70) |
| `formats/plaintext_handler.py` | Parse plain text (priority: 10, fallback) |

---

## 2. Parsing Module

### Public Interface

```
parse(raw: RawTranscript) -> StructuredTranscript
    Always succeeds (unparseable sections kept as plain text).
```

### Internal Components

| Component | Responsibility | Input → Output |
|-----------|---------------|----------------|
| `parser.py` | Orchestrate all extractors | `RawTranscript` → `StructuredTranscript` |
| `turn_splitter.py` | Split into turns | `str` → `list[(Speaker, str)]` |
| `code_extractor.py` | Extract code blocks | `str` → `list[CodeBlock]` |
| `tool_extractor.py` | Extract tool calls | `str` → `list[ToolCall]` |
| `error_extractor.py` | Extract errors | `str` → `list[str]` |

---

## 3. Analysis Module

### Public Interface

```
analyze(transcript: StructuredTranscript, config: AppConfig, llm_client: LLMClient | None) -> AnalysisResult
    If llm_client is None, only rule-based analysis runs.
```

### PatternDetector Protocol

```
class PatternDetector(Protocol):
    name: str                                    # e.g., "clarification", "debugging_loop"
    categories: list[str]                        # Which evaluation categories this informs

    def detect(transcript: StructuredTranscript) -> list[Pattern]
        """Detect patterns in the transcript. Returns empty list if none found."""
```

### Internal Components

| Component | Responsibility |
|-----------|---------------|
| `analyzer.py` | Run all detectors + LLM analysis, aggregate |
| `signal_aggregator.py` | Merge rule + LLM results into per-category signals |
| `patterns/*.py` | One file per pattern type (6 detectors) |
| `llm_analysis/category_analyzer.py` | Run LLM evaluation per category |
| `llm_analysis/prompt_builder.py` | Build prompts from templates |

### Data Transformation

```
StructuredTranscript
    ├── [PatternDetectors] ──→ list[Pattern]
    ├── [CategoryAnalyzer]  ──→ list[LLMAssessment]
    └── [SignalAggregator]  ──→ dict[category_name, list[Signal]]
                                       ↓
                               AnalysisResult
```

---

## 4. Evaluation Module

### Public Interface

```
evaluate(analysis: AnalysisResult, config: AppConfig) -> EvaluationResult
    Always succeeds (categories without signals are marked N/A).
```

### Internal Components

| Component | Responsibility | Input → Output |
|-----------|---------------|----------------|
| `evaluator.py` | Orchestrate per-category scoring | `AnalysisResult` → `EvaluationResult` |
| `rubric_loader.py` | Load + validate rubric YAML | `str` → `RubricDefinition` |
| `scorer.py` | Score one category from signals | `list[Signal]` → `CategoryScore` |
| `justification.py` | Generate justification text | `CategoryScore` + signals → `str` |

### Scoring Algorithm (per category)

```
IF llm_score AND rule_score exist:
    IF abs(llm_score - rule_score) <= 1.5:
        final_score = llm_score         # Trust LLM when aligned with rules
    ELSE:
        final_score = 0.6 * llm_score + 0.4 * rule_score
        add_warning("LLM and rules disagree for {category}")
ELIF llm_score only:
    final_score = llm_score
    confidence = medium
ELIF rule_score only:
    final_score = rule_score_heuristic(positive_count, negative_count)
    confidence = low
ELSE:
    mark category as N/A
```

---

## 5. Reporting Module

### Public Interface

```
report(evaluation: EvaluationResult, transcript: StructuredTranscript, config: AppConfig) -> str
    Returns formatted report string.
```

### ReportFormatter Protocol

```
class ReportFormatter(Protocol):
    name: str                                    # e.g., "markdown", "json", "terminal"
    file_extension: str                          # e.g., ".md", ".json", ".txt"

    def format(evaluation: EvaluationResult, transcript: StructuredTranscript) -> str
        """Render the evaluation as a formatted string."""
```

### Internal Components

| Component | Responsibility |
|-----------|---------------|
| `reporter.py` | Select formatter, generate suggestions, invoke |
| `suggestion_generator.py` | Produce actionable improvement advice |
| `formatters/json_formatter.py` | JSON output |
| `formatters/markdown_formatter.py` | Markdown output |
| `formatters/terminal_formatter.py` | Terminal-colored output |

---

## 6. LLM Module

### Public Interface

```
create_client(config: AppConfig) -> LLMClient | None
    Returns None if no API key configured (graceful degradation).
```

### LLMClient Protocol

```
class LLMClient(Protocol):
    async def complete(
        prompt: str,
        temperature: float = 0.0,
        max_tokens: int = 4096,
        response_format: str = "json"       # "json" | "text"
    ) -> LLMResponse

LLMResponse:
    content: str
    usage: TokenUsage                        # prompt_tokens, completion_tokens
    latency_ms: int
    model: str
```

### Internal Components

| Component | Responsibility |
|-----------|---------------|
| `client.py` | Factory: create appropriate adapter from config |
| `retry.py` | Exponential backoff, timeout, rate limit handling |
| `adapters/anthropic.py` | Anthropic Claude SDK adapter |
| `adapters/openai.py` | OpenAI SDK adapter |
| `adapters/mock.py` | Recorded response replay for testing |

---

## 7. Pipeline Module

### Public Interface

```
run(config: AppConfig, input_path: Path) -> str
    Executes the full pipeline, returns formatted report.
    Raises: PipelineError (wraps any stage error with context).
```

### Orchestration Flow

```python
# Conceptual flow (not implementation code)
def run(config, input_path):
    raw = ingest(input_path)
    structured = parse(raw)
    llm_client = create_client(config)     # May return None
    analysis = analyze(structured, config, llm_client)
    evaluation = evaluate(analysis, config)
    return report(evaluation, structured, config)
```

---

## 8. CLI Module

### Commands

| Command | Description | Key Arguments |
|---------|------------|---------------|
| `slait evaluate <path>` | Evaluate transcript(s) | `--rubric`, `--format`, `--output`, `--verbose` |
| `slait validate <path>` | Check if transcript is parseable | `--verbose` |

### Argument Details

```
evaluate:
  path          Transcript file or directory (required)
  --rubric      Rubric name or path (default: "default")
  --format      Output format: json|markdown|terminal (default: from config)
  --output      Output file path (default: stdout)
  --verbose     Show detailed processing info
  --no-llm      Skip LLM analysis, rule-based only

validate:
  path          Transcript file (required)
  --verbose     Show turn-by-turn parse details
```
