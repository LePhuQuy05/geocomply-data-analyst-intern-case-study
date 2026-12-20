# Appendix — verdicts, data-quality notes, links and AI-summary audit

The three-page write-up carries the argument; this appendix holds the row-level
evidence behind it. On a fraud or legit row the number is my confidence in the
verdict. On a can't-tell row it is P(fraud): I call fraud at P(fraud) ≥ ~75% and
legit at P(legit) ≥ ~80% (P(fraud) ≤ 20%), otherwise can't tell. Confidence is
subjective and not calibrated. There are two can't-tell rows: #9 ?65 (P(fraud)
60–65%, leans fraud) and #15 ?30 (P(fraud) 30%, leans legit 70%).

Counts: **12 fraud, 7 legit, 2 can't tell**. Frauds: Thao #2–#8 and #10; Lan
#17–#20. Legit: Thao #1; Lan #16 and #21; Minh #11–#14. Can't tell: Thao #9,
Minh #15.

## A1. Verdict table (21 transactions)

| # | Customer | Time (GMT+7) | Amount (VND) | Vendor | Verdict (confidence) | Strongest evidence | Data-quality / limitation |
|---|---|---|---|---|---|---|---|
| 1 | Thao | 02 Sep 18:43 | 1,000,000 | Tiki | **Legit (97%)** | Usual device F4:5C:89:A3:03:A7; home area; VN IP; ordinary amount | None |
| 2 | Thao | 05 Sep 20:40 | 2,000,000 | Apple | **Fraud (90%)** | A8:20:66:58:8D:41 is new for Thao; US IP vs VN GPS (Rule A); A8 reappears on Thao #8 and Lan #17–20 | GPS is Hai Phong, not HCMC; plausible domestic travel on its own, so the later cross-account use is what makes this strong |
| 3 | Thao | 06 Sep 05:26 | 3,000,000 | Microsoft | **Fraud (95%)** | White House GPS vs Hong Kong IP; 1,524 km/h from Hai Phong in 8.8 h; new device BC:3D:85:22:19:BC, reused on #10 | IP 13.32.32.0 is valid AWS/CloudFront anycast and ends in .0; country is database-dependent, so the Rule A flag is not relied on (report prints a caveat) |
| 4 | Thao | 10 Sep 08:06 | 3,000,000 | Nike | **Fraud (90%)** | New device D0:77:14:9C:77:24; Ukraine GPS vs US IP; high amount; no travel note | Exact IP 173.166.164.121 also appears on Minh #15 (medium, unresolved link; A3); valid Ukraine coordinates could be spoofed |
| 5 | Thao | 15 Sep 22:40 | 3,000,000 | Amazon | **Fraud (75%)** | New UUID device; 3M first Amazon purchase; White House GPS; 156.33.x US-Senate range | Rule A and Rule B both miss it; no shared device or IP match; weakest of the Thao frauds. Could be a device-rotating fraudster or a less likely legitimate new-device purchase |
| 6 | Thao | 16 Sep 21:15 | 3,200,000 | Adidas | **Fraud (80%)** | New MAC device 00:9D:6B:0D:03:0C; high amount on a compromised account; US IP | Valid-range coordinates fall in the South Pacific Ocean; location is unreliable (spoof or error), but the verdict does not rest on it |
| 7 | Thao | 18 Sep 23:40 | 3,500,000 | Chanel | **Fraud (80%)** | New UUID device; high-value luxury purchase; US IP; account already showing takeover pattern | Latitude −92.253425 is invalid (outside −90..90); location unusable; verdict unchanged |
| 8 | Thao | 19 Sep 20:42 | 2,000,000 | Lazada | **Fraud (97%)** | Same A8 device as Thao #2 and Lan #17–20; runs inside Lan's 20:31–20:50 card-testing/Apple window; DC GPS; US-Senate DC IP | None; this is the transaction that most tightly joins the Thao and Lan cases |
| 9 | Thao | 20 Sep 09:58 | 5,000,000 | Puma | **Can't tell (?65; P(fraud) 60–65%)** | Two-sided: non-IP evidence leans fraud (new UUID device; 5M, largest amount; eight frauds among the other nine Thao rows; 156.33 prefix), but the IP is invalid, GPS is home, 1,091 km/h is inherited from #8, and no shared device/card-testing link | IP 156.33.341.9 is invalid (octet 341); could be a typo for a valid US 156.33.34.19 address, but I do not silently repair it. ?65 is below the ~75% fraud threshold. **Minority view:** a valid US/ring-repaired IP would move it to fraud; a VN address or confirmed home purchase would move it to legit. Needs IP repair and customer/vendor confirmation |
| 10 | Thao | 25 Sep 03:56 | 2,500,000 | Google | **Fraud (94%)** | Same BC device as #3; Melbourne GPS vs US IP (Rule A); 03:56; high amount | Rule B misses #10 because the device is not new (reused from #3) and the amount is below 3× the prior average; BC reuse is strong evidence |
| 11 | Minh | 03 Sep 09:10 | 350,000 | Grab | **Legit (97%)** | Usual device 3C:22:FB:10:4A:91; home area; VN IP; ordinary amount | IP city geolocates to Đồng Hới (central VN) rather than HCMC; country matches, so not a fraud signal |
| 12 | Minh | 03 Sep 21:05 | 1,800,000 | Changi Duty Free | **Legit (93%)** | Usual device; Singapore GPS and SG IP; travel context; duty-free purchase | None |
| 13 | Minh | 04 Sep 07:30 | 4,500,000 | Agoda | **Legit (85%)** | Usual device; Tokyo GPS; travel context; hotel booking; SG IP 103.252.200.14 is #12's exact IP (used in Singapore); 509 km/h, below the 900 ceiling | Rule A flags it; travel and the claimed VPN are corroborated by #12's exact IP, not by verified corporate VPN logs |
| 14 | Minh | 09 Sep 22:15 | 600,000 | Shopee | **Legit (96%)** | Usual device; home area; VN IP; ordinary amount | None |
| 15 | Minh | 12 Sep 23:50 | 260,000 | Netflix | **Can't tell (?30; P(fraud) 30%, lean legit 70%)** | Usual device; home area; small recurring-type purchase (260k), but the US IP 173.166.164.121 is Thao #4's exact IP and the VPN is unverified | Rule A flags it. The exact-IP tie is a **Medium (unresolved)** link (A3): if the VPN is confirmed, legit; if the US IP ties to the A8 group, re-open #15 and the #4/#15 link. The Sep 12 freeze fits #15 temporally, though the trigger is not in the data |
| 16 | Lan | 07 Sep 12:20 | 85,000 | Circle K | **Legit (97%)** | Usual device D8:BB:2C:71:0E:5A; Hanoi; VN IP; small amount | None |
| 17 | Lan | 19 Sep 20:31 | 10,000 | Steam | **Fraud (93%)** | New A8 device for Lan; DC GPS; US-Senate DC IP; first of three micro-purchases before #20; A8 is also Thao's device | Lan did not dispute this row; the pattern, not her report, is the evidence |
| 18 | Lan | 19 Sep 20:33 | 10,000 | Steam | **Fraud (93%)** | Same A8, DC GPS and IP as #17; card-testing burst; cross-account device | Same |
| 19 | Lan | 19 Sep 20:36 | 20,000 | Steam | **Fraud (93%)** | Same A8, DC GPS and IP as #17–18; card-testing burst; cross-account device | Same |
| 20 | Lan | 19 Sep 20:50 | 4,800,000 | Apple | **Fraud (96%)** | A8 device; card testing #17–19 immediately before; cross-account with Thao #2/#8; high-value Apple purchase; Lan disputed it | Not "never seen on any account": A8 has six transactions on two distinct accounts. Real local time is 09:50 EDT, not 20:50; IP is 156.33.242.12, not .242.9. 96% rests on the corrected evidence; the summary's 98% was not earned by its claims |
| 21 | Lan | 20 Sep 08:15 | 55,000 | Highlands Coffee | **Legit (95%)** | Usual device D8; Hanoi; VN IP; small amount; normal next-morning purchase | 1,169 km/h flag from #20 is an artefact: #20's DC location is the fraudulent one, not this purchase. A naive velocity rule would victimise Lan again |

