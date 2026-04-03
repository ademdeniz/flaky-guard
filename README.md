# flaky-guard

> A CLI tool that ingests JUnit XML test results, tracks outcomes over time, and surfaces flaky tests with a scored severity rating — so you know which tests to fix first.

![Python](https://img.shields.io/badge/Python-3.9+-blue?logo=python)
![SQLite](https://img.shields.io/badge/Storage-SQLite-lightgrey?logo=sqlite)
![Zero dependencies](https://img.shields.io/badge/dependencies-zero-brightgreen)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

---

## The Problem

Flaky tests are one of the most expensive problems in CI. A test that sometimes passes and sometimes fails erodes trust in the entire suite — engineers start ignoring red builds, reruns become routine, and real regressions hide in the noise.

Most teams know they have flaky tests. Few can tell you *which ones*, *how flaky*, or *what to fix first*.

flaky-guard closes that gap.

---

## How It Works

```
JUnit XML reports  →  ingest  →  SQLite  →  analyze  →  ranked flakiness report
      (any CI)                   (local)                   severity + score + trend
```

1. **Ingest** any JUnit XML output — TestNG, pytest, Jest, or standard Surefire/Gradle reports
2. **Store** every test result across runs in a local SQLite database
3. **Analyze** each test's history: detect status flips, calculate a flakiness score, assign severity
4. **Report** a ranked list with scores, flip counts, recent result trends, and common error messages

---

## Flakiness Score

A test's score (0–100) is based on how often it flips between passing and failing:

```
score = (status_changes / max_possible_changes) × 100
```

| Score | Severity | Meaning |
|---|---|---|
| ≥ 60 | 🔴 critical | Flips constantly — broken for the team right now |
| ≥ 35 | 🟠 high     | Fails frequently — needs attention soon |
| ≥ 15 | 🟡 medium   | Occasionally flaky — monitor and schedule fix |
| ≥  1 | 🔵 low      | Rarely flaky — low priority |
| 0    | 🟢 stable   | Consistent result across all runs |

---

## Demo

```bash
$ python main.py ingest samples/run_*.xml

  [run 1] samples/run_1.xml  →  4 tests  |  ✓ 3  ✗ 1  ! 0  − 0
  [run 2] samples/run_2.xml  →  4 tests  |  ✓ 3  ✗ 0  ! 1  − 0
  [run 3] samples/run_3.xml  →  4 tests  |  ✓ 2  ✗ 2  ! 0  − 0
  [run 4] samples/run_4.xml  →  4 tests  |  ✓ 4  ✗ 0  ! 0  − 0

$ python main.py analyze

Severity     Score     Flips   Runs      Fail% Test
────────────────────────────────────────────────────────────────────────────
🔴 critical   100.0         3      4        50% LoginTests.testSessionTimeout          [✗✓✗✓]
🔴 critical    66.7         2      4        25% LoginTests.testLoginWithInvalidPassword [✓✓✗✓]
🔴 critical    66.7         2      4        25% LoginTests.testLogout                  [✓!✓✓]

3 flaky test(s) found.

$ python main.py show "com.example.LoginTests.testSessionTimeout"

Test:        com.example.LoginTests.testSessionTimeout
Severity:    🔴 CRITICAL
Score:       100.0/100
Runs:        4  (✓ 2  ✗ 2  ! 0  − 0)
Fail rate:   50%
Flips:       3
Recent:      failed → passed → failed → passed
Common err:  Unable to locate element: #session-banner
```

---

## Getting Started

### Requirements

- Python 3.9+
- No third-party packages — standard library only

### Install

```bash
git clone https://github.com/ademdeniz/flaky-guard.git
cd flaky-guard
```

### Usage

```bash
# Ingest one or more JUnit XML result files
python main.py ingest path/to/results.xml

# Ingest multiple files (e.g. from a CI artifact folder)
python main.py ingest results/run_*.xml

# Show all flaky tests ranked by score
python main.py analyze

# Filter by minimum score or severity
python main.py analyze --min-score 30
python main.py analyze --severity critical

# Show full detail for a specific test
python main.py show "com.example.SomeTest.testMethod"

# Export flaky test report to JSON
python main.py export --output flaky_report.json

# Summary statistics
python main.py stats
```

---

## Project Structure

```
flaky-guard/
├── main.py                  # CLI entry point
├── parser/
│   └── junit_parser.py      # JUnit XML parser (TestNG, pytest, Jest)
├── storage/
│   └── database.py          # SQLite persistence layer
├── analyzer/
│   └── flakiness.py         # Flakiness scoring algorithm
├── reporter/
│   └── report.py            # Terminal table + JSON export
├── samples/
│   ├── run_1.xml            # Sample test results for demo/testing
│   ├── run_2.xml
│   ├── run_3.xml
│   └── run_4.xml
└── README.md
```

---

## CI Integration

Point flaky-guard at your test result artifacts after each CI run:

```yaml
# GitHub Actions example
- name: Ingest test results
  run: python flaky-guard/main.py ingest build/test-results/**/*.xml

- name: Report flaky tests
  run: python flaky-guard/main.py analyze --min-score 20
```

Works with any framework that outputs JUnit XML: **TestNG**, **pytest**, **Jest**, **Mocha**, **Gradle/Surefire**, and more.

---

## What's Next

- [ ] HTML report with trend charts per test
- [ ] `--since N` flag to limit analysis to the last N runs
- [ ] Claude AI integration: automatic root cause categorization (timing issue / selector issue / environment issue)
- [ ] GitHub Actions summary output

---

## Author

**Adem Garic** — SDET / QA Engineer
4+ years in mobile and web test automation (Appium, Selenium, Playwright, Jenkins, BrowserStack)
[LinkedIn](https://linkedin.com/in/adem-garic-sdet-qa) · [GitHub](https://github.com/ademdeniz)
