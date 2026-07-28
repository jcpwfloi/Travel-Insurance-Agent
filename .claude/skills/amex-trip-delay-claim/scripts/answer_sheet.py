#!/usr/bin/env python3
"""Generate a copy-paste answer sheet and upload manifest for filing an American Express
Trip Delay Insurance claim at aig.claimnotify.com/americanexpress.

Reads the same claim.json as claim_worksheet.py and emits labelled, one-per-line answers
that map onto whatever fields the portal presents, plus a drafted incident description
and a named file list for uploads.

This does not fill or submit the form. The Card Member does that themselves -- the
submission carries their personal certification that the facts are true, and the policy
forfeits all benefits for material misrepresentation, so the person attesting has to be
the person who knows what happened.

Anything missing from claim.json comes out as [NEEDED] rather than a guess, so the gaps
are visible before the user sits down in front of the form.

Usage:
    python3 answer_sheet.py claim.json
    python3 answer_sheet.py claim.json --out answers.md

Exit codes:
    0  answer sheet produced (may contain [NEEDED] markers)
    2  the claim file could not be read or parsed
"""

from __future__ import annotations

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from claim_worksheet import (  # noqa: E402
    CLAIM_PHONE,
    CLAIM_PORTAL,
    CONTESTABLE_CATEGORIES,
    COVERED_LOSSES,
    PER_TRIP_CAP,
    Findings,
    build_schedule,
    fmt_duration,
    fmt_money,
    parse_datetime,
)

NEEDED = "[NEEDED]"

# Cause phrasing for the free-text description, in plain language rather than the
# policy's clause wording -- the adjuster maps it to the clause, the claimant describes
# what happened.
CAUSE_PHRASING = {
    "inclement_weather": "inclement weather",
    "terrorist_action_or_hijacking": "a terrorist action or hijacking",
    "equipment_failure": "an aircraft mechanical/equipment failure",
    "lost_or_stolen_documents": "lost or stolen passports or travel documents",
}

REMITTANCE_LABELS = {
    "statement_credit": "Statement credit to the Eligible Card",
    "check": "Check by mail",
    "direct_deposit": "Direct deposit",
}


def val(value, fallback: str = NEEDED) -> str:
    """Render a field, treating blanks and unfilled template placeholders as missing."""
    if value is None:
        return fallback
    text = str(value).strip()
    if not text or text.startswith("YYYY-MM-DD"):
        return fallback
    return text


def delay_hours(claim: dict, findings: Findings):
    d = claim.get("delay", {})
    scheduled = parse_datetime(d.get("scheduled_arrival"), "delay.scheduled_arrival", findings)
    actual = parse_datetime(d.get("actual_arrival"), "delay.actual_arrival", findings)
    if scheduled and actual and actual > scheduled:
        return (actual - scheduled).total_seconds() / 3600.0
    if d.get("delay_hours") is not None:
        try:
            return float(d["delay_hours"])
        except (TypeError, ValueError):
            return None
    return None


def build_description(claim: dict, schedule: dict, hours) -> str:
    """Draft the free-text incident box: what was delayed, how long, why, what it cost.

    Kept to four sentences on purpose. The documents make the case; a longer narrative
    just gives an adjuster more surface to question.
    """
    d = claim.get("delay", {})
    carrier = val(d.get("carrier"), "[carrier]")
    flight = val(d.get("flight_number"), "[flight]")
    origin = val(d.get("origin"), "[origin]")
    dest = val(d.get("destination"), "[destination]")
    sched = val(d.get("scheduled_arrival"), "[scheduled arrival]")
    actual = val(d.get("actual_arrival"), "[actual arrival]")
    length = fmt_duration(hours) if hours else "[delay length]"
    reason = val(d.get("carrier_stated_reason"), "[carrier's stated reason]")
    cause = CAUSE_PHRASING.get(d.get("covered_loss"), "[cause]")

    categories = sorted({(r.get("category") or "").strip().lower() for r in schedule["rows"]})
    categories = [c.replace("_", " ") for c in categories if c]
    if len(categories) > 1:
        cat_text = ", ".join(categories[:-1]) + " and " + categories[-1]
    elif categories:
        cat_text = categories[0]
    else:
        cat_text = "additional expenses"

    lines = [
        f"On {val(d.get('date'), '[date]')}, {carrier} flight {flight} from {origin} to "
        f"{dest}, scheduled to arrive {sched}, arrived {actual} — a delay of {length}.",
        f"{carrier} attributed the delay to {reason}, consistent with {cause}, as shown in "
        "the attached carrier documentation.",
        f"As a result I incurred {fmt_money(schedule['claimed'])} in reasonable additional "
        f"expenses for {cat_text}, itemized in the attached schedule with receipts.",
    ]
    if schedule["offsets"]:
        sources = ", ".join(val(o.get("source"), "carrier compensation") for o in schedule["offsets"])
        lines.append(
            f"{carrier} provided {fmt_money(schedule['offset_total'])} ({sources}), which is "
            "deducted from the amount claimed."
        )
    else:
        lines.append(
            "No vouchers, refunds, credits, goodwill payments or other compensation were "
            "provided for these expenses."
        )
    return " ".join(lines)


