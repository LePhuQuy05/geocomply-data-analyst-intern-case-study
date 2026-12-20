# GeoComply Data Analyst Intern — GeoTech Account Takeover case study

**Candidate:** Le Phu Quy · **Submission date:** 20 December 2026 · **Public repository:** https://github.com/LePhuQuy05/geocomply-data-analyst-intern-case-study

This repository is my response to the GeoComply Data Analyst Intern take-home, "Intern Case Study — Account Takeover at GeoTech". The data is fictional and used for recruiting. It contains the case tables, tested Python code for Parts 1 and 2, the required SQL query, the three-page write-up and agent flow diagram, the full verdict appendix, the system prompt and a short decision record. Everything runs offline on Python 3.11+; there are no API keys.

## Read this first

- [writeup/SOLUTION.pdf](writeup/SOLUTION.pdf) — the three-page write-up. [writeup/SOLUTION.md](writeup/SOLUTION.md) is the canonical Markdown source.
- [writeup/APPENDIX_VERDICTS.md](writeup/APPENDIX_VERDICTS.md) — all 21 verdicts, data-quality notes, ranked links and the sentence-by-sentence audit of the AI summary.
- [writeup/AGENT_FLOW.svg](writeup/AGENT_FLOW.svg) and [writeup/system_prompt.txt](writeup/system_prompt.txt) — the agent flow and the 257-word system prompt.
- [docs/DECISIONS.md](docs/DECISIONS.md) — eight choices and the alternatives I rejected.
- [data/README.md](data/README.md) — provenance and reconstruction notes for the tables and reference snapshots.

## Quick start

Requirements: Python 3.11+ (tested on Python 3.14). The analysis uses the standard library; on Windows, `zoneinfo` needs the IANA `tzdata` package, which is declared in `requirements.txt`. No API keys, network access or downloads are needed at runtime.

```bash
python -m pip install -r requirements.txt

python -m geofraud                      # deterministic evidence report
python -m geofraud --output-dir outputs # rewrite the CSV evidence tables
python -m geofraud --sql                # shared-device SQL result
python -m pytest -q                     # 72 tests
```

Developer tools (tests, coverage, lint, PDF render/verify) are in `requirements-dev.txt`:

```bash
python -m pip install -r requirements-dev.txt
python -m pytest --cov=geofraud --cov-report=term-missing   # 96% line coverage
python -m ruff check geofraud tests scripts
python -m ruff format --check geofraud tests scripts
python scripts/verify_submission.py   # facts, prompt parity, PDF pages, links, hygiene
python scripts/render_writeup.py      # re-render SOLUTION.pdf (needs Edge or Chrome)
```

`scripts/verify_submission.py` is the quickest way to check the claims in this README: it re-runs the data facts, checks that the prompt block in the write-up matches `writeup/system_prompt.txt`, confirms the PDF has 3 pages, checks the relative links, confirms the only PDF is the write-up and scans for secret-like strings.

### Run it on a new transaction

The interview adds a new transaction or fact and asks you to run the code. `demo_data/` is `data/` plus one row for that test:

```text
22,Thao,2020-09-19 20:45,9000000,Apple,38.897300,-77.037500,156.33.242.12,A8:20:66:58:8D:41
```

```bash
python -m geofraud --data-dir demo_data
```

With row #22:

