"""The deployment decision procedure (pure functions, no imports).

One deterministic rule decides, for a capability, whether the agentic
voice deployment behind it should reuse a shared platform component, extend
one, or be built bespoke.

The rule is the thing the eval scores: the agent applies it to the
corpus facts of the capability it matched, and the frozen eval checks
the agent's recommendation against the gold label the same rule
produces from the same facts. The rule is deliberately simple and
auditable — the eval proves the agent applies the decision procedure
correctly end to end (retrieval -> platform check -> decision), not
that the rule itself is sophisticated.

The shared platform components are reusable stubs: the coverage and
eval numbers are synthetic corpus facts, labelled as such everywhere
they are shown. There is no production platform behind this repo.
"""

from __future__ import annotations

# A shared component is reused only when it already covers at least
# this much of the voice deployment and its eval coverage is at least this
# high: reuse without evals is how a client deployment regresses.
REUSE_MIN_COVERAGE_PCT = 80
REUSE_MIN_EVAL_COVERAGE_PCT = 70

# A shared component is extended when it covers at least this much of
# the workflow and extending it costs at most this fraction of
# building bespoke. At most, not strictly less: corpus efforts are
# whole days, so an extend effort exactly three-fifths of bespoke is
# a win, not a tie.
EXTEND_MIN_COVERAGE_PCT = 50
EXTEND_MAX_EFFORT_RATIO = 0.6

# Deployment budget cap: an option above this cost per run is outside
# the budget guardrail, whatever its accuracy.
BUDGET_CAP_COST_PER_RUN_USD = 0.50

OPTIONS = ("reuse", "extend", "build")


def recommend_deployment(facts: dict) -> dict:
    """Apply the decision rule to one capability's facts.

    Returns the recommendation plus the numbers behind it, so the
    reasoning is traceable to corpus facts.
    """
    coverage = facts["shared_coverage_pct"]
    eval_coverage = facts["eval_coverage_pct"]
    extend_days = facts["extend_effort_days"]
    bespoke_days = facts["bespoke_effort_days"]
    if coverage >= REUSE_MIN_COVERAGE_PCT and eval_coverage >= REUSE_MIN_EVAL_COVERAGE_PCT:
        recommendation = "reuse"
        rationale = (
            f"reuse wins: the shared platform component already covers "
            f"{coverage}% of the voice deployment with {eval_coverage}% eval coverage"
        )
    elif coverage >= EXTEND_MIN_COVERAGE_PCT and (
        extend_days <= bespoke_days * EXTEND_MAX_EFFORT_RATIO
    ):
        recommendation = "extend"
        rationale = (
            f"extend wins: the shared component covers {coverage}% of the "
            f"workflow and extending it takes {extend_days}d vs "
            f"{bespoke_days}d bespoke"
        )
    else:
        recommendation = "build"
        if coverage >= EXTEND_MIN_COVERAGE_PCT:
            rationale = (
                f"build wins: the shared component covers {coverage}% of the "
                f"workflow but extending it takes {extend_days}d vs "
                f"{bespoke_days}d bespoke, over the "
                f"{EXTEND_MAX_EFFORT_RATIO:.0%} effort budget"
            )
        else:
            rationale = (
                f"build wins: the shared component covers only {coverage}% "
                f"of the voice deployment, below the {EXTEND_MIN_COVERAGE_PCT}% "
                f"extend threshold"
            )
    return {
        "recommendation": recommendation,
        "shared_coverage_pct": coverage,
        "eval_coverage_pct": eval_coverage,
        "extend_effort_days": extend_days,
        "bespoke_effort_days": bespoke_days,
        "rationale": rationale,
    }


def deployment_options(facts: dict) -> list[dict]:
    """The cost / latency / quality triple for each of the three options.

    Deterministic, from corpus facts only. ``within_budget`` is the
    budget-cap guardrail: an option above the per-run cap is flagged,
    not hidden.
    """
    options = [
        {
            "option": "reuse",
            "label": "Reuse shared component",
            "cost_per_run_usd": facts["shared_cost_per_run_usd"],
            "latency_ms_p95": facts["shared_latency_ms_p95"],
            "accuracy_pct": facts["shared_accuracy_pct"],
        },
        {
            "option": "extend",
            "label": "Extend shared component",
            "cost_per_run_usd": facts["extended_cost_per_run_usd"],
            "latency_ms_p95": facts["extended_latency_ms_p95"],
            "accuracy_pct": facts["extended_accuracy_pct"],
        },
        {
            "option": "build",
            "label": "Build bespoke",
            "cost_per_run_usd": facts["bespoke_cost_per_run_usd"],
            "latency_ms_p95": facts["bespoke_latency_ms_p95"],
            "accuracy_pct": facts["bespoke_accuracy_pct"],
        },
    ]
    for option in options:
        option["within_budget"] = option["cost_per_run_usd"] <= BUDGET_CAP_COST_PER_RUN_USD
    return options
