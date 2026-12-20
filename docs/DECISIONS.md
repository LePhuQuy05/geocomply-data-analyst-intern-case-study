# Decision record

Eight choices shaped this submission. Each note says what I decided, why, and
what I rejected. Dates are 20 December 2026. The code and write-up are the source
of truth; this file records the reasoning behind them.

## D1. Travel threshold: 900 km/h

**Decision.** Flag implied speed above 900 km/h from each customer's previous
transaction, and report sensitivity to the threshold. Speed is never standalone
fraud evidence.

**Why.** 900 sits between ordinary travel (#13 at 509 km/h) and impossible jumps
(#3 at 1,524 km/h). It flags #3, #9 and #21. #9 and #21 are artefacts of a
fraudulent previous location, so a velocity rule that treats them as fraud would
victimise Lan again at #21. #7 and #8 have no speed because #7's latitude is
invalid.

**Rejected.** 1,200 km/h (hides #9 and #21); 500 km/h (flags #13, a legitimate
Tokyo trip); treating speed as proof of fraud; straight-line distance without
invalid-coordinate guards (would invent values for #7).

## D2. Rule B baseline: day, with strict sensitivity

**Decision.** Use history before the current calendar day as the default
baseline, and report the strict point-in-time variant. Treat "new device" as a
product definition, not a bug.

**Why.** A daily-batch rule naturally compares with prior days. On this data the
day baseline flags only #20, matching the card-testing then cash-out story. The
strict baseline flags nothing because #17–19 warm up A8 first. A "not usual
device, first seen within 24 hours" definition also flags only #20, and literal
per-row first use flags none. Reporting both variants makes the ambiguity
visible.

**Rejected.** Strict-only (would claim Rule B catches nothing, hiding #20);
24-hour definition only (more complex, same result); silently picking whichever
definition makes the rule look best; changing the rule's vendor or 3× average
conditions.

## D3. New signal: cross-account device reuse

**Decision.** Flag any device seen on two or more distinct customers, via
`shared_devices()` and `cross_account_device_flags()`. Keep card testing as a
complementary diagnostic.

**Why.** Rule A catches #2 and Rule B (day baseline) catches #20, but neither
catches #8 or #17–19. Cross-account device reuse adds those rows and gives #2
and #20 identity-level corroboration. It is simple, testable and grounded in the
data.

**Rejected.** Card-testing burst as the only new signal (misses Thao #8; a
cross-customer burst variant is the next extension); shared IP (only the
unresolved #4/#15 link); velocity or speed (mostly artefacts, and #21 shows the
harm); amount anomaly (weak, misses #10); a learned model (21 rows and biased
labels; would overfit).

## D4. Abstention and confidence scale

**Decision.** For fraud/legit rows the number is confidence in the verdict; for
can't-tell rows it is P(fraud). Fraud at P(fraud) ≥ ~75%, legit at P(legit) ≥
~80%, otherwise can't tell. #9 is ?65 and #15 is ?30.

**Why.** A single probability for every row hides the difference between
"confident it is legit" and "leans fraud". Both can't-tell rows are genuinely
mixed: #9 has an invalid IP and home GPS, while #15 has an exact IP tie to Thao
#4 and an unverified VPN. The scale is subjective and not calibrated, and I say
so.

**Rejected.** A single 0–100% fraud probability for every row; forcing a binary
verdict (would overstate #9 and #15); a 50% threshold (would call #9 fraud and
#15 legit on thin evidence); presenting the numbers as calibrated.

## D5. #13 and #15: travel, VPN and an unresolved IP tie

**Decision.** #13 is legit at 85%: usual device, SG IP equal to #12's exact IP,
Tokyo Agoda, 509 km/h. #15 is can't tell at ?30: home, usual device and a small
Netflix charge, but its US IP is Thao #4's exact IP and the VPN is unverified.

**Why.** #13's travel and claimed VPN are corroborated by #12's exact IP. #15's
exact IP is a medium, unresolved link, not proof of fraud; the free-text VPN
claim is the only innocent explanation and it is unverified.

**Rejected.** Calling both fraud on Rule A (ignores travel, the VPN and #12's
exact IP); calling both legit (overstates the VPN and #15's IP tie); calling #15
fraud on the IP tie alone; calling #13 fraud on Rule A alone.

## D6. #20 confidence, action and human approval

**Decision.** #20 is fraud at 96% on corrected evidence. Recommend a
human-approved hold or suspension of A8 and the 4.8M charge, a step-up and
contact with Lan, never account closure. Set `requires_human_approval: true`
whenever the verdict is `needs_human` or the action is high-impact, even when
confidence is high.

**Why.** The fraud verdict survives correction, but the summary's 98% and its
reasoning do not; closing a likely victim's account is harmful. Approval is a
property of the action, not a confidence statement, so a confident high-impact
recommendation still needs a human.

**Rejected.** Accepting the 98% and its reasoning; auto-blocking or
auto-declining (160 false positives a day for B); closing Lan's account; using
`requires_human_approval` only for `needs_human` (would let confident
high-impact actions through).

## D7. Trust: three tests and two measures

**Decision.** Run in shadow mode first. Three mandatory tests: Golden Lan #20
(with a shared-family-tablet counterfactual), Thao #9 (can't tell) and Minh
#13/#15 (travel/VPN), plus a prompt-injection regression. Two measures: critical
grounded-claim error rate and analyst override rate, with a zero-tolerance
wrongful-action guardrail.

**Why.** Accuracy alone hides the failure modes this case exposes: wrong time,
IP and device claims; a harmful action; abstention; and travel/VPN false
positives.

**Rejected.** A single accuracy score; golden-only tests (miss can't tell and
travel); raw customer-report labels as ground truth (biased); an aggregate
override rate without the guardrail (could hide one wrongful closure); running
live before shadow mode.

## D8. Three-page write-up and AI disclosure

**Decision.** Keep the write-up to three pages with body text at 8.4pt, move the
21-row verdict table to the appendix, keep the system prompt at 257 words (limit
300), and include a short AI-use note that names two disagreements.

**Why.** The assignment caps the write-up at three pages and allows the verdict
table in an appendix. Trimming prose was better than shrinking type below 8.4pt.
The AI note is required, and the two disagreements (Rule A recall vs B capacity;
#9 fraud lean vs can't tell) are real.

**Rejected.** Squeezing the 21-row table into three pages (would force smaller
type or a fourth page); omitting or softening the AI disagreements; shrinking
body text below 8.4pt; making the appendix a second copy of the write-up.
