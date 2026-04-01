# DATA_FLOW.md — Complete Data Flow Specification

## Pipeline Overview

```
Input File(s) ──▶ Stage 1 ──▶ Stage 2 ──▶ Stage 3 ──▶ Stage 4 ──▶ Stage 5 ──▶ Output
                 Ingest      Parse       Analyze     Evaluate    Report
```

Every stage boundary has a well-defined data type. Data flows forward only — no stage reads from a previous stage's input.

---

## Stage 1: Ingestion

**Input**: File path(s) on disk — JSON, Markdown, or plain text
**Output**: `RawTranscript`

```
RawTranscript:
  source_path: str                  # Original file location
  format_detected: enum             # json | markdown | plaintext
  raw_content: str                  # Full file content, unmodified
  metadata: dict                    # Any top-level metadata found (timestamps, model name, etc.)
  validation_errors: list[str]      # Non-fatal warnings (e.g., "no timestamps found")
```

**What happens**:
1. File is read from disk
2. Format is detected (file extension first, then content heuristics)
3. Basic validation: file is non-empty, contains at least 2 turns, has identifiable speaker markers
4. Metadata extraction: timestamps, model identifiers, session IDs (if present)
5. `RawTranscript` is constructed and passed forward

**Decision point**: If validation finds fatal errors (empty file, no recognizable turns), the pipeline stops here with a clear error message. Non-fatal issues are carried as warnings.

---

## Stage 2: Parsing & Normalization

**Input**: `RawTranscript`
**Output**: `StructuredTranscript`

```
StructuredTranscript:
  turns: list[Turn]
  session_metadata: SessionMetadata

Turn:
  index: int                        # 0-based position in conversation
  speaker: enum                     # user | assistant
  content: str                      # The text of this turn
  tool_calls: list[ToolCall]        # Extracted tool usage (name, input, output)
  code_blocks: list[CodeBlock]      # Extracted code (language, content)
  error_blocks: list[str]           # Extracted error messages/stack traces
  file_references: list[str]        # File paths mentioned
  timestamp: datetime | None        # If available

ToolCall:
  tool_name: str
  input_summary: str
  output_summary: str
  success: bool | None

CodeBlock:
  language: str | None
  content: str
  context: enum                     # written | discussed | error_output | example

SessionMetadata:
  total_turns: int
  user_turns: int
  assistant_turns: int
  total_tool_calls: int
  total_code_blocks: int
  estimated_duration: timedelta | None
```

