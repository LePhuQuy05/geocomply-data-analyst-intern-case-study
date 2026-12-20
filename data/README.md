# Data provenance and reconstruction notes

`customers.csv` and `transactions.csv` are the two case tables from the GeoTech
account-takeover assignment (all names and data are fictional and used for
recruiting). `rules.csv` is the Part 2 rule table. The two reference snapshots,
`ip_intel.csv` and `location_reference.csv`, are supporting lookups I added; they
are not part of the assignment.

## Source tables

- `transactions.csv` — 21 rows. Times are Vietnam time (GMT+7) as printed in the
  PDF, even when the transaction happened elsewhere. Amounts are VND.
- `customers.csv` — 3 rows, copied from the customer table.
- `rules.csv` — 2 rows, copied from the Part 2 rule table.

The PDF wraps long cells across visual lines. I rebuilt the wrapped values from
the text spans and checked them against the rendered pages:

| Row | Printed in the PDF | Stored value |
|---|---|---|
| 1 | latitude `10.772109` + `5`; longitude `106.69827` + `84` | `10.7721095`, `106.6982784` |
| 7 | longitude `-12.56842` + `20` | `-12.5684220` (same number as `-12.56842`) |

Two values are left exactly as printed because they are findings, not typos to
fix:

- Row 7 latitude `-92.253425` is outside `[-90, 90]`.
- Row 9 IP address `156.33.341.9` has third octet `341`, so it is not valid IPv4.

The code flags both values instead of repairing them; see
`writeup/APPENDIX_VERDICTS.md` (A2).

## Reference snapshots (checked 18 December 2026)

`ip_intel.csv` has one row per IP in the case with validity, country, city, ASN,
organisation and a note. Sources: ipinfo.io, ARIN RDAP for the `156.33.0.0/16`
registry entry, and local validation for the invalid address. The `checked_at`
column says 2026-12-18. These lookups are approximate and may differ from
September 2020, so they support a conclusion but never carry one alone.

`156.33.0.0/16` is registered to the United States Senate (AS3495) in ARIN RDAP.
That is public registry ownership, not evidence that the Senate was involved and
not evidence that an address is a "known VPN".

`location_reference.csv` has one row per coordinate pair in the case, reverse
geocoded with BigDataCloud on 2026-12-18, plus country, city, IANA timezone and a
location type (`land`, `ocean`, `invalid`). Row 6 falls in open water; row 7 is
invalid and was not geocoded. Row 11's IP city (Đồng Hới) differs from its GPS
city (Ho Chi Minh City); the country matches, so the code treats that as
approximate IP geolocation rather than an error.

## `demo_data/`

`demo_data/` is a copy of `data/` with one extra row, used for the interview's
"run it on a new transaction" test:

```text
22,Thao,2020-09-19 20:45,9000000,Apple,38.897300,-77.037500,156.33.242.12,A8:20:66:58:8D:41
```

It is a fixture, not part of the case. `python -m geofraud` still reads `data/`
unless you pass `--data-dir demo_data`. The README lists what changes.
