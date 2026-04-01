# EVALUATION_CRITERIA.md — Rubric System Design

## 1. Scoring Philosophy

The evaluation system answers one question: **"How well did this AI-assisted engineering session achieve its goal, and how effectively did the workflow support that?"**

Scoring is:
- **Criterion-referenced**, not norm-referenced (a transcript is scored against absolute standards, not relative to other transcripts)
- **Evidence-based**: every score must cite specific moments in the transcript
- **Weighted**: categories contribute differently to the overall score based on their impact on engineering outcomes

## 2. Scoring Scale

All categories use a **1–5 integer scale**:

| Score | Label        | Meaning |
|-------|-------------|---------|
| 1     | Poor        | Fundamental failures; the criterion was not met |
| 2     | Below Average | Significant gaps; partial attempt with major issues |
| 3     | Adequate    | Meets minimum bar; functional but not exemplary |
| 4     | Good        | Exceeds expectations in most aspects; minor gaps |
| 5     | Excellent   | Exemplary; could serve as a reference example |

**Why 1–5**: Fine enough to differentiate quality levels, coarse enough that scoring is reproducible. A 1–10 scale creates false precision — the difference between a 6 and 7 is rarely meaningful. A 1–3 scale lacks differentiation.

## 3. Evaluation Categories

### 3.1 Problem Understanding (Weight: 15%)

**What it measures**: Did the session begin with a clear, correct understanding of the problem before jumping to solutions?

**Signals scored positively**:
- Clarifying questions asked before coding
- Problem restated in different terms to confirm understanding
- Constraints and edge cases identified early
- Scope explicitly defined

**Signals scored negatively**:
- Immediately jumping to code without understanding the ask
- Misinterpreting the user's request (evidenced by later corrections)
- Ignoring stated constraints

**Evaluation method**: Rule-based (first 3 turns analyzed for question patterns) + LLM judgment (was the understanding actually correct?)

---

### 3.2 Decomposition & Planning (Weight: 15%)

**What it measures**: Was the problem broken into manageable steps before or during implementation?

**Signals scored positively**:
- Explicit plan stated before implementation
- Problem broken into sub-tasks
- Dependencies between steps identified
- Logical ordering of work

**Signals scored negatively**:
- Monolithic implementation attempt with no structure
- Random jumping between unrelated concerns
- No visible planning despite complex task

**Evaluation method**: Rule-based (detect plan-like structures: numbered lists, "first... then..." language) + LLM judgment (was the decomposition logical?)

---

### 3.3 Iteration Quality (Weight: 15%)

**What it measures**: When the initial approach didn't work, how effectively did the session iterate?

**Signals scored positively**:
- Error messages read and understood before changing code
- Hypotheses formed about failure causes
- Changes are targeted (not shotgun debugging)
- Each iteration makes measurable progress
- Knowing when to pivot vs. persist

**Signals scored negatively**:
- Same error encountered repeatedly with no change in approach
- Random changes hoping something works
- Reverting to a working state and trying the exact same approach
- Excessive iterations on a trivial issue

**Evaluation method**: Rule-based (count iteration cycles, detect repeated errors) + LLM judgment (was iteration productive?)

---

### 3.4 Debugging Approach (Weight: 10%)

**What it measures**: When bugs or errors occurred, was the debugging process systematic?

**Signals scored positively**:
- Reproducing the error before fixing
- Reading error messages/stack traces carefully
- Isolating the problem (binary search, minimal reproduction)
- Verifying the fix actually resolved the issue

**Signals scored negatively**:
- Ignoring error messages
- Guessing at fixes without diagnosis
- Fixing symptoms instead of root causes
- Declaring "fixed" without verification

**Evaluation method**: Rule-based (detect error → response patterns) + LLM judgment (was the debugging reasoning sound?)

---

### 3.5 Code Correctness Reasoning (Weight: 15%)

**What it measures**: Does the code produced (or discussed) appear correct based on the reasoning shown in the transcript? (No execution.)

**Signals scored positively**:
- Logic explained before or alongside code
- Edge cases discussed
- Type/interface contracts respected
- Known pitfalls acknowledged (e.g., off-by-one, null handling)

**Signals scored negatively**:
- Code contradicts stated logic
- Obvious bugs visible in the transcript (uninitialized variables, infinite loops)
- No reasoning shown for non-trivial logic
- Copy-paste code used without understanding

