"""
JUnit XML parser for flaky-guard.

Supports output from:
  - TestNG (via maven-surefire / Gradle)
  - pytest (pytest-junit)
  - Jest (jest-junit)
  - Any standard JUnit XML (<testsuite> / <testsuites> root)
"""

import xml.etree.ElementTree as ET
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional


def parse(path: str) -> Tuple[Optional[str], Dict[str, int], List[Dict[str, Any]]]:
    """
    Parse a JUnit XML file.

    Returns:
        suite_name  — name attribute of the root <testsuite>
        counts      — dict with total/passed/failed/skipped/errors
        results     — list of result dicts ready for storage
    """
    tree = ET.parse(path)
    root = tree.getroot()

    # Handle both <testsuites> (wrapper) and bare <testsuite> roots
    if root.tag == "testsuites":
        suites = list(root.iter("testsuite"))
        suite_name = root.get("name") or (suites[0].get("name") if suites else None)
    elif root.tag == "testsuite":
        suites = [root]
        suite_name = root.get("name")
    else:
        raise ValueError(f"Unexpected root element: <{root.tag}>. Expected <testsuite> or <testsuites>.")

    results: List[Dict[str, Any]] = []
    counts = {"total": 0, "passed": 0, "failed": 0, "skipped": 0, "errors": 0}

    for suite in suites:
        for tc in suite.iter("testcase"):
            name = tc.get("name", "unknown")
            classname = tc.get("classname") or suite.get("name")
            duration = _float(tc.get("time"))

            failure = tc.find("failure")
            error = tc.find("error")
            skipped = tc.find("skipped")

            if skipped is not None:
                status = "skipped"
                error_message = skipped.get("message") or skipped.text or None
                error_type = None
                counts["skipped"] += 1
            elif failure is not None:
                status = "failed"
                error_message = failure.get("message") or failure.text or None
                error_type = failure.get("type")
                counts["failed"] += 1
            elif error is not None:
                status = "error"
                error_message = error.get("message") or error.text or None
                error_type = error.get("type")
                counts["errors"] += 1
            else:
                status = "passed"
                error_message = None
                error_type = None
                counts["passed"] += 1

            counts["total"] += 1

            results.append(
                {
                    "test_name": f"{classname}.{name}" if classname else name,
                    "classname": classname,
                    "status": status,
                    "duration_sec": duration,
                    "error_message": _truncate(error_message, 500),
                    "error_type": error_type,
                }
            )

    return suite_name, counts, results


def _float(val: Optional[str]) -> Optional[float]:
    try:
        return float(val) if val is not None else None
    except ValueError:
        return None


def _truncate(text: Optional[str], max_len: int) -> Optional[str]:
    if text is None:
        return None
    text = text.strip()
    return text[:max_len] + "…" if len(text) > max_len else text