**What happens**:
1. Raw content is split into turns using speaker markers (format-specific logic)
2. Each turn is parsed for embedded structures:
   - Code blocks (fenced with ```, or indented)
   - Tool call blocks (format-specific markers)
   - Error messages (stack trace patterns, "Error:", "Exception:")
   - File paths (regex for common path patterns)
3. Turns are classified as user or assistant
4. Metadata is aggregated (counts, durations)
5. Content is normalized (consistent whitespace, trimmed)

**Decision point**: None — this stage always produces output. Unparseable sections are kept as plain text in the turn's `content` field.

---

## Stage 3: Semantic Analysis

**Input**: `StructuredTranscript`
**Output**: `AnalysisResult`

```
AnalysisResult:
  patterns: list[Pattern]
  llm_assessments: list[LLMAssessment]
  signals: dict[str, list[Signal]]    # Keyed by evaluation category name

Pattern:
  type: enum                          # clarification_asked | plan_stated | error_encountered |
                                      # correction_made | debugging_loop | solution_pivot |
                                      # repeated_error | tool_misuse | ...
  turn_range: tuple[int, int]         # Which turns this pattern spans
  confidence: float                   # 0.0–1.0
  description: str

LLMAssessment:
  category: str                       # Which evaluation category this informs
  assessment: str                     # LLM's qualitative judgment
  evidence: list[str]                 # Quotes/turn references from transcript
  score_suggestion: int               # LLM's suggested score (1–5)
  confidence: float                   # LLM's self-assessed confidence

Signal:
  source: enum                        # rule_based | llm_based
  polarity: enum                      # positive | negative
  description: str
  evidence_turns: list[int]
  weight: float                       # How strongly this signal should influence the score
```

**What happens**:

**Rule-based analysis** (runs first, always):
1. **Turn pattern detection**: Scan conversation flow for structural patterns
   - First 3 assistant turns checked for clarifying questions → `clarification_asked`
   - Numbered lists / "step 1, step 2" → `plan_stated`
   - Error message followed by same error → `repeated_error`
   - User says "no", "that's wrong", "not what I asked" → `correction_made`
   - Multiple iterations on same problem → `debugging_loop`
2. **Tool usage analysis**: Count tool calls, detect redundancy, identify unused-but-available tools
3. **Response metrics**: Length distribution, code-to-text ratio, question frequency

**LLM-based analysis** (runs second, informed by rule results):
4. For each evaluation category, construct a focused prompt:
   - Include the relevant transcript segments (not the full transcript — token efficiency)
   - Include the rubric definition for this category
   - Include calibration examples
   - Ask for structured JSON output: assessment, evidence, score suggestion
5. Parse LLM responses, validate structure
6. On parse failure: log warning, mark category as "rule-based only"

**Signal aggregation**:
7. Combine rule-based patterns and LLM assessments into per-category signal lists
8. Each signal carries its source (rule vs. LLM) and polarity (positive vs. negative)

**Decision point**: If LLM is unavailable (no API key, rate limited, errors), the pipeline continues with rule-based signals only. The final report flags this as "limited analysis — LLM unavailable".

---

## Stage 4: Evaluation

**Input**: `AnalysisResult` + rubric config (loaded from YAML)
**Output**: `EvaluationResult`

```
EvaluationResult:
  category_scores: list[CategoryScore]
  overall_score: float                  # 1.0–5.0
  overall_label: str                    # Poor | Below Average | Adequate | Good | Excellent
  confidence: enum                      # high | medium | low
  warnings: list[str]                   # Any issues encountered during evaluation

CategoryScore:
  name: str
  score: int                            # 1–5
  weight: float                         # From rubric config
  justification: str                    # Why this score was given
  positive_evidence: list[str]          # What was done well
  negative_evidence: list[str]          # What was lacking
  signal_sources: dict[str, int]        # Count of rule_based vs llm_based signals used
  applicable: bool                      # False if N/A (e.g., no tools used)
```

**What happens**:
1. Load rubric definition (category names, weights, scoring guidance)
2. For each category:
   a. Collect all signals tagged to this category from `AnalysisResult`
   b. If LLM provided a score suggestion AND rules agree (within 1.5 points): use LLM score
   c. If LLM and rules disagree: use weighted blend (60% LLM, 40% rules) and add warning
   d. If only rules available: compute score from signal count/weight heuristic
   e. Generate justification text from evidence
   f. If category has no signals (e.g., no tool usage): mark as N/A
3. Compute overall score: weighted average of applicable categories
4. Determine confidence level:
   - High: >70% of categories had both LLM and rule signals
   - Medium: >50%
   - Low: <50% or LLM was unavailable

**Decision point**: Score clamping — any computed score outside [1, 5] is clamped to the boundary and a warning is added.

---

## Stage 5: Reporting

**Input**: `EvaluationResult` + `StructuredTranscript` (for context) + output format config
**Output**: Formatted report (string or file)

**What happens**:
1. Select output formatter based on config (JSON, Markdown, terminal)
2. Generate report sections:
   a. **Header**: Session metadata (source file, turn count, date)
   b. **Overall Score**: Numeric + label + confidence
   c. **Category Breakdown**: Table of scores with one-line justifications
   d. **Detailed Analysis**: Per-category deep dive with evidence
   e. **Strengths**: Top 3 things done well (highest-scored categories)
   f. **Improvement Suggestions**: Actionable recommendations derived from lowest-scored categories
   g. **Warnings**: Any caveats about the evaluation (LLM unavailable, low confidence, etc.)
3. Write to stdout or file based on CLI flags

**Decision point**: For batch mode (multiple transcripts), an additional summary section is generated comparing scores across transcripts.

---

## Complete Data Flow Example

```
User runs: slait evaluate session_log.json

1. CLI parses args, loads config
2. Ingestion reads session_log.json
   → RawTranscript{format=json, raw_content="...", metadata={model: "claude-3"}}

3. Parser splits into 24 turns (12 user, 12 assistant)
   → StructuredTranscript{turns=[Turn(speaker=user, content="Fix the login bug..."), ...]}

4. Rule analyzer detects:
   - clarification_asked at turns 1-2
   - plan_stated at turn 3
   - debugging_loop at turns 8-14
   - repeated_error at turns 10, 12 (same TypeError)
   → 7 rule-based signals

5. LLM analyzer evaluates 8 categories:
   - Sends focused prompts with relevant transcript excerpts
   - Receives structured assessments
   → 8 LLM assessments with scores and evidence

6. Signals aggregated:
   → AnalysisResult with 15 total signals across 8 categories

7. Evaluator applies default rubric:
   - Problem Understanding: 4/5 (asked clarifying questions, correctly scoped)
   - Iteration Quality: 2/5 (repeated same error twice without changing approach)
   - ... (6 more categories)
   → Overall: 3.4/5 "Adequate" (High confidence)

8. Reporter generates Markdown:
   - Summary table
   - Per-category details
   - Suggestion: "When encountering repeated errors, try a different approach rather than retrying"
   → Written to stdout
```