## A2. Data errors vs fraud signals

| Row | Value | Finding | Treatment | Changes the verdict? |
|---|---|---|---|---|
| 7 | latitude `-92.253425` | Hard error: outside valid latitude range | Flagged; excluded from travel calculation | No: #7 remains fraud on new device, high amount, US IP and account pattern; confidence is lower than for rows with valid location |
| 9 | IP `156.33.341.9` | Hard error: third octet 341 > 255 | Flagged; IP not geolocated; Rule A not evaluable | Yes: with a usable IP, #9 would be easier to classify; with the IP unusable, non-IP evidence is mixed (leaning fraud), so **can't tell** at ?65 |
| 6 | `(-30.418506, -131.569966)` | Valid range but open South Pacific Ocean; not a plausible purchase location | Flagged as unreliable location, not automatically as fraud | No: fraud rests on new device, high amount, US IP and account context, not the ocean point |
| 7 | longitude `-12.5684220` | PDF wrap (`-12.56842` + `20`); same number as `-12.56842` | Stored as printed; not a data error | No |
| 3 | IP `13.32.32.0` | Valid IPv4 in AWS/CloudFront anycast space; ends in `.0` (unusual host); databases disagree on country (snapshot says HK) | Noted, not a hard error; Rule A stays a literal snapshot comparison (`True`), and the report prints a data-driven anycast caveat because the IP note mentions anycast | No: #3 remains fraud on speed, new device, DC coordinates and BC reuse, not on IP country |
| 11 | IP city Đồng Hới vs GPS HCMC | City-level IP geolocation discrepancy; country matches | Not a data error; IP geolocation is approximate | No |
| 13, 15 | IP country SG/US vs GPS JP/VN | Expected with travel and a claimed company VPN; #13's SG IP is #12's exact IP | Not a data error | No for #13 (L85); #15 is can't tell (lean legit) because the VPN is unverified |
| 3, 5, 8, 17–20 | Coordinates at/near the White House | Valid coordinates, but implausible as physical purchases for these customers | Treated as a weak/medium pattern (possible spoof preset or placeholder), not proof | No verdict rests on coordinates alone; it supports the cluster theory |
| 20 (AI summary) | `156.33.242.9` | Wrong IP cited for #20; the table has `.242.12` | Reasoning error, not source-data error | Reject the claim; the correct IP still geolocates to DC |
| 1 | lat/lon `10.772109` + `5`, `106.69827` + `84` | PDF wrap; reconstructed `10.7721095`, `106.6982784` | Stored reconstructed values; documented in `data/README.md` | No |

