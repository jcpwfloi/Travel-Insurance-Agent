---
name: amex-trip-delay-claim
description: Prepare, screen, and assemble American Express Trip Delay Insurance claims — the $500 / 6-hour benefit underwritten by New Hampshire Insurance Company, an AIG Company. Use this skill whenever the user mentions a delayed or cancelled flight they want money back for, trip delay insurance, an Amex or AIG travel claim, aig.claimnotify.com, hotel and meal costs from a travel disruption, or asks "is this covered?" / "how do I file?" — even if they never name the policy. Also use it to check eligibility before anyone spends time gathering paperwork, to compute the 60-day notice and 180-day proof-of-loss deadlines, and to build the expense schedule and claim packet.
---

# AmEx Trip Delay Insurance ($500 / 6 hours) — Claim Preparation

## What this skill is for

Turning a messy travel disruption into a claim packet that an AIG adjuster can approve
without going back and forth. Most denials on this benefit are not close calls about
fairness — they are mechanical: the delay was six hours and not *more* than six, the
cause the airline printed doesn't match one of the four covered causes, the 60-day
notice window quietly closed, or the expenses were booked before the trip started.

So the work is: screen hard and early, then document precisely.

`references/policy-terms.md` holds the operative provisions transcribed from the Guide
to Benefits. Treat it as the source of truth and quote from it when explaining a
decision to the user. Do not fill gaps from memory or from what other cards do — the
four covered causes here are narrower than most travel policies, and guessing produces
confident wrong answers that cost the user a filing.

## Step 1 — Screen before building anything

Run these gates first and tell the user the result plainly. If a gate fails hard,
say so before they start scanning receipts.

| Gate | Passes when |
|---|---|
| Delay length | Arrival at destination is delayed **more than 6 hours**. Exactly 6:00 fails. |
| Cause | Maps to one of **four**: inclement weather, Terrorist Action or hijacking, Common Carrier equipment failure (documented by the carrier), lost/stolen passports or travel documents. |
| Advance knowledge | The cause was **not** made public or known to the traveler before departure. |
| Trip shape | Round-trip travel by Common Carrier away from the city of residence, ≤ 365 days. Taxis, limos, commuter rail/bus, personal cars, rentals are not Common Carriers. |
| Payment | The **full** Common Carrier fare went on the Eligible Card, or the card plus points on that card / frequent-flyer certificates, vouchers, coupons, discounts. |
| Claim count | Fewer than **2 claims on this card in the last 12 consecutive months**. |
| Notice window | Within **60 days** of the Covered Loss. |
| Proof window | Within **180 days** of the loss. |

The cause gate is where most real claims live or die, and it deserves more than a
yes/no. Airlines write delay reasons for their own operational purposes, not for
insurers. "Maintenance," "aircraft swap," "mechanical," and "aircraft out of service"
all describe equipment failure and should be presented that way. "Weather at origin,"
"ATC flow control due to thunderstorms," and "de-icing" trace to inclement weather —
note that an ATC hold caused by weather is a weather delay in substance, and the carrier
statement should be read for what caused what. But "crew rest," "crew scheduling,"
"late inbound aircraft" with no stated reason, staffing shortages, and airport
congestion do **not** map to a covered cause on their face. When the airline's wording
is ambiguous or non-covered, tell the user directly that the claim is weak, explain
which document would fix it (usually a written delay statement from the carrier naming
the underlying cause), and let them decide whether to pursue it. See
`references/claim-strategy.md` for how to handle the ambiguous middle.

Never re-characterize a cause the evidence doesn't support. Material misrepresentation
forfeits **all** benefits under the policy, so a stretched narrative risks far more than
the claim it was meant to save.

## Step 2 — Intake

Work from `assets/intake-checklist.md`. Ask for everything at once rather than
drip-feeding questions; users are usually assembling this from a phone full of
screenshots and appreciate a single list.

Two intake points people routinely get wrong, worth asking about explicitly:

