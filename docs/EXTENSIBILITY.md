# EXTENSIBILITY.md — Extension Points and Future Growth

## Design for Extension, Not Prediction

SLAIT is designed with clear extension points — places where new functionality can be added without modifying existing code. It is *not* designed for hypothetical requirements that may never materialize.

---

## 1. Extension Points in v1

### 1.1 Input Formats

**Where**: `src/slait/ingestion/formats/`

**How to extend**: Add a new format handler module (e.g., `xml_handler.py`) that implements the `FormatHandler` protocol:
- `can_handle(path: Path, content: str) -> bool`
- `parse(content: str) -> RawTranscript`

Register it in the format registry. No other code changes needed.

**Likely extensions**: CSV exports from chat tools, API response format from Claude/ChatGPT web apps, IDE plugin log formats.

---

### 1.2 Evaluation Categories

**Where**: `config/rubrics/*.yaml`

**How to extend**: Add a new category to a rubric YAML file with:
- Name, description, weight
- Positive and negative signal definitions
- Evaluation method preference

The evaluation engine automatically picks up new categories from the rubric. You only need code changes if the new category requires a novel signal detection pattern.

**Likely extensions**: Security Awareness, Testing Coverage, Documentation Quality, Accessibility Consideration.

---

### 1.3 LLM Providers

**Where**: `src/slait/llm/adapters/`

**How to extend**: Implement the `LLMClient` protocol:
- `async def complete(prompt: str, temperature: float, max_tokens: int) -> LLMResponse`

Add the adapter module and register it in the provider config.

**Likely extensions**: Google Gemini, local models via Ollama, Azure OpenAI.

---

### 1.4 Output Formats

**Where**: `src/slait/reporting/formatters/`

**How to extend**: Implement the `ReportFormatter` protocol:
- `def format(result: EvaluationResult, transcript: StructuredTranscript) -> str`

Register in the formatter registry.

**Likely extensions**: HTML report, PDF, CSV for spreadsheet import, SARIF (for IDE integration).

---

### 1.5 Analysis Patterns

**Where**: `src/slait/analysis/patterns/`

**How to extend**: Add a new pattern detector that implements `PatternDetector`:
- `def detect(transcript: StructuredTranscript) -> list[Pattern]`

Register it in the pattern registry.

**Likely extensions**: Security-related patterns (credential exposure in code), performance anti-patterns, accessibility patterns.

---

## 2. What Is NOT Designed for Extension (and Why)

### Pipeline Stage Order
The pipeline is a fixed sequence: ingest → parse → analyze → evaluate → report. This order is inherent to the problem and won't change. Making it configurable would add complexity without value.

### Scoring Scale
The 1–5 scale is baked into the evaluation logic, rubric format, and reporting templates. Changing it would require coordinated changes across multiple components. This is intentional — a scoring scale should be stable.

### Core Data Models
`RawTranscript`, `StructuredTranscript`, `AnalysisResult`, `EvaluationResult` are the pipeline's backbone. They can be extended (new fields) but not replaced. This is by design — stable data contracts enable independent module development.

---

## 3. Future Extensions (Prioritized)

### Tier 1: High Value, Low Effort

1. **Batch mode with comparison report**: Process a directory of transcripts and produce a comparison matrix. Requires: new CLI command, new report formatter. No pipeline changes.

2. **Custom rubric profiles**: Users create their own YAML rubrics. Already supported by the architecture — just needs a CLI flag (`--rubric path/to/custom.yaml`).

3. **Confidence calibration data**: Collect (score, human_rating) pairs to calibrate LLM scoring accuracy over time. Requires: optional output field, separate calibration script.

### Tier 2: High Value, Medium Effort

4. **GitHub Action / CI integration**: Run SLAIT on AI-assisted PRs automatically. Requires: GitHub Action wrapper, SARIF or JSON output formatter, exit code based on score threshold.

5. **Multi-agent session support**: Transcripts involving multiple AI agents (e.g., architect + coder + reviewer). Requires: parsing changes (more than 2 speakers), analysis changes (per-agent scoring).

6. **Session comparison**: "Was this session better than the last one on the same task?" Requires: session matching heuristics, delta scoring logic.

### Tier 3: High Value, High Effort

7. **Training dataset generation**: Convert evaluated transcripts into preference pairs for RLHF. Requires: new export module, careful data formatting.

8. **Benchmarking system**: Standardized test suite of transcripts with known-good evaluations. Requires: curated dataset, regression testing framework.

9. **Real-time evaluation**: Stream evaluation as the session happens (IDE plugin). Requires: incremental analysis (currently batch), WebSocket or LSP interface.

---

## 4. Migration Path: CLI → API → Platform

The architecture supports gradual evolution:

1. **v1 (CLI)**: Single-user, single-transcript, local execution
2. **v2 (API)**: Wrap pipeline in FastAPI, add authentication, serve evaluations over HTTP
3. **v3 (Platform)**: Add persistence (Postgres), user management, dashboard, trend tracking

Each step adds a layer *on top of* the existing pipeline. The core modules (parsing, analysis, evaluation) remain unchanged. This is the primary benefit of the pipeline architecture — the "inner loop" is reusable regardless of how the system is deployed.