- A8 has **7 transactions across 2 customers** (adds #22).
- #9's implied speed becomes **1,095 km/h**, because its previous transaction is now #22 at 20:45 instead of #8 at 20:42.
- `156.33.242.12` becomes a **shared IP** between Lan (#20) and Thao (#22).
- Rule A flags stay {2, 3, 4, 10, 13, 15}; Rule B's day baseline still flags only #20; the two data errors stay #7 and #9; card testing stays #17–19 → #20.
- #22 itself is Rule A clear (US IP and US GPS), not a Rule B flag, and its implied speed from #8 is 0.23 km/h.

To use your own copy, run `cp -r data my_data`, append a row to `my_data/transactions.csv`, and run `python -m geofraud --data-dir my_data`. If a new IP or coordinate is not in the snapshots, Rule A is reported as `not_evaluable`; add it to `ip_intel.csv` and `location_reference.csv` to evaluate country. New facts that are not columns, such as "A8 is a family tablet", need human judgement; the code does not pretend to encode them.

### What the code produces

`python -m geofraud` reports, from the source CSVs:

- **Data quality:** exactly two hard failures: #7 latitude `-92.253425` and #9 IP `156.33.341.9`. Invalid values are flagged, never repaired.
- **Travel:** haversine distance, elapsed hours and implied speed from each customer's previous transaction. With a 900 km/h plausible-travel ceiling, #3 (1,524 km/h), #9 (1,091 km/h) and #21 (1,169 km/h) exceed it. #9 and #21 follow fraud-suspicious locations and are not standalone evidence; #21 is Lan's legitimate coffee after the #20 fraud. #7 and #8 have no speed because #7's latitude is invalid.
- **Rule A:** IP country vs GPS country flags #2, #3, #4, #10, #13 and #15; #6, #7 and #9 are not evaluable (ocean/invalid coordinates or invalid IP). #3's IP is CloudFront anycast and its country varies by database, so I do not rely on that flag; the report prints a data-driven anycast caveat.
- **Rule B:** with history before the current calendar day, only #20 is flagged; with the strict point-in-time baseline, none are flagged (the card-testing rows warm A8 before #20); a "not usual device and first seen within 24h" definition also flags only #20, and literal per-row first use flags none.
- **Shared devices (SQL and Python):** `A8:20:66:58:8D:41` is used by **2 customers and 6 transactions** (#2, #8, #17, #18, #19, #20). No other device crosses customers.
- **Shared IP:** only `173.166.164.121` (#4 and #15), a medium, unresolved link (the VPN is unverified).
- **Card-testing diagnostic:** Lan/A8, small #17–19 → big #20 within 30 minutes.
- **New signal implemented:** `shared_devices()` and `cross_account_device_flags()` flag a device seen on two or more distinct customers; `card_testing_alerts()` is a complementary diagnostic grouped by `(customer, device)`.
- **Part 2 metrics:** Rule A — 1,500 flags/day, 150 TP, 1,350 FP, 50 FN, precision 10%, recall 75%, 5.0 review-days; Rule B — 250 flags/day, 90 TP, 160 FP, 110 FN, precision 36%, recall 45%, 0.83 review-days. The write-up chooses **Deploy B only** as a human-review queue, with A in shadow mode.

`outputs/` holds the generated evidence tables; `python -m geofraud --output-dir outputs` regenerates them.

### SQL query

[sql/shared_devices.sql](sql/shared_devices.sql) lists devices used by more than one customer, with customer and transaction counts and IDs. `python -m geofraud --sql` loads `data/transactions.csv` into an in-memory SQLite table `transactions(transaction_id, customer, device_id)` and runs the file. To run it yourself, load the CSV into a SQLite table named `transactions` with those columns and execute the `.sql` file. Expected output:

```text
A8:20:66:58:8D:41 | customers=Thao,Lan (2) | transactions=2,8,17,18,19,20 (6)
```

## Key findings

- **Overall:** **12 fraud, 7 legit, 2 can't tell** (#9 ?65, #15 ?30). On F/L rows the number is confidence in the verdict; on ? rows it is P(fraud).
- **Thao:** 8 fraud (#2–#8, #10), 1 legit (#1), 1 can't tell (#9, invalid IP and mixed non-IP evidence). Her account was taken over; #2 and #8 are joined to Lan through A8.
- **Lan:** #17–20 are fraud. #17–19 are card testing and #20 is the Apple cash-out on A8, even though she disputed only #20. #16 and #21 are legit; #21's 1,169 km/h flag is an artefact of #20's fraudulent location.
- **Minh:** #11–14 are legit; #15 is can't tell (lean legit). Rule A's #13/#15 flags look like false positives from travel and a claimed VPN, but #15's exact-IP tie to Thao #4 is unresolved.
- **Links:** Thao and Lan are strongly linked through A8 (six transactions, two accounts, overlapping 19 Sep window) and the DC/IP cluster. Minh is linked only through the unresolved exact IP shared with Thao #4; that fits a VPN/NAT/proxy.
- **Freeze:** the bank was right to flag and verify Minh; a freeze on Rule A alone was not justified — a hold and step-up were proportionate. If the VPN is confirmed, the freeze was an avoidable false positive; if the US IP ties to the A8 group, re-open #15.
- **Rule choice:** **Deploy B only** as a human-review queue; keep A in shadow mode. If "flag" means auto-decline, deploy neither. B fits 300 reviews/day with 50 slots spare; A would need 5.0 review-days.
- **New signal:** cross-account device reuse; A8 flags #2, #8, #17–20 and adds #8 and #17–19 that neither rule catches.
- **AI summary:** the verdict on #20 is right on corrected evidence (96%), but the reasoning is wrong on local time (09:50 EDT, not 8:50 PM), IP (`.242.12`, not `.242.9`), device history (A8 was seen on six transactions/two accounts), the "known VPN" claim, "unusual hour" and "chargeback history". The recommended account closure is harmful; use a human-approved hold/suspend of A8 and the 4.8M charge instead.

Full reasoning and caveats are in the write-up and appendix.

## Requirements map

| Assignment requirement | Where it is answered |
|---|---|
| README explaining how to run the code | This README |
| Part 1.1: verdict, confidence and strongest evidence for each transaction; data errors vs fraud signals; whether errors change the verdict | [writeup/SOLUTION.md](writeup/SOLUTION.md) §1.1; full 21-row table and notes in [writeup/APPENDIX_VERDICTS.md](writeup/APPENDIX_VERDICTS.md) A1–A2 |
| Part 1.2: are the cases related; rank links strong/weak; was the bank right to freeze Minh | §1.2; Appendix A3 |
| Part 1.3: Python flags invalid values and computes distance/speed from the previous transaction; one SQL query for devices used by more than one customer | `geofraud/quality.py`, `geofraud/geo.py`, [sql/shared_devices.sql](sql/shared_devices.sql), `geofraud/queries.py`, `outputs/`, §1.3 |
| Part 2.1: choose A, B, both or neither with 300 reviews/day; precision and recall; missing information; why customer reports mislead | §2.1; `geofraud/metrics.py`; [outputs/part2_rule_metrics.csv](outputs/part2_rule_metrics.csv); `data/rules.csv` |
| Part 2.2: one new signal neither rule catches, implemented as a Python function; false positives; ring adaptation | §2.2; [geofraud/signals.py](geofraud/signals.py) (`shared_devices`, `cross_account_device_flags`, `card_testing_alerts`); `tests/test_signals.py` |
| Part 3.1: sentence-by-sentence review; is the verdict right? is the reasoning right? what evidence is missing? | §3.1; full audit in Appendix A4 |
| Part 3.2: better flow, step by step, with tools, self-checks and human stops; diagram | §3.2; [writeup/AGENT_FLOW.svg](writeup/AGENT_FLOW.svg) |
| Part 3.3: up to 5 tools (name, input, returns, mistake prevented); why no agent maths | §3.3 |
| Part 3.4: grounding check; what it flags in the summary; what it still misses | §3.4; Appendix A4–A5 |
| Part 3.5: system prompt ≤300 words with output format, never-do list and human handoff | §3.5; [writeup/system_prompt.txt](writeup/system_prompt.txt) (257 words, identical block) |
| Part 3.6: 3 test cases (at least one can't tell) and 2 measures | §3.6; Appendix A5 |
| Write-up ≤3 pages with agent flow diagram; Part 1 verdict table may be an appendix | [writeup/SOLUTION.pdf](writeup/SOLUTION.pdf) (3 pages), [writeup/SOLUTION.md](writeup/SOLUTION.md), [writeup/AGENT_FLOW.svg](writeup/AGENT_FLOW.svg), [writeup/APPENDIX_VERDICTS.md](writeup/APPENDIX_VERDICTS.md) |
| Code for Parts 1 and 2, with at least one unit test for data-quality checks | `geofraud/`, [tests/test_quality.py](tests/test_quality.py); 72 tests, 96% coverage |
| No API keys or other secrets | `.gitignore`; hygiene scan in [scripts/verify_submission.py](scripts/verify_submission.py); no secrets committed |
| Commit as you work | 11 commits dated 20 December 2026; see `git log` |
| State assumptions | Assumptions in the write-up; README below; Appendix A5 |
| One short paragraph on AI use, including a disagreement | §AI-use in the write-up; README AI-use note |
| Public GitHub repository | https://github.com/LePhuQuy05/geocomply-data-analyst-intern-case-study |

## Repository map

```text
.
├── README.md
├── data/                      # 21 transactions, 3 customers, rules, IP/location snapshots, provenance
├── demo_data/                 # data/ + row #22 for the live new-transaction test
├── geofraud/                  # loaders, quality, geo, signals, metrics, SQL runner, report, CLI
├── sql/shared_devices.sql     # required shared-device query
├── tests/                     # 72 tests, 96% line coverage
├── outputs/                   # seven generated CSV evidence tables
├── writeup/
│   ├── SOLUTION.md            # canonical 3-page write-up
│   ├── SOLUTION.pdf           # rendered 3-page PDF
│   ├── APPENDIX_VERDICTS.md   # 21-row table, data errors, links, AI-summary audit
│   ├── AGENT_FLOW.svg         # agent flow diagram
│   ├── system_prompt.txt      # 257-word prompt
│   └── writeup.css            # print stylesheet used by the renderer
├── docs/DECISIONS.md          # eight choices and rejected alternatives
├── scripts/
│   ├── render_writeup.py      # Markdown -> PDF with headless Edge/Chrome
│   └── verify_submission.py   # facts, prompt parity, PDF pages, links, hygiene
├── pyproject.toml
├── requirements.txt
├── requirements-dev.txt
└── .gitignore
```

## Tests and checks

The suite has **72 tests** and **96% line coverage**. It includes unit tests for the data-quality checks (invalid latitude, invalid IPv4, valid formats, duplicate IDs, boundaries), haversine and travel edge cases, timezone conversion (#20 = 09:50 EDT), Rule A/B and sensitivity, shared devices and IPs, card-testing bursts, Part 2 metrics and capacity arithmetic, the SQL runner, CSV writing and the CLI. `ruff check` and `ruff format --check` pass. The PDF is 3 pages, the prompt is 257 words and the prompt block matches `writeup/system_prompt.txt`. I verified a clean clone from GitHub: 72 tests pass, 96% coverage, 3-page PDF, 257-word prompt, `verify_submission.py` all green.

```bash
python -m pytest -q
python -m pytest --cov=geofraud --cov-report=term-missing
python -m ruff check geofraud tests scripts
python -m ruff format --check geofraud tests scripts
python scripts/verify_submission.py
```

## Assumptions and limitations

- GPS is reported by the device and can be spoofed; it is not treated as verified location.
- IP country/ASN/city and reverse-geocoded coordinates come from dated snapshots (`data/ip_intel.csv`, `data/location_reference.csv`; ipinfo.io, ARIN RDAP, BigDataCloud; checked 18 December 2026). They are approximate and may differ from September 2020. IP ownership and geolocation support a conclusion but never carry one alone. ARIN RDAP lists `156.33.0.0/16` under the United States Senate (AS3495); that is registry ownership, not evidence of Senate involvement or that an address is a "known VPN".
- The 900 km/h threshold is a stated plausible-commercial-travel ceiling. Implied speed uses the previous transaction and is contaminated when that previous location is fraudulent (#9 after #8, #21 after #20); #7 and #8 have no speed.
- Rule B's "new device" is definition-dependent: the day baseline flags only #20, the strict baseline flags none, a "not usual/24h" definition flags only #20, and literal per-row first use flags none. The code reports the day and strict variants.
- Customer reports are a biased label, not ground truth: Thao did not identify rows, Lan disputed only #20, and Minh has not complained of fraud (though his card was frozen).
- Invalid source values are retained and flagged, never silently repaired. Row 1 coordinates and row 7's longitude were reconstructed from wrapped PDF cells (`data/README.md`); #7's latitude and #9's IP are kept as printed.
- Confidence numbers are subjective and not calibrated. #9 is ?65 (P(fraud) 60–65%, leans fraud); #15 is ?30 (P(fraud) 30%, leans legit 70%).
- A8 could be a shared family tablet; the data cannot rule that out. #15's VPN claim is unverified. Both are treated as unresolved, not dismissed.
- `demo_data/` is a fixture; the default run reads `data/`.
- `writeup/SOLUTION.pdf` is rendered from `SOLUTION.md` with headless Edge; the Markdown is canonical. Body text is 8.4pt; tables are 6.9pt. Re-rendering needs Edge or Chrome and the dev requirements.
- All names and data are fictional and used for recruiting only; nothing here is a claim about real people or organisations.

## AI-use note

I used an AI assistant (DeepSeek via DSH) to check the assignment PDF, draft and check code, and critique my drafts. Every number was re-run against the code, and the IP/geo lookups were checked before use. I disagreed with it twice: it argued for deploying Rule A because 75% recall beats B's 45%, and I chose B because A cannot be reviewed within 300 reviews a day (only 20% of flags, so random review catches about 30 frauds); it leaned toward calling Thao #9 fraud, and I kept can't tell because the IP is invalid and the non-IP evidence is mixed. Final judgments are mine.

## What I would do next

- Confirm A8's ownership/family sharing and Minh's VPN; repair #9's IP and re-open #15 if the US IP ties to the A8 group.
- Calibrate the confidence scale on labelled cases, add the cross-customer card-testing variant, and measure the cross-account signal's precision on real data.
- Pilot the agent in shadow mode, then track the critical grounded-claim error rate and analyst override rate; keep audit logs and a zero-tolerance guardrail for wrongful actions.

## Checklist

- [x] README explaining how to run the code
- [x] Code for Parts 1 and 2, with unit tests for data-quality checks (72 tests, 96% coverage)
- [x] Required SQL query and runner
- [x] Write-up (Markdown + rendered 3-page PDF), full 21-row appendix, agent flow diagram
- [x] System prompt (257 words; limit 300), matching §3.5
- [x] AI-use paragraph with two genuine disagreements
- [x] Assumptions stated; invalid values retained and flagged
- [x] No API keys or other secrets
- [x] Incremental commit history (11 commits, 20 December 2026)
- [x] Public repository: https://github.com/LePhuQuy05/geocomply-data-analyst-intern-case-study
