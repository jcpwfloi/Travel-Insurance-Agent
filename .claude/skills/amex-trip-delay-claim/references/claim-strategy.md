# Claim strategy — mapping causes, documenting well, pre-empting denials

Everything here is applied judgment about how to present a claim accurately. The binding
text is in `policy-terms.md`; nothing in this file expands coverage.

## Mapping an airline's stated reason to a Covered Loss

Carriers describe delays in operational shorthand aimed at their own systems, and that
shorthand rarely lines up with the policy's four causes. The task is to identify the
*underlying* cause the evidence supports — not to relabel it.

| What the carrier says | Usually maps to | Confidence |
|---|---|---|
| Maintenance, mechanical, aircraft out of service, aircraft swap, technical issue | Equipment failure | Strong |
| Weather at origin/destination, de-icing, thunderstorms, snow, fog, hurricane | Inclement weather | Strong |
| ATC flow control / ground stop **due to weather** | Inclement weather | Good, if the weather link is documented |
| ATC delay, no cause given | — | Weak; get a written reason |
| Late inbound aircraft, no cause given | Traces to whatever delayed the inbound | Weak until the upstream cause is documented |
| Crew rest, crew scheduling, crew shortage, staffing | None of the four | Not covered on its face |
| Airport congestion, ramp/gate availability, air traffic volume | None of the four | Not covered on its face |
| Security incident, evacuation | Only if it's a Terrorist Action or hijacking as defined | Depends entirely on facts |
| Passenger illness, medical diversion, quarantine | None of the four | Not covered |
| Strike / labor action | None of the four | Not covered |

Two cases deserve care:

**"Late inbound aircraft."** This is a propagation label, not a cause. If the inbound was
late because of a mechanical issue or weather, the delay is covered — but that has to be
shown, usually with the inbound flight's own status history or a carrier statement. Ask
the user for the inbound flight number; flight-status records often name the real cause.

**Weather-driven ATC holds.** A ground stop issued because of thunderstorms is inclement
weather in substance. Present it as weather with the ATC action as the mechanism, and
attach whatever names the weather. Don't present a generic "ATC delay" as weather when
nothing in the record ties it to weather.

If the only available evidence points to a non-covered cause, say so directly. The right
move is to tell the user the claim is likely to fail and why, not to build a packet that
wastes one of their two annual claims.

## Getting the carrier statement

The policy names "a statement from the Common Carrier that the Covered Trip was delayed"
as proof-of-loss documentation, and it's the single highest-leverage document. Practical
sources, roughly in descending order of usefulness:

1. A written delay/cancellation confirmation from the airline's customer relations —
   best when it names the cause. Worth requesting even if it takes a week; the
   180-day proof window has room.
2. The airline app's flight status screen showing scheduled vs. actual times **and** the
   reason text. Screenshot with the date visible.
3. The delay/cancellation email or SMS the airline sent at the time.
4. Rebooking confirmation showing the new itinerary and arrival time.
5. Third-party flight tracking history — supporting evidence, not a substitute, since it
   isn't a statement *from* the carrier.

Preserve the original artifacts. Screenshots that crop out timestamps are a common
reason adjusters come back with questions.

## Building an expense schedule that survives audit

- **One row per receipt**, with date, time where available, vendor, category, amount, and
  the card charged. Adjusters reconcile against the billing statement.
- **Stay inside the delay window.** Every expense should fall between the start of the
  delay and arrival at the destination (or the reasonable tail of it — a hotel checkout
  the next morning is fine). Expenses outside that window invite scrutiny of everything.
- **Drop the marginal items.** Alcohol, duty-free, souvenirs, entertainment, seat
  upgrades, and anything that looks like an upgrade rather than a necessity. They are
  contestable as not "reasonable additional expenses," and a schedule with three
  questionable rows makes an adjuster examine the other twelve.
- **Lodging should be a reasonable equivalent** to what the traveler would ordinarily
  book. A necessary airport hotel reads well; a suite upgrade doesn't.
- **Total, then subtract offsets, then apply the $500 cap.** Show all three lines
  explicitly so the adjuster can follow the arithmetic without redoing it.

## Offsets — disclose them

Coverage is secondary and in excess of anything the carrier provided. Anything below
reduces the claim and must appear on the schedule:

- Meal and hotel vouchers issued at the airport
- Refunds, credits, travel vouchers, or goodwill payments
- Compensation under EU261, UK261, Canada's APPR, or DOT rules
- Another travel insurance policy, or a second card's benefit, covering the same expenses

Users frequently don't think a voucher counts. Ask specifically, by name. An omitted
offset discovered later isn't a correction — under the fraud clause it can forfeit the
whole benefit.

## The denial reasons worth pre-empting in the narrative

Write one or two sentences addressing each of these in `claim-summary.md`, because the
adjuster is checking them anyway:

| Likely challenge | What to state up front |
|---|---|
| "Delay was under 6 hours" | Scheduled vs. actual arrival **at the final destination**, with the total in hours and minutes. |
| "Cause not covered" | Name the provision (B.1–B.4) and cite the carrier document that supports it. |
| "You knew before departure" | State when the traveler first learned of the disruption, relative to departure. |
| "Trip not fully charged to the card" | State that the full Common Carrier fare went on the Eligible Card, and identify the statement line. |
| "Expenses predate the trip" | Confirm every expense was incurred during the delay, after the trip began. |
| "Other benefits available" | Disclose offsets and show them deducted, or state affirmatively that none were provided. |
| "Not an Eligible Traveler" | For each traveler, give the relationship and confirm their ticket was purchased on the Card Member's card. |

## Timing

- File notice early — it costs nothing and starts the case. Notice within 60 days is the
  hard gate; complete documentation can follow within the 180-day proof window.
- If documents are still outstanding at day 50, notify anyway and upload the rest later
  through the portal.
- Processing commonly runs weeks, not days. Set that expectation so the user doesn't
  re-file a duplicate claim and burn their second slot for the 12-month period.
- Track the 12-month claim count. If the user has already used both slots, a third claim
  is not payable regardless of merit — check before building anything.
