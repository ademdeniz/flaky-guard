"""
Terminal and JSON reporter for flaky-guard.
"""

import json
from typing import List
from analyzer.flakiness import TestFlakiness

SEVERITY_ICON = {
    "critical": "🔴",
    "high":     "🟠",
    "medium":   "🟡",
    "low":      "🔵",
    "stable":   "🟢",
}

STATUS_ICON = {
    "passed":  "✓",
    "failed":  "✗",
    "error":   "!",
    "skipped": "−",
}


def print_table(results: List[TestFlakiness], show_stable: bool = False) -> None:
    rows = [r for r in results if r.is_flaky or show_stable]
    if not rows:
        print("No flaky tests detected.")
        return

    rows.sort(key=lambda r: r.flakiness_score, reverse=True)

    col = {"severity": 10, "score": 7, "changes": 9, "runs": 6,
           "fail_rate": 10, "name": 60}

    header = (
        f"{'Severity':<{col['severity']}} "
        f"{'Score':>{col['score']}} "
        f"{'Flips':>{col['changes']}} "
        f"{'Runs':>{col['runs']}} "
        f"{'Fail%':>{col['fail_rate']}} "
        f"{'Test':<{col['name']}}"
    )
    print(header)
    print("─" * len(header))

    for r in rows:
        icon = SEVERITY_ICON.get(r.severity, "?")
        severity_str = f"{icon} {r.severity}"
        fail_pct = f"{r.failure_rate * 100:.0f}%"
        recent = "".join(STATUS_ICON.get(s, "?") for s in r.last_statuses)
        name = r.test_name
        if len(name) > col["name"] - 10:
            name = "…" + name[-(col["name"] - 11):]

        print(
            f"{severity_str:<{col['severity']}} "
            f"{r.flakiness_score:>{col['score']}.1f} "
            f"{r.status_changes:>{col['changes']}} "
            f"{r.total_runs:>{col['runs']}} "
            f"{fail_pct:>{col['fail_rate']}} "
            f"{name}  [{recent}]"
        )

    print(f"\n{len(rows)} flaky test(s) found.")


def print_detail(result: TestFlakiness) -> None:
    icon = SEVERITY_ICON.get(result.severity, "?")
    recent = " → ".join(result.last_statuses)
    print(f"""
Test:        {result.test_name}
Severity:    {icon} {result.severity.upper()}
Score:       {result.flakiness_score}/100
Runs:        {result.total_runs}  (✓ {result.passed}  ✗ {result.failed}  ! {result.errors}  − {result.skipped})
Fail rate:   {result.failure_rate * 100:.0f}%
Flips:       {result.status_changes}
Recent:      {recent}""")
    if result.common_error:
        print(f"Common err:  {result.common_error[:200]}")


def export_json(results: List[TestFlakiness], path: str) -> None:
    data = []
    for r in results:
        if not r.is_flaky:
            continue
        data.append({
            "test_name":      r.test_name,
            "severity":       r.severity,
            "flakiness_score": r.flakiness_score,
            "status_changes": r.status_changes,
            "total_runs":     r.total_runs,
            "passed":         r.passed,
            "failed":         r.failed,
            "errors":         r.errors,
            "failure_rate":   r.failure_rate,
            "last_statuses":  r.last_statuses,
            "common_error":   r.common_error,
        })
    data.sort(key=lambda x: x["flakiness_score"], reverse=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    print(f"Exported {len(data)} flaky test(s) to {path}")