- **Offsets.** Anything the airline already gave them — meal vouchers, a hotel night,
  a refund, credits, goodwill payments, EU261/DOT compensation — reduces this claim.
  Coverage is secondary and in excess of other benefits, so undisclosed offsets are the
  fastest route from "approved" to "fraud." Ask for them by name; users often don't
  think a $12 meal voucher counts.
- **Who was travelling.** Family Members and Traveling Companions are covered, but only
  if their trip was purchased on the Card Member's Eligible Card. The $500 cap is per
  Covered Trip, not per person, so four travelers still share one $500 ceiling.

## Step 3 — Run the worksheet

`scripts/claim_worksheet.py` does the arithmetic that is easy to get wrong by hand:
delay duration, both deadline windows, per-expense eligibility, offset netting, and the
cap. Use it rather than computing in your head — the deadline math in particular has
real consequences and a script doesn't slip a day.

```bash
# Emit a blank claim file to fill in
python3 scripts/claim_worksheet.py --template > claim.json

# Validate and produce the worksheet
python3 scripts/claim_worksheet.py claim.json --out worksheet.md
```

It prints BLOCKER / WARNING / OK findings and exits non-zero when a blocker is present.
A blocker means the claim as described fails a policy gate — surface it to the user
instead of building a packet around it. Warnings are things an adjuster will probably
question; they belong in your cover narrative pre-emptively.

## Step 4 — Build the packet

Produce three artifacts. The point of separating them is that the adjuster reads the
narrative, audits the schedule, and checks the index — mixing them makes all three
harder.

1. **`claim-summary.md`** — the narrative. Use `assets/claim-letter-template.md`. It
   states the facts, names the specific Covered Loss provision the delay falls under,
   ties the expenses to the delay window, and discloses offsets. Keep it to one page;
   this is an evidence summary, not an argument.
2. **`expense-schedule.md`** — the itemized table from the worksheet, with the offset
   deduction and the $500 cap applied, and a clearly stated amount claimed.
3. **`document-index.md`** — numbered list of attachments mapped to the policy's
   proof-of-loss requirements: carrier statement of delay, charge receipt, copies of
   Common Carrier tickets, receipts for travel expenses. Flag any required item the user
   hasn't provided rather than quietly omitting the row — a visible gap gets filled, an
   invisible one gets the claim suspended.

## Step 5 — Gather the documents

Most of the proof of loss already exists in the user's inbox, so ask for it by name
rather than describing it in the abstract — "your rebooking confirmation email" gets
found, "documentation of the revised itinerary" does not. Work from the gathering
checklist in `assets/document-request-emails.md`:

- the airline's delay or cancellation notification (email or SMS)
- the rebooking confirmation email
- the original booking confirmation / e-ticket email
- the Amex statement page showing the airfare charge
- receipt emails from hotels, restaurants, pharmacies
- any email offering a voucher, refund, credit or compensation — needed precisely
  *because* it reduces the claim

Have them export emails as PDF via print-to-PDF rather than screenshotting the body: the
header block carries the sender and timestamp, which is what makes an email evidence.

When the carrier never put a reason in writing — or wrote something ambiguous like "late
inbound aircraft" — `assets/document-request-emails.md` has request templates to send
customer relations. Sending one is usually worth the wait, since a carrier statement
naming the cause is what converts a contestable claim into a clean one, and the 180-day
proof window has room for it.

## Step 6 — Fill the portal form

Generate the answer sheet, then walk the user through the form:

```bash
python3 scripts/answer_sheet.py claim.json --out answers.md
```

It produces labelled one-per-line answers for every field these forms ask for, a drafted
free-text incident description, and a named file list for the uploads. `[NEEDED]` markers
show what's still missing before they sit down at the form.

Two things to hold to when helping with the form itself:

**Don't recite a field list from memory.** The portal's screens change and this skill has
no verified capture of them, so inventing a screen-by-screen walkthrough produces
confident wrong instructions. Ask the user what sections or field labels are actually in
front of them — a screenshot or a paste is enough — then map the prepared answers onto
those fields. If a field appears that the answer sheet doesn't cover, ask for the fact.

