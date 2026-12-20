"""Verify data facts, prompt parity, PDF pages, links and repository hygiene.

Run from the repository root:

    python scripts/verify_submission.py

Exit code 0 means every check passed. The script reads the committed data and
write-up; it does not modify anything.
"""

# ruff: noqa: E402

from __future__ import annotations

import csv
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pypdf import PdfReader

from geofraud.report import build_analysis
from geofraud.signals import (
    card_testing_alerts,
    rule_a_results,
    rule_b_results,
    shared_devices,
    shared_ips,
)

EXPECTED_PAGES = 3
PROMPT_WORD_LIMIT = 300
EXPECTED_PROMPT_WORDS = 257
EXPECTED_COUNTS = "12 fraud, 7 legit, 2 can't tell"

TEXT_SUFFIXES = {
    ".md",
    ".py",
    ".txt",
    ".sql",
    ".toml",
    ".csv",
    ".svg",
    ".css",
    ".yml",
    ".yaml",
    ".json",
}
SKIP_DIRS = {
    ".git",
    "__pycache__",
    ".pytest_cache",
    ".ruff_cache",
    ".venv",
    "venv",
    "htmlcov",
}
OLD_MARKERS = (
    "GeoComply_Intern",
    "study_guide",
    "interview_prep",
    "previous submission",
    "debate",
)
OLD_URL_RE = re.compile(r"geocomply-data-analyst-intern(?!-case-study)")
SECRET_RES = (
    re.compile(r"ghp_[A-Za-z0-9]{20,}"),
    re.compile(r"github_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"sk-[A-Za-z0-9]{16,}"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    re.compile(r"(?i)(api[_-]?key|password|secret)\s*[:=]\s*['\"][^'\"]{6,}"),
)
LINK_RE = re.compile(r"\]\(([^)]+)\)")
REQUIRED_FILES = (
    "README.md",
    "data/transactions.csv",
    "data/customers.csv",
    "data/rules.csv",
    "data/ip_intel.csv",
    "data/location_reference.csv",
    "data/README.md",
    "demo_data/transactions.csv",
    "demo_data/README.md",
    "geofraud/__main__.py",
    "geofraud/quality.py",
    "geofraud/geo.py",
    "geofraud/signals.py",
    "geofraud/metrics.py",
    "geofraud/report.py",
    "sql/shared_devices.sql",
    "tests/test_quality.py",
    "outputs/part1_transaction_evidence.csv",
    "outputs/part1_quality_issues.csv",
    "outputs/part2_rule_metrics.csv",
    "writeup/SOLUTION.md",
    "writeup/SOLUTION.pdf",
    "writeup/APPENDIX_VERDICTS.md",
    "writeup/AGENT_FLOW.svg",
    "writeup/system_prompt.txt",
    "writeup/writeup.css",
    "docs/DECISIONS.md",
    "scripts/render_writeup.py",
    "pyproject.toml",
    "requirements.txt",
    "requirements-dev.txt",
    ".gitignore",
)


class Checker:
    def __init__(self) -> None:
        self.failures: list[str] = []

    def check(self, condition: bool, message: str) -> None:
        print(f"{'PASS' if condition else 'FAIL'}  {message}")
        if not condition:
            self.failures.append(message)


def _close(value: float | None, expected: float, tolerance: float = 0.1) -> bool:
    return value is not None and abs(value - expected) <= tolerance


def prompt_block(markdown_text: str) -> str:
    fence = "```text\n"
    start = markdown_text.index(fence) + len(fence)
    end = markdown_text.index("\n```", start)
    return markdown_text[start:end].strip()


def check_data(checker: Checker) -> None:
    analysis = build_analysis()
    checker.check(len(analysis.transactions) == 21, "data/ has 21 transactions")

    codes = {(issue.transaction_id, issue.code) for issue in analysis.quality_issues}
    checker.check(
        codes == {(7, "invalid_latitude"), (9, "invalid_ipv4")},
        "exactly two hard data errors: #7 latitude, #9 IPv4",
    )

    rule_a = {
        item.transaction_id: item.flagged
        for item in rule_a_results(
            analysis.transactions, analysis.ip_intel, analysis.locations
        )
    }
    flagged_a = {key for key, value in rule_a.items() if value is True}
    not_evaluable = {key for key, value in rule_a.items() if value is None}
    checker.check(flagged_a == {2, 3, 4, 10, 13, 15}, "Rule A flags {2,3,4,10,13,15}")
    checker.check(not_evaluable == {6, 7, 9}, "Rule A not evaluable {6,7,9}")

    day = {
        item.transaction_id
        for item in rule_b_results(analysis.transactions, baseline="day")
        if item.flagged
    }
    strict = {
        item.transaction_id
        for item in rule_b_results(analysis.transactions, baseline="transaction")
        if item.flagged
    }
    checker.check(day == {20}, "Rule B day baseline flags only #20")
    checker.check(strict == set(), "Rule B strict baseline flags none")

    travel = {item.transaction_id: item for item in analysis.travel}
    speed_flags = {
        key for key, item in travel.items() if item.exceeds_plausible_speed is True
    }
    checker.check(speed_flags == {3, 9, 21}, "speed flags {3,9,21}")
    checker.check(_close(travel[3].speed_kmh, 1524.13), "#3 speed 1,524 km/h")
    checker.check(_close(travel[9].speed_kmh, 1091.34), "#9 speed 1,091 km/h")
    checker.check(_close(travel[21].speed_kmh, 1168.89), "#21 speed 1,169 km/h")
    checker.check(
        travel[7].status == "invalid_current_coordinates"
        and travel[8].status == "invalid_previous_coordinates",
        "#7/#8 have no speed",
    )

    devices = shared_devices(analysis.transactions)
    checker.check(
        len(devices) == 1
        and devices[0].value == "A8:20:66:58:8D:41"
        and devices[0].customers == ("Lan", "Thao")
        and devices[0].transaction_ids == (2, 8, 17, 18, 19, 20),
        "shared device A8: 2 customers, 6 transactions",
    )
    ips = shared_ips(analysis.transactions)
    checker.check(
        len(ips) == 1
        and ips[0].value == "173.166.164.121"
        and ips[0].transaction_ids == (4, 15),
        "shared IP 173.166.164.121: #4 and #15",
    )

    alerts = card_testing_alerts(analysis.transactions)
    checker.check(
        len(alerts) == 1
        and alerts[0].small_transaction_ids == (17, 18, 19)
        and alerts[0].big_transaction_id == 20,
        "card-testing burst #17-19 -> #20",
    )

    metrics = {item.rule: item for item in analysis.metrics}
    checker.check(
        _close(metrics["A"].precision, 0.10, 0.0001)
        and _close(metrics["A"].recall, 0.75, 0.0001)
        and _close(metrics["A"].review_days_needed, 5.0, 0.001),
        "Rule A: precision 10%, recall 75%, 5.0 review-days",
    )
    checker.check(
        _close(metrics["B"].precision, 0.36, 0.0001)
        and _close(metrics["B"].recall, 0.45, 0.0001)
        and _close(metrics["B"].review_days_needed, 0.8333, 0.001),
        "Rule B: precision 36%, recall 45%, 0.83 review-days",
    )

    sql_rows = analysis.sql_rows
    checker.check(
        len(sql_rows) == 1
        and sql_rows[0]["device_id"] == "A8:20:66:58:8D:41"
        and sql_rows[0]["transaction_count"] == 6,
        "SQL runner returns A8 with 6 transactions",
    )


def check_demo(checker: Checker) -> None:
    demo = build_analysis(ROOT / "demo_data")
    checker.check(len(demo.transactions) == 22, "demo_data has 22 transactions")
    devices = shared_devices(demo.transactions)
    checker.check(
        len(devices) == 1 and devices[0].transaction_ids == (2, 8, 17, 18, 19, 20, 22),
        "demo: A8 has 7 transactions across 2 customers",
    )
    ips = {item.value: item for item in shared_ips(demo.transactions)}
    checker.check(
        "156.33.242.12" in ips and ips["156.33.242.12"].transaction_ids == (20, 22),
        "demo: 156.33.242.12 shared by #20 and #22",
    )
    travel = {item.transaction_id: item for item in demo.travel}
    checker.check(_close(travel[9].speed_kmh, 1095.47), "demo: #9 speed 1,095 km/h")
    checker.check(
        travel[9].previous_transaction_id == 22,
        "demo: #9 follows #22, not #8",
    )
    rule_a = {
        item.transaction_id: item.flagged
        for item in rule_a_results(demo.transactions, demo.ip_intel, demo.locations)
    }
    checker.check(
        {key for key, value in rule_a.items() if value is True}
        == {2, 3, 4, 10, 13, 15},
        "demo: Rule A flags unchanged",
    )
    day = {
        item.transaction_id
        for item in rule_b_results(demo.transactions, baseline="day")
        if item.flagged
    }
    checker.check(day == {20}, "demo: Rule B day still flags only #20")
    checker.check(
        {(issue.transaction_id, issue.code) for issue in demo.quality_issues}
        == {(7, "invalid_latitude"), (9, "invalid_ipv4")},
        "demo: two data errors unchanged",
    )


def check_prompt_and_pdf(checker: Checker) -> None:
    solution = (ROOT / "writeup" / "SOLUTION.md").read_text(encoding="utf-8")
    prompt = (ROOT / "writeup" / "system_prompt.txt").read_text(encoding="utf-8")
    block = prompt_block(solution)
    words = len(block.split())
    checker.check(
        block == prompt.strip(),
        "SOLUTION.md prompt block matches system_prompt.txt",
    )
    checker.check(
        words == EXPECTED_PROMPT_WORDS,
        f"system prompt is {EXPECTED_PROMPT_WORDS} words (found {words})",
    )
    checker.check(words <= PROMPT_WORD_LIMIT, "system prompt <= 300 words")
    checker.check("257 words" in solution, "write-up heading states 257 words")

    reader = PdfReader(str(ROOT / "writeup" / "SOLUTION.pdf"))
    pages = len(reader.pages)
    checker.check(pages == EXPECTED_PAGES, f"SOLUTION.pdf has 3 pages (found {pages})")
    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    compact = re.sub(r"\s+", "", text)
    for phrase in (
        EXPECTED_COUNTS,
        "09:50 EDT",
        "A8:20:66:58:8D:41",
        "257 words",
        "AI-use note",
        "requires_human_approval",
        "Deploy B only",
    ):
        checker.check(
            re.sub(r"\s+", "", phrase) in compact,
            f"PDF contains {phrase!r}",
        )

    appendix = (ROOT / "writeup" / "APPENDIX_VERDICTS.md").read_text(encoding="utf-8")
    checker.check(EXPECTED_COUNTS in appendix, "appendix states the verdict counts")
    checker.check(
        appendix.count("| **") >= 21,
        "appendix verdict table has 21 verdict rows",
    )
    checker.check(
        "A4. Audit of the AI summary" in appendix,
        "appendix has AI-summary audit",
    )


def check_readme_and_links(checker: Checker) -> None:
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for phrase in (
        "https://github.com/LePhuQuy05/geocomply-data-analyst-intern-case-study",
        EXPECTED_COUNTS,
        "72 tests",
        "96%",
        "257",
        "DeepSeek via DSH",
        "Deploy B only",
        "A8:20:66:58:8D:41",
        "--data-dir demo_data",
        "docs/DECISIONS.md",
    ):
        checker.check(phrase in readme, f"README contains {phrase!r}")

    for doc_name in (
        "README.md",
        "writeup/SOLUTION.md",
        "writeup/APPENDIX_VERDICTS.md",
        "docs/DECISIONS.md",
    ):
        doc = ROOT / doc_name
        text = doc.read_text(encoding="utf-8")
        for target in LINK_RE.findall(text):
            if target.startswith(("http://", "https://", "#", "mailto:")):
                continue
            path = (doc.parent / target.split("#")[0]).resolve()
            checker.check(path.exists(), f"{doc_name} link {target!r} exists")


def check_outputs(checker: Checker) -> None:
    with (ROOT / "outputs" / "part1_transaction_evidence.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        rows = list(csv.DictReader(handle))
    checker.check(len(rows) == 21, "outputs/part1_transaction_evidence.csv has 21 rows")
    with (ROOT / "outputs" / "part1_quality_issues.csv").open(
        encoding="utf-8", newline=""
    ) as handle:
        issues = list(csv.DictReader(handle))
    checker.check(len(issues) == 2, "outputs/part1_quality_issues.csv has 2 rows")


def check_hygiene(checker: Checker) -> None:
    for name in ("study_guide", "interview_prep", "research"):
        checker.check(not (ROOT / name).exists(), f"no {name}/ directory")
    checker.check(
        not any(
            path.name.startswith("DA Intern_Assignment")
            for path in ROOT.rglob("*")
            if path.is_file()
        ),
        "no assignment PDF in the repository",
    )

    marker_hits: list[str] = []
    secret_hits: list[str] = []
    url_hits: list[str] = []
    self_path = Path(__file__).resolve()
    for path in ROOT.rglob("*"):
        if not path.is_file() or any(part in SKIP_DIRS for part in path.parts):
            continue
        if path.resolve() == self_path:
            continue
        if path.suffix.lower() not in TEXT_SUFFIXES and path.name != ".gitignore":
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        relative = path.relative_to(ROOT).as_posix()
        for marker in OLD_MARKERS:
            if marker.lower() in text.lower():
                marker_hits.append(f"{relative}: {marker}")
        if OLD_URL_RE.search(text):
            url_hits.append(relative)
        for pattern in SECRET_RES:
            if pattern.search(text):
                secret_hits.append(f"{relative}: {pattern.pattern}")
    checker.check(not marker_hits, f"no old-repo/study markers ({marker_hits})")
    checker.check(not url_hits, f"no old repository URL ({url_hits})")
    checker.check(not secret_hits, f"no secret-like strings ({secret_hits})")

    for name in REQUIRED_FILES:
        checker.check((ROOT / name).exists(), f"required file {name} exists")


def main() -> int:
    checker = Checker()
    check_data(checker)
    check_demo(checker)
    check_prompt_and_pdf(checker)
    check_readme_and_links(checker)
    check_outputs(checker)
    check_hygiene(checker)
    print()
    if checker.failures:
        print(f"{len(checker.failures)} check(s) failed.")
        return 1
    print("All checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