IP and geo references are documented snapshots in `data/ip_intel.csv` and
`data/location_reference.csv` (checked 2026-12-18; ipinfo.io, ARIN RDAP,
BigDataCloud). IP ownership and geolocation are approximate and may differ from
September 2020; they are supporting signals, never sole proof. ARIN RDAP lists
`156.33.0.0/16` under the United States Senate (AS3495), which is public
registry ownership — not evidence that the Senate is involved in the fraud, nor
that the address is a "known VPN".

## A3. Links ranked

| Link | Transactions (customers) | Rank | Reasoning |
|---|---|---|---|
| Shared device A8:20:66:58:8D:41 | #2, #8 (Thao); #17–20 (Lan) | **Strong** | Six transactions, two distinct accounts, same device; #8 and Lan's burst overlap within 19 minutes on 19 Sep; card testing followed by Apple on Lan; cross-account device is the cleanest identity-like link in the data |
| Shared device BC:3D:85:22:19:BC | #3, #10 (Thao) | **Strong (within Thao)** | Same device two weeks apart; both locations are inconsistent with the previous transactions (DC/HK, Melbourne/US); does not connect customers by itself |
| White House coordinates | #3, #5, #8 (Thao); #17–20 (Lan) | **Medium** | Seven transactions cluster within a short walk of the White House; suggests a common spoof preset or data placeholder, but GPS is spoofable and the cluster may be synthetic; not identity proof |
| Exact IP 173.166.164.121 | #4 (Thao), #15 (Minh) | **Medium (unresolved)** | An exact shared IP is notable, but #15 is on Minh's usual device at home and is plausibly his claimed company VPN; shared NAT/proxy can also explain it. The VPN is unverified and the IP's tie to the A8 group is unknown; if the VPN is confirmed, downgrade to weak; if the US IP ties to the A8 group, re-open #15 and the #4/#15 link |
| 156.33.0.0/16 (AS3495 US Senate) | #2, #5, #8, #10, #17–20 | **Medium–weak** | Shared network/ASN across the suspicious cluster; could be a proxy egress or dataset artefact; IP infrastructure is not an actor identifier |
| 173.166.x Comcast IPs | #4, #6 (Thao), #15 (Minh) | **Weak** | Same ISP/region, different IPs; not enough to link |
| Card-testing timing | #17–19 → #20 | **Strong** | Three tiny Steam purchases in five minutes, then a 4.8M Apple purchase 14 minutes later, same customer and device; classic card-testing pattern |
| Same amount / same vendor | several | **Not evidence** | 3M appears repeatedly; amounts alone do not identify a common actor |