def build_manifest(claim: dict, schedule: dict) -> list[tuple[str, str, bool]]:
    """(filename, what it is, whether claim.json says it's in hand)."""
    docs = claim.get("documents") or {}
    items: list[tuple[str, str, bool]] = [
        ("01-carrier-delay-statement.pdf",
         "Airline statement/notification confirming the delay and, ideally, its cause",
         bool(docs.get("carrier_delay_statement"))),
        ("02-charge-receipt.pdf",
         "Amex statement page showing the airfare charged to the Eligible Card",
         bool(docs.get("charge_receipt"))),
        ("03-tickets-booking-confirmation.pdf",
         "Booking confirmation / e-tickets showing passengers, fare and ticket numbers",
         bool(docs.get("tickets"))),
        ("04-rebooking-confirmation.pdf",
         "Rebooking confirmation showing the revised itinerary and arrival",
         bool(docs.get("rebooking_confirmation"))),
    ]
    seq = 5
    for row in schedule["rows"]:
        vendor = val(row.get("vendor"), "expense")
        slug = "".join(ch.lower() if ch.isalnum() else "-" for ch in vendor).strip("-")
        slug = "-".join(part for part in slug.split("-") if part)[:40] or "expense"
        items.append((
            f"{seq:02d}-receipt-{slug}.pdf",
            f"Receipt — {vendor}, {val(row.get('date'), 'date [NEEDED]')}, {fmt_money(row['amount'])}",
            bool(row.get("receipt")),
        ))
        seq += 1
    for off in schedule["offsets"]:
        items.append((
            f"{seq:02d}-offset-{'-'.join(val(off.get('source'), 'compensation').lower().split())[:40]}.pdf",
            f"Carrier compensation documentation — {val(off.get('source'), 'compensation')}, "
            f"{fmt_money(off['amount'])}",
            bool(off.get("evidence")),
        ))
        seq += 1
    return items


