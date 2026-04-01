"""Generate actionable improvement suggestions from evaluation results."""

from __future__ import annotations

from slait.models.evaluation import EvaluationResult

_SUGGESTION_MAP: dict[str, list[str]] = {
    "problem_understanding": [
        "Before writing code, restate the problem in your own words and ask if you've understood correctly.",
        "Identify constraints and edge cases before implementation — not after.",
        "Ask clarifying questions early. A wrong assumption at turn 1 compounds into many wasted turns.",
    ],
    "decomposition_planning": [
        "Break the problem into numbered steps before starting. Share the plan explicitly.",
        "Identify dependencies between steps — what must be true before step N can start?",
        "For complex tasks, plan in two phases: rough sketch of approach, then detailed steps.",
    ],
    "iteration_quality": [
        "Read the full error message before changing anything. The fix is usually in the error.",
        "Each iteration should test one hypothesis. Random multi-change iterations make it hard to know what worked.",
        "If three iterations haven't converged, step back and reconsider the approach entirely.",
    ],
    "debugging_approach": [
        "Before fixing, reproduce the bug with the minimal possible input.",
        "Distinguish symptoms from root causes — fix the cause, not the symptom.",
        "After a fix, verify it actually works. Don't assume.",
    ],
    "code_correctness_reasoning": [
        "Explain the logic of non-trivial code before or alongside it.",
        "Explicitly address edge cases: empty inputs, boundary values, null/None.",
        "When copying or adapting code, understand it first — misapplied patterns cause bugs.",
    ],
    "communication_clarity": [
        "State decisions and their rationale, not just the outcome.",
        "Flag uncertainty explicitly: 'I'm not sure about X, let me verify' beats confident wrongness.",
        "Lead with the key point, then elaborate. Don't bury the answer at the bottom.",
    ],
    "tool_usage": [
        "Use tools to validate assumptions — search before guessing, execute before claiming.",
        "If you read the same file twice, something went wrong. Cache the content mentally.",
        "Always interpret tool output. If a search returns nothing, that's a signal — don't ignore it.",
    ],
    "factual_reliability": [
        "When uncertain about an API or behavior, hedge: 'I believe X, but check the docs.'",
        "Don't fabricate function names or parameters. If you don't know, say so.",
        "Self-correct immediately when you notice an error, rather than letting it propagate.",
    ],
}


def generate_suggestions(evaluation: EvaluationResult, max_suggestions: int = 5) -> list[str]:
    """Return actionable suggestions for the lowest-scoring applicable categories."""
    applicable = [s for s in evaluation.category_scores if s.applicable]
    if not applicable:
        return []

    # Focus on lowest-scoring categories
    weakest = sorted(applicable, key=lambda s: s.score)[:3]
    suggestions: list[str] = []

    for cat_score in weakest:
        if cat_score.score >= 4:
            break  # No suggestions needed for high scores
        cat_suggestions = _SUGGESTION_MAP.get(cat_score.name, [])
        # Pick most relevant suggestion based on score
        if cat_suggestions:
            idx = max(0, min(len(cat_suggestions) - 1, 4 - cat_score.score))
            suggestions.append(
                f"[{cat_score.display_name}] {cat_suggestions[idx]}"
            )

    return suggestions[:max_suggestions]