**Are the three cases related?** The data supports a strong **Thao–Lan** link via
A8 (plus the shared DC coordinate/IP cluster). Minh is not clearly linked: the
only exact connection is the unresolved IP shared with Thao #4, and his own
behaviour (usual device throughout, travel, a claimed VPN, no complaint of fraud
— though his card was frozen) is consistent with a false positive. I would
investigate Thao and Lan as one ring or device compromise, and treat Minh as a
separate Rule A review, not as a third member of the ring.

**Was the bank right to freeze Minh?** Right to flag and verify; a freeze on
Rule A alone was not justified — a hold and step-up were proportionate; if the
VPN is confirmed, the freeze was an avoidable false positive; if the US IP ties
to the A8 group, re-open #15 and the #4/#15 link. Rule A flags #13 (Tokyo GPS,
SG IP) and #15 (HCMC GPS, US IP). #13 is corroborated by #12's exact SG IP, the
usual device, Tokyo Agoda and 509 km/h; #15 is home/usual/small Netflix, but its
US IP is Thao #4's exact IP and the VPN is unverified, so it stays can't tell
(lean legit). The bank should have used step-up and contact rather than treating
a country mismatch as fraud.

## A4. Audit of the AI summary for #20

| Claim in the summary | Accept / reject | Evidence |
|---|---|---|
| "Verdict: FRAUD (confidence 98%)" | Accept the fraud verdict on corrected evidence; reject 98% | #20 is likely fraud (A8 cross-account, card testing, high-value Apple after micro-purchases), but the 98% is not earned by the claims that follow. A defensible confidence on the corrected evidence is 96%, and high-impact action still needs a human |
| "made in Washington, D.C. at 8:50 PM local time" | Reject the time; qualify the location | 20:50 GMT+7 is **09:50 EDT** on 19 Sep 2020 (UTC−4), not 8:50 PM. GPS reports White House coordinates and IP `.242.12` geolocates to Washington, but GPS can be spoofed: "attributes point to DC", not "made in" |
| "an unusual hour for this customer" | Reject | No customer-hour baseline exists. Lan's only non-fraud rows are #16 at 12:20 and #21 at 08:15; #17–19 are 20:31–20:36. 20:50 is a normal Hanoi evening and 09:50 a normal DC morning |
| "Device A8:20:66:58:8D:41 has never been seen on any account before" | **Reject — contradicted by the data** | A8 appears on Thao #2 and #8 and on Lan #17–19. With #20, that is six transactions on two distinct accounts. This is the strongest evidence in the case, and the summary has it backwards |
| "IP 156.33.242.9 is a known VPN address" | Reject | #20 uses **156.33.242.12**; `.242.9` belongs to Thao #8. ARIN RDAP and ipinfo attribute `156.33.0.0/16` to the US Senate (AS3495), not to a VPN provider. No VPN evidence exists, and a VPN alone is not fraud |
| "The customer has a history of chargebacks" | Reject — unsupported | Lan disputed one transaction (#20). The customer table contains no chargeback history |
| "block the device and close the customer's account" | Partly reject | Hold or suspend A8 and the 4.8M charge pending human approval, and contact Lan for step-up. Reject closing the account of a likely victim. `requires_human_approval: true` |
| Missing evidence | Flag | A8 ownership or family sharing; #17–19 card testing; exact IP `.242.12`; cross-account device history; Lan's usual device D8; #16/#21 baseline; 3DS/OTP and channel; delivery and merchant data; customer confirmation |

**Verdict vs reasoning vs action.** The fraud verdict is right when the evidence
is corrected, but the summary's reasoning is wrong on the local time, the IP, the
device history, the VPN claim and the chargeback claim, and it invents an
"unusual hour" baseline. Its action is harmful: it would close the account of a
likely victim while describing the strongest cross-account evidence as
exculpatory. The corrected-evidence output should be:

- **verdict:** `fraud`; **confidence:** 0.96; **requires_human_approval:** true
- **evidence:** A8 on #2, #8 and #17–20 (two accounts); card testing #17–19 →
  #20; IP `.242.12` (US, Washington); 20:50 GMT+7 = 09:50 EDT; Lan disputed #20
- **recommended action:** human-approved hold/suspension of A8 and the 4.8M
  charge; step-up and contact Lan; no account closure
- **missing evidence:** A8 ownership/family sharing; 3DS/OTP; delivery and
  merchant data; customer confirmation

## A5. Calibration, baselines, deployment and monitoring

**Confidence scale.** F/L = confidence in the verdict; ? = P(fraud). Fraud at
P(fraud) ≥ ~75%; legit at P(legit) ≥ ~80% (P(fraud) ≤ 20%); otherwise can't
tell. It is subjective, not empirically calibrated. #9 ?65 is P(fraud) 60–65%,
below the fraud threshold; #15 ?30 is P(fraud) 30%, lean legit 70%.

**Agent handoff and #5.** The analyst's fraud threshold is ~75%; the agent's
handoff is deliberately stricter at 0.80. #5 F75 is above my call threshold but
would route to a human (`needs_human`), not an analyst-ready draft.

**#9 minority view.** Non-IP evidence (new UUID device, 5M largest amount,
eight frauds among the other nine Thao rows, 156.33 prefix) leans fraud. If the IP is repaired to a valid
US address — or ring evidence links the row — move it to fraud; if the address is
VN or a home purchase is confirmed, move it to legit.

