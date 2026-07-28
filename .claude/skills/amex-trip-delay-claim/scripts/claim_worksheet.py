#!/usr/bin/env python3
"""Eligibility gates, deadline math, and reimbursement schedule for an American Express
Trip Delay Insurance claim (the $500 / 6-hour benefit underwritten by New Hampshire
Insurance Company, an AIG Company).

The arithmetic here is deterministic and easy to get wrong by hand -- particularly the
60-day notice and 180-day proof-of-loss windows, and the order of offset netting versus
the $500 cap. Running it beats doing it in your head.

Usage:
    python3 claim_worksheet.py --template > claim.json
    python3 claim_worksheet.py claim.json
    python3 claim_worksheet.py claim.json --out worksheet.md

Exit codes:
    0  no blockers (warnings may still be present)
    1  at least one BLOCKER -- the claim fails a policy gate as described
    2  the claim file could not be read or parsed

Stdlib only, no third-party dependencies.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta

# --- Policy constants -------------------------------------------------------------
# Sourced from the Guide to Benefits; see references/policy-terms.md.

MIN_DELAY_HOURS = 6          # coverage requires delay of MORE than six hours
PER_TRIP_CAP = 500.00        # $500 per Covered Trip (not per traveler)
MAX_CLAIMS_PER_12_MONTHS = 2
NOTICE_DAYS = 60             # notify Administrator within 60 days of the Covered Loss
PROOF_OF_LOSS_DAYS = 180     # written proof of loss within 180 days of the loss
MAX_TRIP_DAYS = 365          # a Covered Trip may not exceed 365 days away from home

CLAIM_PHONE = "1-844-933-0648"
CLAIM_PORTAL = "aig.claimnotify.com/americanexpress"

COVERED_LOSSES = {
    "inclement_weather": (
        "B.1 Inclement weather, which prevents a reasonable and prudent person from "
        "traveling or continuing on a Covered Trip"
    ),
    "terrorist_action_or_hijacking": "B.2 Terrorist Action or hijacking",
    "equipment_failure": (
        "B.3 A Common Carrier's equipment failure, as documented by the Common Carrier"
    ),
    "lost_or_stolen_documents": "B.4 Lost or stolen passports or travel documents",
}

# Categories the policy names explicitly. Others are allowed ("including but not limited
# to") but get flagged, since "reasonable additional expenses" is the real limit.
NAMED_CATEGORIES = {"meals", "lodging", "toiletries", "medication", "personal_use"}

# Categories that routinely draw denials as not "reasonable additional expenses".
CONTESTABLE_CATEGORIES = {"alcohol", "entertainment", "upgrade", "duty_free", "souvenir"}

RELATIONSHIPS = {"card_member", "family_member", "traveling_companion"}


# --- Finding plumbing -------------------------------------------------------------

class Findings:
    """Collects BLOCKER / WARNING / OK / INFO lines in the order they were raised."""

    def __init__(self) -> None:
        self.items: list[tuple[str, str]] = []

    def blocker(self, msg: str) -> None:
        self.items.append(("BLOCKER", msg))

    def warn(self, msg: str) -> None:
        self.items.append(("WARNING", msg))

    def ok(self, msg: str) -> None:
        self.items.append(("OK", msg))

    def info(self, msg: str) -> None:
        self.items.append(("INFO", msg))

    @property
    def has_blockers(self) -> bool:
        return any(level == "BLOCKER" for level, _ in self.items)

    def by_level(self, level: str) -> list[str]:
        return [m for lvl, m in self.items if lvl == level]


# --- Parsing helpers --------------------------------------------------------------

def parse_date(value, field: str, findings: Findings):
    """Accept YYYY-MM-DD. Returns a date, or None (with a warning) if unusable."""
    if not value:
        return None
    try:
        return datetime.strptime(str(value)[:10], "%Y-%m-%d").date()
    except ValueError:
        findings.warn(f"Could not read `{field}` as a date: {value!r} (expected YYYY-MM-DD).")
        return None


def parse_datetime(value, field: str, findings: Findings):
    """Accept 'YYYY-MM-DD HH:MM' or ISO 8601. Returns a datetime or None."""
    if not value:
        return None
    text = str(value).strip().replace("T", " ")
    for fmt in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(text[: len(fmt) + 2].strip(), fmt)
        except ValueError:
            continue
    findings.warn(f"Could not read `{field}` as a date-time: {value!r} (expected 'YYYY-MM-DD HH:MM').")
    return None


def money(value) -> float:
    try:
        return round(float(value), 2)
    except (TypeError, ValueError):
        return 0.0


def fmt_money(value: float) -> str:
    return f"${value:,.2f}"


def fmt_date(value) -> str:
    return value.isoformat() if isinstance(value, date) else "[NEEDED]"


def fmt_duration(hours: float) -> str:
    total_minutes = int(round(hours * 60))
    return f"{total_minutes // 60}h {total_minutes % 60:02d}m"


# --- Gate checks ------------------------------------------------------------------

def check_delay(claim: dict, findings: Findings):
    """Delay is measured scheduled vs. actual arrival at the FINAL destination."""
    delay = claim.get("delay", {})
    scheduled = parse_datetime(delay.get("scheduled_arrival"), "delay.scheduled_arrival", findings)
    actual = parse_datetime(delay.get("actual_arrival"), "delay.actual_arrival", findings)

    hours = None
    if scheduled and actual:
        hours = (actual - scheduled).total_seconds() / 3600.0
        if hours <= 0:
            findings.blocker(
                f"Actual arrival ({actual}) is not after scheduled arrival ({scheduled}); "
                "no delay is recorded. Check the dates -- an overnight delay often means "
                "the actual arrival lands on the following day."
            )
        elif hours <= MIN_DELAY_HOURS:
            findings.blocker(
                f"Delay to the final destination is {fmt_duration(hours)}. Coverage requires "
                f"MORE than {MIN_DELAY_HOURS} hours, so exactly 6:00 does not qualify."
            )
        else:
            findings.ok(
                f"Delay to the final destination is {fmt_duration(hours)}, over the "
                f"{MIN_DELAY_HOURS}-hour threshold."
            )
    elif delay.get("delay_hours") is not None:
        hours = float(delay["delay_hours"])
        if hours <= MIN_DELAY_HOURS:
            findings.blocker(
                f"Stated delay of {fmt_duration(hours)} does not exceed {MIN_DELAY_HOURS} hours."
            )
        else:
            findings.ok(f"Stated delay of {fmt_duration(hours)} exceeds {MIN_DELAY_HOURS} hours.")
        findings.warn(
            "Delay taken from `delay.delay_hours`. Supply scheduled and actual arrival "
            "times instead -- the adjuster will recompute from the itinerary."
        )
    else:
        findings.blocker(
            "No delay duration available. Provide `delay.scheduled_arrival` and "
            "`delay.actual_arrival` for the final destination."
        )
    return hours


def check_cause(claim: dict, findings: Findings):
    delay = claim.get("delay", {})
    cause = delay.get("covered_loss")
    stated = (delay.get("carrier_stated_reason") or "").strip()

    if cause in COVERED_LOSSES:
        findings.ok(f"Cause mapped to {COVERED_LOSSES[cause]}.")
    elif cause:
        findings.blocker(
            f"`delay.covered_loss` = {cause!r} is not one of the four Covered Losses "
            f"({', '.join(sorted(COVERED_LOSSES))}). The policy has no catch-all cause."
        )
    else:
        findings.blocker(
            "No `delay.covered_loss` set. Map the carrier's stated reason to one of: "
            f"{', '.join(sorted(COVERED_LOSSES))}."
        )

    if not stated:
        findings.warn(
            "No `delay.carrier_stated_reason` recorded. The carrier's own wording is the "
            "evidence the cause rests on -- capture it verbatim."
        )
    if cause == "equipment_failure" and stated:
        findings.info(
            "Equipment failure must be 'documented by the Common Carrier' -- the carrier "
            "statement needs to name the mechanical cause, not just confirm a delay."
        )

    if delay.get("known_before_departure") is True:
        findings.blocker(
            "The cause was known or public before departure. Covered Losses made known to "
            "the traveler prior to departure are excluded."
        )
    elif delay.get("known_before_departure") is None:
        findings.warn(
            "`delay.known_before_departure` not answered. Advance knowledge of the cause is "
            "an outright exclusion, so the adjuster will ask."
        )
    return cause


def check_trip(claim: dict, findings: Findings):
    trip = claim.get("trip", {})

    if trip.get("round_trip") is False:
        findings.blocker(
            "Trip is not round-trip. A Covered Trip must begin and end by Common Carrier at "
            "the city of departure (one-way tickets may be combined to form one, though)."
        )
    elif trip.get("round_trip") is None:
        findings.warn("`trip.round_trip` not answered; a Covered Trip must be round-trip travel.")

    if trip.get("transport_fully_charged_to_card") is False:
        findings.blocker(
            "The full Common Carrier fare was not charged to the Eligible Card. The policy "
            "allows card, or card plus points on that card or frequent-flyer "
            "certificates/vouchers/coupons/discounts -- nothing else."
        )
    elif trip.get("transport_fully_charged_to_card") is None:
        findings.warn(
            "`trip.transport_fully_charged_to_card` not answered -- this is the requirement "
            "most often failed when travel was part-paid from another source."
        )

    start = parse_date(trip.get("trip_start_date"), "trip.trip_start_date", findings)
    end = parse_date(trip.get("trip_end_date"), "trip.trip_end_date", findings)
    if start and end:
        days = (end - start).days
        if days > MAX_TRIP_DAYS:
            findings.blocker(
                f"Trip spans {days} days, over the {MAX_TRIP_DAYS}-day Covered Trip limit."
            )
        elif days < 0:
            findings.warn("Trip end date precedes the start date; check `trip` dates.")
        else:
            findings.ok(f"Trip length {days} days, within the {MAX_TRIP_DAYS}-day limit.")

    if not trip.get("residence_city"):
        findings.warn(
            "`trip.residence_city` missing. A Covered Trip must be travel away from the "
            "traveler's city of residence."
        )
    return start, end


def check_claim_count(claim: dict, findings: Findings):
    count = claim.get("claims_filed_last_12_months")
    if count is None:
        findings.warn(
            "`claims_filed_last_12_months` not answered. The card is limited to "
            f"{MAX_CLAIMS_PER_12_MONTHS} claims per 12 consecutive months."
        )
    elif count >= MAX_CLAIMS_PER_12_MONTHS:
        findings.blocker(
            f"{count} claims already filed on this card in the last 12 months; the limit is "
            f"{MAX_CLAIMS_PER_12_MONTHS} per 12 consecutive month period."
        )
    else:
        findings.ok(
            f"{count} of {MAX_CLAIMS_PER_12_MONTHS} claims used on this card in the last 12 months."
        )


def check_deadlines(claim: dict, findings: Findings):
    """Both windows run from the date of the Covered Loss."""
    loss_date = parse_date(claim.get("delay", {}).get("date"), "delay.date", findings)
    today = parse_date(claim.get("as_of_date"), "as_of_date", findings) or date.today()

    if not loss_date:
        findings.blocker("No `delay.date`. Both filing deadlines run from the date of the loss.")
        return None, None, None

    notice_due = loss_date + timedelta(days=NOTICE_DAYS)
    proof_due = loss_date + timedelta(days=PROOF_OF_LOSS_DAYS)

    notice_date = parse_date(claim.get("notice_date"), "notice_date", findings)
    if notice_date:
        if notice_date <= notice_due:
            findings.ok(
                f"Notice given {fmt_date(notice_date)}, inside the {NOTICE_DAYS}-day window "
                f"(due {fmt_date(notice_due)})."
            )
        else:
            findings.blocker(
                f"Notice given {fmt_date(notice_date)}, after the {NOTICE_DAYS}-day deadline of "
                f"{fmt_date(notice_due)}. The policy says a late-noticed claim may not be honored."
            )
    else:
        days_left = (notice_due - today).days
        if days_left < 0:
            findings.blocker(
                f"The {NOTICE_DAYS}-day notice deadline ({fmt_date(notice_due)}) has passed and "
                "no notice is recorded. Notify immediately and expect the late notice to be raised."
            )
        elif days_left <= 10:
            findings.warn(
                f"Only {days_left} day(s) left to give notice (due {fmt_date(notice_due)}). "
                f"Call {CLAIM_PHONE} or file at {CLAIM_PORTAL} now -- documents can follow later."
            )
        else:
            findings.ok(f"{days_left} days left to give notice (due {fmt_date(notice_due)}).")

    proof_days_left = (proof_due - today).days
    if proof_days_left < 0:
        findings.warn(
            f"The {PROOF_OF_LOSS_DAYS}-day proof-of-loss deadline ({fmt_date(proof_due)}) has "
            "passed. Late proof is excused only where it was not reasonably possible to file in "
            "time, and never beyond one year absent legal incapacity."
        )
    else:
        findings.ok(
            f"{proof_days_left} days left to furnish written proof of loss (due {fmt_date(proof_due)})."
        )
    return loss_date, notice_due, proof_due


def check_travelers(claim: dict, findings: Findings):
    travelers = claim.get("travelers") or []
    if not travelers:
        findings.warn("No travelers listed. Each Eligible Traveler should be named in the packet.")
        return
    for i, t in enumerate(travelers):
        who = t.get("name") or f"traveler #{i + 1}"
        rel = t.get("relationship")
        if rel not in RELATIONSHIPS:
            findings.warn(
                f"{who}: relationship {rel!r} is not one of {', '.join(sorted(RELATIONSHIPS))}. "
                "Only the Card Member, Family Members, and Traveling Companions are Eligible Travelers."
            )
        if t.get("ticket_on_card") is False:
            findings.warn(
                f"{who}: ticket was not purchased on the Card Member's Eligible Card, so they are "
                "likely not an Eligible Traveler and their expenses should come off the schedule."
            )
    findings.info(
        f"{len(travelers)} traveler(s) on this trip. The {fmt_money(PER_TRIP_CAP)} limit is per "
        "Covered Trip, not per traveler -- they share one ceiling."
    )


# --- Expense schedule -------------------------------------------------------------

def build_schedule(claim: dict, findings: Findings):
    """Split expenses into claimable and excluded, and total them."""
    commercial = bool(claim.get("card_member", {}).get("commercial_card"))
    rows, excluded = [], []

    for i, e in enumerate(claim.get("expenses") or []):
        label = e.get("vendor") or f"expense #{i + 1}"
        amount = money(e.get("amount"))
        category = (e.get("category") or "").strip().lower()
        reasons = []

        if amount <= 0:
            reasons.append("no amount recorded")
        if e.get("paid_before_trip") is True:
            reasons.append("paid before the Covered Trip began (excluded outright)")
        if commercial and e.get("employer_reimbursable") is False:
            reasons.append("commercial card purchase not authorized/reimbursable by employer")

        if reasons:
            excluded.append({**e, "amount": amount, "reasons": reasons})
            findings.warn(f"{label} ({fmt_money(amount)}) excluded: {'; '.join(reasons)}.")
            continue

        if category in CONTESTABLE_CATEGORIES:
            findings.warn(
                f"{label} ({fmt_money(amount)}) is categorised {category!r}, which adjusters "
                "routinely contest as not a 'reasonable additional expense'. Consider dropping "
                "it -- a clean smaller claim beats a contested larger one."
            )
        elif category and category not in NAMED_CATEGORIES:
            findings.info(
                f"{label}: category {category!r} is outside the categories the policy names. "
                "Allowed if genuinely reasonable and additional, but justify it in the narrative."
            )
        if e.get("charged_to_card") is False:
            findings.warn(
                f"{label}: not charged to the Eligible Card. Still claimable, but proof-of-loss "
                "asks for your charge receipt, so keep the alternative receipt."
            )
        if not e.get("date"):
            findings.warn(f"{label}: no date recorded. Every expense must fall inside the delay window.")

        rows.append({**e, "amount": amount})

    claimed = round(sum(r["amount"] for r in rows), 2)
    offsets = [{**o, "amount": money(o.get("amount"))} for o in (claim.get("offsets") or [])]
    offset_total = round(sum(o["amount"] for o in offsets), 2)

    if not offsets:
        findings.warn(
            "No offsets recorded. Confirm affirmatively that the carrier provided no vouchers, "
            "refunds, credits, goodwill payments or statutory compensation -- coverage is "
            "secondary to all of it, and an undisclosed offset risks the fraud clause."
        )

    net = round(max(claimed - offset_total, 0.0), 2)
    payable = round(min(net, PER_TRIP_CAP), 2)

    if net > PER_TRIP_CAP:
        findings.info(
            f"Net loss {fmt_money(net)} exceeds the per-trip cap; claim is capped at "
            f"{fmt_money(PER_TRIP_CAP)}."
        )
    if payable <= 0:
        findings.warn("Nothing payable after offsets -- there may be no claim worth filing.")

    return {
        "rows": rows,
        "excluded": excluded,
        "claimed": claimed,
        "offsets": offsets,
        "offset_total": offset_total,
        "net": net,
        "payable": payable,
    }


# --- Rendering --------------------------------------------------------------------

def render(claim: dict, findings: Findings, schedule: dict, hours, cause,
           loss_date, notice_due, proof_due) -> str:
    cm = claim.get("card_member", {})
    trip = claim.get("trip", {})
    out: list[str] = []
    w = out.append

    w("# Trip Delay Claim Worksheet")
    w("")
    w("American Express Trip Delay Insurance — $500 / 6-hour benefit")
    w("Underwriter: New Hampshire Insurance Company, an AIG Company")
    w("")
    w(f"Generated: {date.today().isoformat()}")
    w("")

    w("## Claimant")
    w("")
    w(f"- Card Member: {cm.get('name') or '[NEEDED]'}")
    w(f"- Eligible Card (last 5): {cm.get('card_last5') or '[NEEDED]'}")
    w(f"- Contact: {cm.get('email') or '[NEEDED]'} / {cm.get('phone') or '[NEEDED]'}")
    if cm.get("state"):
        w(f"- State: {cm['state']}")
        if str(cm["state"]).strip().upper() in {"WA", "WASHINGTON"}:
            w("  - Washington resident: the Guide to Benefits controls over the Group Policy "
              "in a conflict.")
    if cm.get("commercial_card"):
        w("- Commercial card: expenses not authorized and reimbursable by the employer are excluded.")
    w("")

    w("## Trip and delay")
    w("")
    w(f"- Residence city: {trip.get('residence_city') or '[NEEDED]'}")
    w(f"- Trip dates: {trip.get('trip_start_date') or '[NEEDED]'} to "
      f"{trip.get('trip_end_date') or '[NEEDED]'}")
    w(f"- Date of Covered Loss: {fmt_date(loss_date)}")
    w(f"- Delay to final destination: {fmt_duration(hours) if hours else '[NEEDED]'}")
    w(f"- Covered Loss provision: {COVERED_LOSSES.get(cause, '[NOT ESTABLISHED]')}")
    stated = claim.get("delay", {}).get("carrier_stated_reason")
    w(f"- Carrier's stated reason: {stated or '[NEEDED]'}")
    w("")

    w("## Deadlines")
    w("")
    w(f"- Notice to Administrator (60 days): **{fmt_date(notice_due)}** — "
      f"call {CLAIM_PHONE} or file at {CLAIM_PORTAL}")
    w(f"- Written proof of loss (180 days): **{fmt_date(proof_due)}**")
    w("")

    w("## Expense schedule")
    w("")
    if schedule["rows"]:
        w("| # | Date | Vendor | Category | Amount | On card |")
        w("|---|---|---|---|---|---|")
        for i, r in enumerate(schedule["rows"], 1):
            on_card = "yes" if r.get("charged_to_card") is not False else "no"
            w(f"| {i} | {r.get('date') or '[NEEDED]'} | {r.get('vendor') or '[NEEDED]'} | "
              f"{r.get('category') or '—'} | {fmt_money(r['amount'])} | {on_card} |")
    else:
        w("_No claimable expenses recorded._")
    w("")
    w(f"- Total expenses claimed: **{fmt_money(schedule['claimed'])}**")
    if schedule["offsets"]:
        for o in schedule["offsets"]:
            w(f"- Less offset — {o.get('source') or 'unspecified'}: −{fmt_money(o['amount'])}")
    else:
        w("- Less offsets: none reported")
    w(f"- Net loss after offsets: **{fmt_money(schedule['net'])}**")
    w(f"- Per-trip cap: {fmt_money(PER_TRIP_CAP)}")
    w(f"- **Amount claimed: {fmt_money(schedule['payable'])}**")
    w("")

    if schedule["excluded"]:
        w("### Excluded from the schedule")
        w("")
        for e in schedule["excluded"]:
            w(f"- {e.get('vendor') or 'unnamed'} ({fmt_money(e['amount'])}) — "
              f"{'; '.join(e['reasons'])}")
        w("")

    w("## Findings")
    w("")
    for level in ("BLOCKER", "WARNING", "OK", "INFO"):
        msgs = findings.by_level(level)
        if not msgs:
            continue
        w(f"### {level}")
        w("")
        for m in msgs:
            w(f"- {m}")
        w("")

    w("## Proof-of-loss documents required")
    w("")
    w("- [ ] Statement from the Common Carrier that the Covered Trip was delayed")
    w("- [ ] Your charge receipt")
    w("- [ ] Copies of your Common Carrier tickets")
    w("- [ ] Receipts for travel expenses")
    w("- [ ] Anything else the insurer reasonably requests")
    w("")
    return "\n".join(out)


TEMPLATE = {
    "as_of_date": None,
    "card_member": {
        "name": "", "card_last5": "", "email": "", "phone": "",
        "address": "", "state": "", "commercial_card": False,
    },
    "claims_filed_last_12_months": 0,
    "trip": {
        "residence_city": "",
        "round_trip": True,
        "purchase_date": "YYYY-MM-DD",
        "trip_start_date": "YYYY-MM-DD",
        "trip_end_date": "YYYY-MM-DD",
        "transport_fully_charged_to_card": True,
        "payment_notes": "",
        "confirmation_number": "",
        "ticket_numbers": "",
    },
    "delay": {
        "date": "YYYY-MM-DD",
        "covered_loss": "equipment_failure",
        "carrier_stated_reason": "",
        "carrier": "",
        "flight_number": "",
        "origin": "",
        "destination": "",
        "scheduled_departure": "YYYY-MM-DD HH:MM",
        "actual_departure": "YYYY-MM-DD HH:MM",
        "scheduled_arrival": "YYYY-MM-DD HH:MM",
        "actual_arrival": "YYYY-MM-DD HH:MM",
        "known_before_departure": False,
        "rebooked_itinerary": "",
    },
    "travelers": [
        {"name": "", "relationship": "card_member", "ticket_on_card": True},
    ],
    "expenses": [
        {
            "date": "YYYY-MM-DD", "vendor": "", "category": "meals", "amount": 0.0,
            "charged_to_card": True, "paid_before_trip": False, "employer_reimbursable": None,
        },
    ],
    "offsets": [],
    "notice_date": None,
    "case_number": "",
    "remittance": {"method": "statement_credit", "payee_name": "", "payee_address": ""},
}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("claim_file", nargs="?", help="JSON file describing the claim")
    ap.add_argument("--out", help="write the worksheet to this path instead of stdout")
    ap.add_argument("--template", action="store_true", help="print a blank claim file and exit")
    args = ap.parse_args()

    if args.template:
        print(json.dumps(TEMPLATE, indent=2))
        return 0

    if not args.claim_file:
        ap.error("a claim file is required (or use --template)")

    try:
        with open(args.claim_file, encoding="utf-8") as fh:
            claim = json.load(fh)
    except OSError as exc:
        print(f"error: could not read {args.claim_file}: {exc}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(f"error: {args.claim_file} is not valid JSON: {exc}", file=sys.stderr)
        return 2

    findings = Findings()
    hours = check_delay(claim, findings)
    cause = check_cause(claim, findings)
    check_trip(claim, findings)
    check_claim_count(claim, findings)
    loss_date, notice_due, proof_due = check_deadlines(claim, findings)
    check_travelers(claim, findings)
    schedule = build_schedule(claim, findings)

    worksheet = render(claim, findings, schedule, hours, cause, loss_date, notice_due, proof_due)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as fh:
            fh.write(worksheet)
        print(f"worksheet written to {args.out}")
    else:
        print(worksheet)

    if findings.has_blockers:
        print(
            f"\n{len(findings.by_level('BLOCKER'))} blocker(s) found -- the claim fails a policy "
            "gate as described. Resolve or disclose before building a packet.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
