# DESIGN_DECISIONS.md — Rationale for Key Decisions

This document records the *why* behind architectural choices. Each section presents the decision, alternatives considered, and the reasoning that led to the chosen approach.

---

## 1. Pipeline Architecture over Event-Driven or Service-Based

**Decision**: Linear staged pipeline with typed boundaries.

**Alternatives considered**:
- **Event-driven**: Each stage emits events consumed by downstream stages. Enables fan-out (e.g., multiple analyzers in parallel).
- **Service-oriented**: Each stage is an independent service communicating via HTTP/gRPC.
- **Monolithic function**: Single function that does everything.

**Why pipeline wins**:
- The data flow is inherently sequential — you can't evaluate before analyzing, can't analyze before parsing
- A CLI tool processing one file at a time doesn't benefit from the complexity of events or services
- Typed stage boundaries provide the same decoupling benefits as service contracts, without the operational overhead
- Testing is trivial: mock the input, assert on the output

**Trade-off accepted**: Limited parallelism. If we need to analyze 1000 transcripts, we'd need to add a batch orchestration layer on top. This is acceptable for v1.

---

## 2. Hybrid Rule + LLM Evaluation over Pure LLM

**Decision**: Use rule-based heuristics for structural patterns, LLM for nuanced judgments.

**Alternatives considered**:
- **Pure LLM**: Send the entire transcript to an LLM with the rubric and ask for scores.
- **Pure rule-based**: No LLM dependency, all evaluation via heuristics.

**Why hybrid wins**:
- Pure LLM is expensive ($0.05–0.50 per evaluation), slow (10–30s), and non-deterministic
- Pure rules can't assess reasoning quality, communication clarity, or factual accuracy
- Hybrid gives deterministic baselines (rules) with nuanced overlay (LLM)
- Graceful degradation: if LLM is unavailable, rules still produce useful (if limited) evaluations

**Trade-off accepted**: More complex codebase. Two evaluation paths means more code to maintain. But the reliability and cost benefits justify this.

---

## 3. YAML Rubric Configuration over Hardcoded Criteria

**Decision**: Evaluation criteria are defined in YAML files, not in source code.

**Alternatives considered**:
- **Hardcoded in Python**: Criteria as constants in evaluation module.
- **Database-backed**: Criteria stored in a database for dynamic updates.

**Why YAML wins**:
- Non-engineers (e.g., engineering managers defining rubrics) can modify criteria without touching code
- Version-controllable alongside code
- No database dependency for a CLI tool
- Multiple rubric profiles support different evaluation contexts (e.g., "junior_dev" vs "senior_dev" vs "debugging_session")

**Trade-off accepted**: YAML is less expressive than Python — complex scoring logic can't live in config. The rubric defines *what* to evaluate and *how much it matters*, but the *how* (evaluation logic) stays in code.

---

## 4. Python over TypeScript/Go/Rust

**Decision**: Python 3.11+ as the implementation language.

**Alternatives considered**:
- **TypeScript**: Strong typing, good ecosystem, runs everywhere
- **Go**: Fast, simple, great CLI tooling
- **Rust**: Performance, safety

**Why Python wins**:
- Best-in-class LLM SDK support (Anthropic, OpenAI SDKs are Python-first)
- Rich NLP ecosystem if we need it later (spaCy, transformers)
- Dataclasses + Protocols give us the typing benefits we need
- Fastest path to a working prototype
- The target audience (developers evaluating AI sessions) already knows Python

**Trade-off accepted**: Slower execution than Go/Rust. But the bottleneck is LLM API calls (seconds), not local computation (milliseconds). Python's speed is irrelevant here.

---

## 5. CLI-First over Web UI

**Decision**: Command-line interface as the primary (and only v1) interface.

**Alternatives considered**:
- **Web UI**: Dashboard with drag-and-drop transcript upload
- **API server**: REST/GraphQL API for programmatic access
- **VS Code extension**: Integrated into the IDE

**Why CLI wins**:
- Composable with existing tools (pipe output, integrate with CI)
- Zero deployment overhead
- Fastest to build
- The target user (an engineer evaluating sessions) lives in the terminal
- API server can be added later by wrapping the pipeline — CLI doesn't preclude it

**Trade-off accepted**: No visual dashboard for non-technical stakeholders. If needed, the Markdown output can be rendered by any Markdown viewer.

---

## 6. Stateless Pipeline over Database-Backed

**Decision**: No persistent state. Every run is independent.

**Alternatives considered**:
- **SQLite**: Store evaluation history for trend analysis
- **JSON file store**: Append results to a local file

**Why stateless wins**:
- Simpler to reason about, test, and debug
- No migration headaches
- Output files serve as the "database" — users can diff, grep, and version-control them
- Trend analysis can be built on top of stored output files later

**Trade-off accepted**: No built-in trend tracking. Users who want "how has quality changed over time?" need to manage their own output file collection.

---

## 7. Prompt Templates in Config over Hardcoded Strings

**Decision**: All LLM prompts are stored as Jinja2 templates in `config/prompts/`.

**Alternatives considered**:
- **Hardcoded f-strings**: Prompts as Python string constants
- **Separate prompt management service**: External tool for prompt versioning

**Why templates win**:
- Prompts change more frequently than code — decoupling enables rapid iteration
- Jinja2 allows conditional sections (include tool analysis only if tools were used)
- Non-engineers can review and modify prompts
- Version-controllable with meaningful diffs

**Trade-off accepted**: Jinja2 adds a dependency and a learning curve. But the alternative (prompts buried in Python code) makes prompt iteration painful.

---

## 8. Structured LLM Output over Free-Form

**Decision**: All LLM calls request JSON output with a defined schema.

**Alternatives considered**:
- **Free-form text**: Let the LLM write natural language, parse it afterward
- **XML**: Structured but verbose

**Why structured JSON wins**:
- Parseable without additional NLP
- Schema validation catches malformed responses immediately
- Models are increasingly good at JSON output (especially with system prompts)
- Failed parsing triggers a clean fallback path (rule-based scoring)

**Trade-off accepted**: Constraining output format may reduce LLM reasoning quality slightly. Mitigated by allowing a "reasoning" field in the JSON schema where the LLM can think before scoring.

---

## 9. Click over Argparse for CLI

**Decision**: Use `click` library for CLI argument parsing.

**Alternatives considered**:
- **argparse**: Standard library, no dependency
- **typer**: Modern, type-hint based
- **fire**: Auto-generates CLI from functions

**Why click wins**:
- More composable than argparse (command groups, plugins)
- Better help text generation
- Widely understood in the Python ecosystem
- `typer` is built on click anyway — using click directly avoids the abstraction layer

**Trade-off accepted**: External dependency. But click is stable, well-maintained, and effectively standard for Python CLIs.