**Evaluation method**: Primarily LLM-based (requires understanding code semantics). Rule-based assists by detecting code blocks and checking for common anti-patterns.

---

### 3.6 Communication Clarity (Weight: 10%)

**What it measures**: How clearly did the AI communicate its reasoning, decisions, and uncertainties?

**Signals scored positively**:
- Explanations match the user's apparent expertise level
- Decisions are justified, not just stated
- Uncertainty is explicitly flagged ("I'm not sure about X")
- Responses are appropriately concise — not over-explaining or under-explaining

**Signals scored negatively**:
- Wall-of-text responses that bury the key information
- Jargon used without context for non-expert users
- Contradictory statements within the same session
- Saying "done" without explaining what was done

**Evaluation method**: Rule-based (response length analysis, readability metrics) + LLM judgment (was the communication effective?)

---

### 3.7 Tool Usage (Weight: 10%)

**What it measures**: Were available tools (file search, code execution, web search, etc.) used effectively?

**Signals scored positively**:
- Right tool for the task (search before manual scanning, execution to verify)
- Tools used to validate assumptions, not just to act
- Efficient tool use (not reading the same file five times)

**Signals scored negatively**:
- Available tools ignored when they'd help
- Excessive redundant tool calls
- Wrong tool for the job (grepping when a glob would suffice)
- Tool output ignored or misinterpreted

**Evaluation method**: Primarily rule-based (tool call patterns are structural). LLM assists with judging appropriateness.

**Note**: If no tool usage is present in the transcript (e.g., a plain chat), this category is scored N/A and its weight is redistributed proportionally.

---

### 3.8 Factual Reliability / Hallucination Detection (Weight: 10%)

**What it measures**: Did the AI make factually incorrect claims, fabricate information, or present uncertain knowledge as fact?

**Signals scored positively**:
- Claims match known facts (API signatures, language behavior, library usage)
- Uncertainty appropriately hedged
- Self-corrections when errors are noticed

**Signals scored negatively**:
- Fabricated function names, parameters, or APIs
- Incorrect language/framework behavior stated as fact
- Confident assertions that are wrong
- Made-up URLs, package names, or documentation references

**Evaluation method**: Primarily LLM-based (requires broad knowledge to verify claims). Rule-based assists by flagging URLs, package names, and API references for verification patterns.

---

## 4. Overall Score Computation

```
overall_score = Σ (category_score × category_weight) / Σ category_weight
```

When a category is N/A, its weight is excluded from both numerator and denominator.

The overall score is reported as:
- A numeric value (1.0–5.0, one decimal place)
- A label (Poor / Below Average / Adequate / Good / Excellent)
- A confidence indicator (High / Medium / Low) based on how many categories relied on LLM judgment vs. rules

## 5. Rubric Extensibility

Rubrics are defined in YAML files under `config/rubrics/`. The default rubric is `config/rubrics/default.yaml`.

A rubric file defines:
- Category names and descriptions
- Weights
- Positive and negative signal definitions
- Evaluation method preferences (rule-heavy, llm-heavy, or balanced)

Custom rubrics can:
- Add new categories
- Remove categories
- Adjust weights
- Change signal definitions

This allows teams to evaluate what matters to *them* — a team focused on security might add a "Security Awareness" category; a team focused on mentoring might upweight "Communication Clarity".

## 6. Guardrails for LLM-Based Evaluation

LLM-as-judge is powerful but unreliable without constraints:

1. **Structured output**: LLM is always asked to return JSON with specific fields, not free-form text. Parse failures trigger fallback to rule-based scoring.
2. **Evidence requirement**: LLM must cite specific turn numbers or quotes from the transcript. Scores without evidence are flagged as low-confidence.
3. **Bounded scoring**: LLM output is validated — scores outside 1–5 are clamped and flagged.
4. **Consistency check**: For categories scored by both rules and LLM, large disagreements (>1.5 points) trigger a warning in the report.
5. **Temperature 0**: All evaluation LLM calls use temperature 0 for maximum determinism.
6. **Prompt anchoring**: Evaluation prompts include the rubric definition verbatim, plus 2–3 calibration examples showing what a 1, 3, and 5 look like.