def render(claim: dict, schedule: dict, hours) -> str:
    cm = claim.get("card_member", {})
    trip = claim.get("trip", {})
    d = claim.get("delay", {})
    rem = claim.get("remittance", {})
    out: list[str] = []
    w = out.append

    w("# Portal answer sheet")
    w("")
    w(f"For filing at **{CLAIM_PORTAL}** (or by phone at {CLAIM_PHONE}).")
    w("")
    w("Copy each value into the matching field. Field labels on the portal change, so if "
      "you see a field that isn't covered here, ask rather than guess — and anything marked "
      f"`{NEEDED}` has to be filled in before submitting.")
    w("")

    w("## Claimant")
    w("")
    w(f"- Full name (as on card): {val(cm.get('name'))}")
    w(f"- Eligible Card, last 5 digits: {val(cm.get('card_last5'))}")
    w(f"- Email: {val(cm.get('email'))}")
    w(f"- Phone: {val(cm.get('phone'))}")
    w(f"- Mailing address: {val(cm.get('address'))}")
    w(f"- State: {val(cm.get('state'))}")
    if claim.get("case_number"):
        w(f"- Existing case number: {claim['case_number']}")
    w("")

    w("## Claim and incident")
    w("")
    w("- Claim type: Trip Delay")
    w(f"- Date of loss: {val(d.get('date'))}")
    w(f"- Cause of delay: {CAUSE_PHRASING.get(d.get('covered_loss'), NEEDED)}")
    w(f"- Carrier's stated reason (verbatim): {val(d.get('carrier_stated_reason'))}")
    w(f"- Policy provision relied on: {COVERED_LOSSES.get(d.get('covered_loss'), NEEDED)}")
    w(f"- Total delay to final destination: {fmt_duration(hours) if hours else NEEDED}")
    w("")

    w("## Trip")
    w("")
    w(f"- Confirmation / PNR: {val(trip.get('confirmation_number'))}")
    w(f"- Ticket number(s): {val(trip.get('ticket_numbers'))}")
    w(f"- Carrier: {val(d.get('carrier'))}")
    w(f"- Flight number: {val(d.get('flight_number'))}")
    w(f"- Route: {val(d.get('origin'))} to {val(d.get('destination'))}")
    w(f"- Scheduled departure: {val(d.get('scheduled_departure'))}")
    w(f"- Actual departure: {val(d.get('actual_departure'))}")
    w(f"- Scheduled arrival: {val(d.get('scheduled_arrival'))}")
    w(f"- Actual arrival: {val(d.get('actual_arrival'))}")
    w(f"- Rebooked itinerary: {val(d.get('rebooked_itinerary'), 'n/a')}")
    w(f"- Trip dates: {val(trip.get('trip_start_date'))} to {val(trip.get('trip_end_date'))}")
    w(f"- City of residence: {val(trip.get('residence_city'))}")
    w(f"- Full airfare charged to the Eligible Card: "
      f"{'Yes' if trip.get('transport_fully_charged_to_card') else NEEDED}")
    w("")

    w("## Travelers")
    w("")
    travelers = claim.get("travelers") or []
    if travelers:
        for t in travelers:
            rel = val(t.get("relationship")).replace("_", " ")
            on_card = "ticket on Card Member's card" if t.get("ticket_on_card") else "TICKET NOT ON CARD"
            w(f"- {val(t.get('name'))} — {rel} — {on_card}")
    else:
        w(f"- {NEEDED}")
    w("")

    w("## Expenses claimed")
    w("")
    if schedule["rows"]:
        w("| Date | Vendor | Category | Amount |")
        w("|---|---|---|---|")
        for r in schedule["rows"]:
            w(f"| {val(r.get('date'))} | {val(r.get('vendor'))} | "
              f"{val(r.get('category'), '—')} | {fmt_money(r['amount'])} |")
    else:
        w(f"_{NEEDED} — no expenses recorded._")
    w("")
    w(f"- Total expenses: {fmt_money(schedule['claimed'])}")
    w(f"- Less other benefits received: {fmt_money(schedule['offset_total'])}")
    w(f"- Net loss: {fmt_money(schedule['net'])}")
    w(f"- Benefit limit: {fmt_money(PER_TRIP_CAP)} per Covered Trip")
    w(f"- **Amount claimed: {fmt_money(schedule['payable'])}**")
    w("")

    # Contestable rows stay on the schedule -- removing them silently would misstate what
    # was spent. But they also appear in the description below, so the user should decide
    # to drop them from the claim before filing rather than be surprised by a challenge.
    contestable = [r for r in schedule["rows"]
                   if (r.get("category") or "").strip().lower() in CONTESTABLE_CATEGORIES]
    if contestable:
        w("> **Before you submit:** " + ", ".join(
            f"{val(r.get('vendor'))} ({fmt_money(r['amount'])})" for r in contestable) +
          " will likely be contested as not a 'reasonable additional expense', and these "
          "categories appear in the description below. Consider removing them from "
          "`claim.json` and regenerating — a clean smaller claim is worth more than a "
          "contested larger one.")
        w("")

    w("## Other benefits received")
    w("")
    if schedule["offsets"]:
        for o in schedule["offsets"]:
            w(f"- {val(o.get('source'))}: {fmt_money(o['amount'])}")
    else:
        w("- None. No vouchers, refunds, credits, goodwill payments or statutory "
          "compensation were provided, and no other insurance covers these expenses.")
    w("")

    w("## Reimbursement")
    w("")
    w(f"- Method: {REMITTANCE_LABELS.get(rem.get('method'), val(rem.get('method')))}")
    w(f"- Payee name: {val(rem.get('payee_name')) if rem.get('payee_name') else val(cm.get('name'))}")
    w(f"- Payee address: {val(rem.get('payee_address')) if rem.get('payee_address') else val(cm.get('address'))}")
    w("")

    w("## Description of what happened")
    w("")
    w("Paste into the free-text / incident description box:")
    w("")
    w("> " + build_description(claim, schedule, hours))
    w("")

    w("## Files to upload")
    w("")
    w("Name each file as shown so the uploads line up with the document index. Export "
      "emails as PDF (print-to-PDF keeps the sender and timestamp header) rather than "
      "screenshotting the message body.")
    w("")
    w("| Filename | Document | Status |")
    w("|---|---|---|")
    for filename, description, have in build_manifest(claim, schedule):
        w(f"| `{filename}` | {description} | {'ready' if have else 'NEEDED'} |")
    w("")

    missing = [f for f, _, have in build_manifest(claim, schedule) if not have]
    if missing:
        w(f"**{len(missing)} document(s) still to gather.** Give notice within the 60-day "
          "window regardless — the portal accepts additional uploads against the case "
          "number afterwards, and waiting on one receipt is how claims miss the deadline.")
        w("")
    return "\n".join(out)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("claim_file", help="JSON file describing the claim")
    ap.add_argument("--out", help="write the answer sheet to this path instead of stdout")
    args = ap.parse_args()

    try:
        with open(args.claim_file, encoding="utf-8") as fh:
            claim = json.load(fh)
    except OSError as exc:
        print(f"error: could not read {args.claim_file}: {exc}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(f"error: {args.claim_file} is not valid JSON: {exc}", file=sys.stderr)
        return 2

    findings = Findings()  # answer sheet reports gaps inline; gates belong to the worksheet
    schedule = build_schedule(claim, findings)
    sheet = render(claim, schedule, delay_hours(claim, findings))

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(sheet)
        print(f"answer sheet written to {args.out}")
    else:
        print(sheet)
    return 0


if __name__ == "__main__":
    sys.exit(main())