**The user submits, not you.** Prepare everything; don't drive the portal with browser
automation. It's an authenticated account, and the submission carries their personal
certification that the facts are true. Given the forfeiture clause, that attestation has
to come from the person who actually knows what happened. Nothing is lost by this — the
slow part of a claim is getting the carrier's statement, not typing.

`references/portal-submission.md` has the full field inventory, upload conventions, and
file-naming scheme.

## Step 7 — Filing and follow-through

- **Notify within 60 days** of the Covered Loss: call **1-844-933-0648**, or file at
  **aig.claimnotify.com/americanexpress**.
- AIG then issues a case number and sends claim forms; the same portal takes additional
  uploads and status checks. So notice and complete documentation are separable — if
  documents are still outstanding near day 50, **give notice anyway** and upload the rest
  against the case number.
- **Written proof of loss within 180 days** of the loss. Late proof isn't automatically
  fatal if it genuinely wasn't possible to file in time and the user files as soon as
  they can — but that's an exception to rely on only when it's true, never a plan.
- Processing runs weeks, not days. Say so, or the user re-files and burns their second
  claim slot for the 12-month period.

Tell the user the calendar dates for both windows, not the day counts. "You have until
March 4" gets acted on; "you have 60 days" gets deferred.

## Judgment notes

**Delay is measured to the destination, not per segment.** A 90-minute departure delay
that blows a connection and lands the traveler 11 hours late is an 11-hour delay. Anchor
the calculation on scheduled versus actual arrival at the final destination and say so
in the narrative, since it's the number the adjuster will check.

**Expenses must be incurred during the delay.** Anything paid before the Covered Trip
started is excluded outright — that's a listed exclusion, not a judgment call. Prepaid
hotel nights the traveler lost are not reimbursable here; a hotel room bought *because*
of the delay is.

**Reasonable is doing work in that sentence.** The policy covers "reasonable additional
expenses" and lists meals, lodging, toiletries, medication, and personal use items. Bar
tabs, duty-free, upgrades, and entertainment invite denial and can taint the credibility
of the rest of the schedule. Flag these to the user and recommend dropping them; a clean
$310 claim beats a contested $420 one.

**Coverage ends when the trip completes.** Expenses after the traveler gets home aren't
covered even if the delay caused them.

**Commercial cards have an extra exclusion.** If the card is a corporate/business card,
expenses that aren't authorized and reimbursable by the employer are excluded. Ask.

**Washington residents** have a variant where the Guide to Benefits controls over the
Group Policy in a conflict. Note it if the user is in WA; otherwise the Group Policy
governs.

## Honesty guardrails

This skill prepares truthful claims and makes them legible. It does not manufacture
them. Concretely:

- Never invent, estimate, or "reconstruct" a receipt, a time, or a delay reason. If a
  figure is missing, mark it `[NEEDED]` in the packet and tell the user what to get.
- Never suggest wording designed to obscure a non-covered cause or an undisclosed offset.
- If the user asks you to shade something, explain the forfeiture clause once, offer the
  strongest *accurate* version of their claim, and move on without lecturing.

A claim that's denied honestly costs one filing. A claim that's denied for
misrepresentation costs the benefit entirely, and the policy says so explicitly.

## Files in this skill

- `references/policy-terms.md` — operative policy provisions. Read before answering any
  coverage question.
- `references/claim-strategy.md` — cause-mapping table, documentation tactics, common
  denial reasons and how to pre-empt them.
- `references/portal-submission.md` — what the AIG portal asks for, upload conventions,
  file naming. Read before helping with the form.
- `scripts/claim_worksheet.py` — deadlines, eligibility gates, expense and cap math.
- `scripts/answer_sheet.py` — copy-paste answers, drafted incident description, and the
  upload manifest for the portal.
- `assets/intake-checklist.md` — the question set to send the user.
- `assets/document-request-emails.md` — templates for requesting a delay statement from
  the carrier, plus the inbox-gathering checklist.
- `assets/claim-letter-template.md` — narrative scaffold for `claim-summary.md`.
