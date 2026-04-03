"""
Flakiness analyzer for flaky-guard.

A test is flaky if it produces inconsistent results across runs —
passing sometimes and failing (or erroring) at other times.

Scoring model
─────────────
  flakiness_score  = (status_changes / max_possible_changes) * 100

Where:
  status_changes       = number of times the result flipped between pass and non-pass
  max_possible_changes = total_runs - 1  (upper bound: alternates every run)

Additional signals:
  failure_rate   = failed_or_error_runs / total_runs
  pass_rate      = passed_runs / total_runs
  severity       = "critical" | "high" | "medium" | "low" based on score + failure rate
"""

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional

SEVERITY_THRESHOLDS = {
    "critical": 60,
    "high":     35,
    "medium":   15,
    "low":       1,
}


@dataclass
class TestFlakiness:
    test_name:      str
    total_runs:     int
    passed:         int
    failed:         int
    errors:         int
    skipped:        int
    status_changes: int
    flakiness_score: float        # 0–100
    failure_rate:   float         # 0.0–1.0
    severity:       str           # critical / high / medium / low / stable
    is_flaky:       bool
    last_statuses:  List[str] = field(default_factory=list)   # most recent 5
    common_error:   Optional[str] = None


def analyze(test_name: str, history: List[Dict[str, Any]]) -> TestFlakiness:
    """
    Given the full result history for one test (oldest first),
    return a TestFlakiness summary.
    """
    if not history:
        return TestFlakiness(
            test_name=test_name, total_runs=0, passed=0, failed=0,
            errors=0, skipped=0, status_changes=0, flakiness_score=0.0,
            failure_rate=0.0, severity="stable", is_flaky=False,
        )

    statuses = [r["status"] for r in history]
    total = len(statuses)

    passed  = statuses.count("passed")
    failed  = statuses.count("failed")
    errors  = statuses.count("error")
    skipped = statuses.count("skipped")

    # Count transitions between pass and non-pass (ignore skipped in transitions)
    active = [s for s in statuses if s != "skipped"]
    changes = sum(
        1 for i in range(1, len(active))
        if _is_pass(active[i]) != _is_pass(active[i - 1])
    )

    max_changes = max(len(active) - 1, 1)
    score = round((changes / max_changes) * 100, 1)

    failure_rate = (failed + errors) / total if total else 0.0
    is_flaky = changes > 0 and passed > 0 and (failed + errors) > 0

    severity = _severity(score, failure_rate, is_flaky)

    # Most common error message among failures
    error_msgs = [
        r["error_message"] for r in history
        if r["status"] in ("failed", "error") and r.get("error_message")
    ]
    common_error = _most_common(error_msgs)

    return TestFlakiness(
        test_name=test_name,
        total_runs=total,
        passed=passed,
        failed=failed,
        errors=errors,
        skipped=skipped,
        status_changes=changes,
        flakiness_score=score,
        failure_rate=round(failure_rate, 3),
        severity=severity,
        is_flaky=is_flaky,
        last_statuses=statuses[-5:],
        common_error=common_error,
    )


def _is_pass(status: str) -> bool:
    return status == "passed"


def _severity(score: float, failure_rate: float, is_flaky: bool) -> str:
    if not is_flaky:
        return "stable"
    for label, threshold in SEVERITY_THRESHOLDS.items():
        if score >= threshold:
            return label
    return "stable"


def _most_common(items: List[str]) -> Optional[str]:
    if not items:
        return None
    return max(set(items), key=items.count)
