# DESIGN_PRINCIPLES.md — Guiding Principles and Trade-offs

## Core Principles

### 1. Simplicity Over Cleverness

Every component does one thing. The pipeline has five stages because there are five logical transformations. There are no "smart" routing layers, no dynamic plugin discovery, no dependency injection frameworks. Components are wired together explicitly in `pipeline/runner.py`.

**Why**: A developer reading this codebase for the first time should understand the full data flow in under 10 minutes. The cost of this simplicity is some boilerplate (explicit imports, manual registration), but boilerplate is searchable and debuggable. Magic is neither.

### 2. Typed Boundaries, Flexible Internals

Every stage boundary is a well-defined dataclass. Inside a stage, implementation can be whatever works best. This means:
- Adding a new pattern detector doesn't require changing any data types
- Swapping an LLM provider doesn't affect the evaluation engine
- Refactoring parsing internals can't break analysis logic

**Why**: The most common maintenance tasks (add a pattern, change a prompt, fix a parser bug) should be scoped to a single module. Typed boundaries enforce this.

### 3. Graceful Degradation

If the LLM is unavailable, the system still works — it produces rule-based evaluations with lower confidence. If a transcript format is partially unparseable, the system produces a result from what it could parse, with warnings. If a rubric category has no signals, it's marked N/A rather than scored zero.

**Why**: A tool that fails when any dependency is imperfect won't get used. Real-world transcripts are messy. LLM APIs have outages. The system must be useful even in degraded conditions.

### 4. Evidence-Based Scoring

Every score must trace back to specific evidence in the transcript. Scores without evidence are flagged as low-confidence. This is enforced at both the rule level (patterns cite turn numbers) and the LLM level (prompts require evidence in the response schema).

**Why**: Opaque scores are useless for improvement. If a user gets a 2/5 on "Debugging Approach" and there's no explanation, they can't act on it. Evidence turns a score into a learning opportunity.

### 5. Configuration Over Code for Variable Concerns

Things that change based on context (category weights, prompt text, output format) live in config. Things that are fundamental to the system (pipeline stages, data models, scoring arithmetic) live in code.

**Why**: The rubric is a product decision, not an engineering decision. It should be changeable by someone who doesn't write Python. The pipeline structure is an engineering decision and should be changeable only by someone who understands the system.

---

## Trade-offs Made

### Accepted: No Real-Time / Streaming

The pipeline processes complete transcripts. It doesn't evaluate a session as it happens.

**Impact**: Can't provide live feedback during a session.
**Why accepted**: Real-time evaluation would require incremental analysis (evaluating partial transcripts), which fundamentally changes the architecture. The batch model is simpler and sufficient for post-hoc analysis. Real-time can be added later as a separate mode.

### Accepted: Single LLM Call Per Category

Each evaluation category gets one LLM call with a focused prompt, rather than a single massive prompt covering all categories.

**Impact**: More API calls (8 instead of 1), higher total cost per evaluation.
**Why accepted**: Focused prompts produce higher-quality results. A single massive prompt causes attention dilution — the LLM loses focus across 8 different evaluation criteria. The cost difference ($0.02 vs $0.01) is negligible. Individual category calls also allow partial success — if one call fails, seven categories still get LLM assessment.

### Accepted: No Database / Persistence

Results are produced and output. Nothing is stored between runs.

**Impact**: No trend analysis, no historical comparison without external tooling.
**Why accepted**: A database introduces deployment complexity (migrations, backups, connection management) that's inappropriate for a CLI tool. Users can store output files and diff them. A persistence layer can be added in v2 if demand materializes.

### Accepted: Python's Speed Limitations

Python is slower than compiled languages for text processing.

**Impact**: Large transcripts (1000+ turns) may take a few seconds to parse and analyze (excluding LLM calls).
**Why accepted**: The bottleneck is LLM API calls (2–30 seconds per call), not local computation. Optimizing local speed would save milliseconds while the user waits seconds for API responses. Python's ecosystem advantages far outweigh its speed disadvantage.

### Rejected: Microservices

Considered splitting each stage into a separate service for independent scaling and deployment.

**Why rejected**: This is a single-user CLI tool. Microservices add network latency, operational complexity, and deployment overhead. The pipeline stages don't need independent scaling — they all run once per evaluation.

### Rejected: Graph-Based Pipeline

Considered a DAG-based pipeline where stages can have multiple inputs/outputs and run in parallel.

**Why rejected**: The data flow is linear. There's no meaningful parallelism in the pipeline (you can't evaluate before analyzing). A graph framework would add complexity for zero benefit. If we later need parallel analysis (e.g., multiple LLM calls concurrently), we can add `asyncio.gather()` within the analysis stage — we don't need a graph framework for that.

---

## Scalability Path

The design scales along three axes:

### 1. Transcript Complexity
More turns, more tool calls, more code blocks → parser and extractors do more work, but they're all O(n) in transcript size. LLM prompts use excerpts, not full transcripts, so LLM cost doesn't scale with transcript length.

### 2. Evaluation Breadth
More rubric categories → more pattern detectors, more LLM calls. This scales linearly and each category is independent. Adding a category is additive, not multiplicative.

### 3. Throughput
More transcripts to evaluate → currently sequential. The architecture supports parallelism at the transcript level trivially: `asyncio.gather(*[evaluate(t) for t in transcripts])`. No architectural changes needed, just a batch mode wrapper.

---

## Complexity Budget

The following components are intentionally simple and should resist complexity creep:

| Component | Max Acceptable Complexity | If You're Tempted to Add More |
|-----------|--------------------------|-------------------------------|
| Pipeline runner | Flat list of stage calls | You're probably solving the wrong problem |
| Config loader | Read YAML, validate, return | Not a feature flag system |
| Format handlers | Detect + parse, that's it | Don't add transformation logic here |
| Report formatters | Serialize to string | Don't add analysis logic here |
| CLI commands | Parse args, call pipeline | Don't add business logic here |

The following components are expected to grow and should be designed accordingly:

| Component | Expected Growth | Design Support |
|-----------|----------------|----------------|
| Pattern detectors | New patterns regularly | Plugin protocol, one-file-per-pattern |
| LLM prompts | Frequent refinement | Template files, not code |
| Rubric definitions | Multiple rubric profiles | YAML config, rubric selection flag |
| Output formats | New formats for new audiences | Formatter protocol, one-file-per-format |
