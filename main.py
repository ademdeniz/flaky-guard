#!/usr/bin/env python3
"""
flaky-guard — CLI for detecting and tracking flaky tests.

Usage:
  python main.py ingest results/run1.xml results/run2.xml
  python main.py analyze
  python main.py analyze --min-score 20 --severity high
  python main.py list
  python main.py show "com.example.LoginTest.testLogin"
  python main.py export --output report.json
  python main.py stats
"""

import argparse
import sys

from storage.database import init_db, save_run, save_results, get_all_runs, \
    get_all_test_names, get_test_history, get_run_count, get_result_count
from parser.junit_parser import parse
from analyzer.flakiness import analyze
from reporter.report import print_table, print_detail, export_json

VALID_SEVERITIES = {"critical", "high", "medium", "low"}


# ---------------------------------------------------------------------------
# Commands
# ---------------------------------------------------------------------------

def cmd_ingest(args):
    if not args.files:
        print("Provide one or more JUnit XML files to ingest.")
        sys.exit(1)

    for path in args.files:
        try:
            suite_name, counts, results = parse(path)
        except Exception as e:
            print(f"  [skip] {path} — {e}")
            continue

        run_id = save_run(path, suite_name, counts)
        save_results(run_id, results)

        status_summary = (
            f"✓ {counts['passed']}  "
            f"✗ {counts['failed']}  "
            f"! {counts['errors']}  "
            f"− {counts['skipped']}"
        )
        print(f"  [run {run_id}] {path}  →  {counts['total']} tests  |  {status_summary}")

    print(f"\nDone. Run  python main.py analyze  to detect flaky tests.")


def cmd_analyze(args):
    test_names = get_all_test_names()
    if not test_names:
        print("No test data found. Run  python main.py ingest <file.xml>  first.")
        return

    min_score = args.min_score or 0
    severity_filter = args.severity.lower() if args.severity else None

    results = []
    for name in test_names:
        history = get_test_history(name)
        result = analyze(name, history)
        results.append(result)

    if min_score:
        results = [r for r in results if r.flakiness_score >= min_score]

    if severity_filter:
        results = [r for r in results if r.severity == severity_filter]

    print_table(results, show_stable=args.all)


def cmd_list(args):
    """Alias for analyze — list flaky tests."""
    cmd_analyze(args)


def cmd_show(args):
    name = args.test_name
    history = get_test_history(name)
    if not history:
        print(f"No results found for: {name}")
        sys.exit(1)
    result = analyze(name, history)
    print_detail(result)


def cmd_export(args):
    test_names = get_all_test_names()
    if not test_names:
        print("No test data to export.")
        return

    results = [analyze(n, get_test_history(n)) for n in test_names]
    export_json(results, args.output)


def cmd_stats(args):
    runs = get_all_runs()
    test_names = get_all_test_names()

    total_results = get_result_count()
    all_analyses = [analyze(n, get_test_history(n)) for n in test_names]
    flaky = [r for r in all_analyses if r.is_flaky]

    severity_counts = {}
    for r in flaky:
        severity_counts[r.severity] = severity_counts.get(r.severity, 0) + 1

    print(f"Runs ingested:   {len(runs)}")
    print(f"Unique tests:    {len(test_names)}")
    print(f"Total results:   {total_results}")
    print(f"Flaky tests:     {len(flaky)} / {len(test_names)}")
    if flaky:
        print(f"Avg flakiness:   {sum(r.flakiness_score for r in flaky) / len(flaky):.1f}/100")
        print("\nBy severity:")
        for sev in ("critical", "high", "medium", "low"):
            n = severity_counts.get(sev, 0)
            if n:
                print(f"  {sev:<10} {n}")


# ---------------------------------------------------------------------------
# Parser
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="flaky-guard",
        description="Detect and track flaky tests from JUnit XML reports.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    # ingest
    p_ingest = sub.add_parser("ingest", help="Ingest one or more JUnit XML result files.")
    p_ingest.add_argument("files", nargs="+", metavar="FILE")

    # analyze / list
    for name, help_text in [
        ("analyze", "Analyze stored results and report flaky tests."),
        ("list",    "Alias for analyze."),
    ]:
        p = sub.add_parser(name, help=help_text)
        p.add_argument("--min-score", type=float, default=0, dest="min_score",
                       help="Only show tests with flakiness score >= N (default: 0)")
        p.add_argument("--severity", choices=list(VALID_SEVERITIES), default=None,
                       help="Filter by severity level")
        p.add_argument("--all", action="store_true",
                       help="Include stable (non-flaky) tests")

    # show
    p_show = sub.add_parser("show", help="Show full detail for a specific test.")
    p_show.add_argument("test_name", help="Full test name (classname.testName)")

    # export
    p_export = sub.add_parser("export", help="Export flaky test report to JSON.")
    p_export.add_argument("--output", default="flaky_report.json")

    # stats
    sub.add_parser("stats", help="Show summary statistics.")

    return parser


def main():
    init_db()
    parser = build_parser()
    args = parser.parse_args()

    commands = {
        "ingest":  cmd_ingest,
        "analyze": cmd_analyze,
        "list":    cmd_list,
        "show":    cmd_show,
        "export":  cmd_export,
        "stats":   cmd_stats,
    }
    commands[args.command](args)


if __name__ == "__main__":
    main()