**Rule B "new device" baselines.** Day baseline (history before the current
calendar day) flags only #20; strict point-in-time (all prior rows) flags none
because #17–19 warm A8; "not the usual device and first seen on the account
within 24h" also flags only #20 (#2 fails the amount multiple; #17–19 fail the
amount/vendor tests); literal per-row first use flags none. "New device" is a
product definition, not a bug; the code reports the day and strict variants.

**Deployment condition.** B-only is a human-review queue. If "flag" means
auto-decline, 160 FP/day (B) or 1,350 (A) is unacceptable: deploy neither until
precision improves, or use step-up rather than decline. The 50-slot A sample is
a pilot: at 10% precision, up to ~5 TP and ~45 FP; A∩B overlap is unknown and
duplicates reduce the gain.

**Human approval and measures.** `requires_human_approval` is true whenever the
verdict is `needs_human` or the recommended action is high-impact — closure,
card/device block or freeze, fund hold, legal referral, customer contact, large
loss — even when the verdict is confident; false only for no-action/monitor. A
policy gate validates the flag against the action taxonomy. Measure 2 (analyst
override rate) tracks verdict/action changes, independent/blind adjudication,
precision/recall, calibration, escalation accuracy, a VPN/travel slice and a
zero-tolerance wrongful-action guardrail (target 0 on golden/adversarial cases;
realised rate reported separately).

**Grounding limits.** Stale IP geolocation, VPN false positives or GPS spoofing
can make a false claim look grounded; the verifier can miss unqueried exculpatory
evidence, framing, long-tail patterns, prompt injection and judge errors, and
cannot prove calibration or external truth. Mitigations: independent sources,
deterministic checks, adversarial tests, human sampling, audit logs, drift
monitoring and a read-only agent.

**Monitoring.** Evaluate on a time-split held-out set; monitor latency, cost and
drift; sample unflagged transactions blindly for label bias. The AI-use note is
in §3.6 of `writeup/SOLUTION.md`.
