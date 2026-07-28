# Filing on aig.claimnotify.com/americanexpress

How to get a prepared claim into AIG's portal with the fewest round trips.

## The boundary that matters

Prepare the answers and the files; **the Card Member fills and submits the form
themselves**. Two reasons, and both are worth stating to the user if they ask you to just
do it:

1. The portal is an authenticated account tied to their card, and the submission carries
   a personal certification that the information is true. That certification is theirs to
   make — the policy forfeits *all* benefits for material misrepresentation, so the person
   attesting needs to be the person who knows the facts.
2. Nothing is gained by automating it. The slow part of a claim is assembling documents
   and getting the carrier's delay statement, not typing into fields.

So the deliverable is an answer sheet they paste from and a folder of correctly named
files they upload. Don't drive the portal with browser automation.

## Don't guess at the form

The portal's screens and field labels change, and this skill has no verified capture of
them. Rather than reciting a field list from memory — which produces confident wrong
instructions and wastes the user's time — work from what they can see:

> Ask the user to open the portal and tell you the section headings or field labels in
> front of them (a screenshot, a paste, or just a list). Then map the prepared answers
> onto those exact fields.

The answer sheet is organised by the information any claim form for this benefit needs,
so mapping is usually mechanical. If a field appears that the answer sheet doesn't cover,
ask the user for the fact rather than inferring it.

## The information these forms ask for

`scripts/answer_sheet.py` generates all of this from `claim.json` as labelled,
copy-pasteable lines.

**Claimant** — full name as on the card, Eligible Card last 5, email, phone, mailing
address, relationship to the cardholder if the person filing isn't the Card Member.

**Claim type and incident** — trip delay; date of loss; a short factual description of
what happened; the cause of the delay.

**Trip** — booking/confirmation (PNR), ticket numbers, carrier(s), flight numbers,
origin and destination, scheduled vs. actual departure and arrival, trip start and end
dates, total delay.

**Travelers** — each person claimed for, their relationship, and confirmation their
ticket was purchased on the Card Member's card.

**Expenses** — itemized rows with date, vendor, category, currency and amount, plus the
total. Portals typically want one row per receipt, matching the uploaded files.

**Other benefits received** — vouchers, refunds, credits, goodwill payments, statutory
compensation, other insurance. Answer this affirmatively even when the answer is "none".

**Remittance** — how reimbursement should arrive (statement credit, check, direct
deposit) and the payee name and address.

## The free-text description box

This is where people stall. Keep it to three or four sentences that hit the four things
an adjuster is checking, in order: what was delayed, how long, why, and what it cost.

> On 10 July 2026, Delta flight 412 from JFK to LAX, scheduled to arrive 18:00, arrived
> at 07:30 on 11 July — a delay of 13 hours 30 minutes. Delta attributed the delay to an
> aircraft mechanical issue (aircraft out of service), confirmed in the attached airline
> notification. As a result I incurred $375.35 in additional expenses for overnight
> lodging, meals and toiletries. Delta provided a $24.00 meal voucher, which is deducted
> from the amount claimed.

No argument, no adjectives, no appeal to fairness. The document set makes the case.

## Documents to upload

The policy names four categories of proof of loss. Map each to something concrete the
user actually has:

| Policy requirement | What to upload |
|---|---|
| Statement from the Common Carrier that the trip was delayed | Airline delay/cancellation email or SMS; app status screenshot showing scheduled vs. actual and the reason; written confirmation from customer relations |
| Your charge receipt | Amex statement page or transaction detail showing the airfare charge on the Eligible Card |
| Copies of your Common Carrier tickets | Booking confirmation / e-ticket email showing passengers, fare and ticket numbers; plus the rebooking confirmation |
| Receipts for travel expenses | One receipt per schedule row — emailed receipts or legible photos |
| (Offsets — not a listed requirement, but disclose) | Any voucher, refund or compensation email from the carrier |

**Emails are the best evidence here** because they carry a timestamp and a sender the
adjuster can see. Ask the user to export the originals as PDF (print-to-PDF from the mail
client keeps the header block) rather than screenshotting the body. Specifically ask for:

- the airline's delay or cancellation notification email or SMS
- the rebooking confirmation email
- the original booking confirmation / e-ticket email
- any receipt emails from hotels or restaurants
- any email offering a voucher, refund, credit or goodwill payment

If the airline never sent a written reason, `assets/document-request-emails.md` has a
request template to send customer relations. It's worth sending even if it takes a
couple of weeks — the 180-day proof window has room, and a carrier statement naming the
cause is what turns a contestable claim into a clean one.

## File preparation

Adjusters work through uploads in order, and a tidy set gets processed faster than a
pile of `IMG_4471.jpeg`:

- One document per file. PDF where possible; JPG/PNG for receipt photos.
- Name files with the index number from `document-index.md`:
  `01-carrier-delay-statement.pdf`, `02-charge-receipt.pdf`,
  `03-tickets-booking-confirmation.pdf`, `04-receipt-airport-hilton.pdf`, …
- Make sure amounts, dates and vendor names are legible; re-shoot rather than upload a
  blurry receipt.
- Redact unrelated transactions on statement pages, but leave the airfare charge, the
  cardholder name and the last digits visible — those are the point of the document.
- Keep the originals. Adjusters routinely ask for an unredacted or higher-resolution copy.

## After submission

- Note the case number the portal issues; it's needed for every later upload.
- The same portal handles additional documentation and status checks, so an incomplete
  first submission is recoverable — **give notice within the 60 days and upload the rest
  as it arrives** rather than holding the whole claim for one missing receipt.
- Expect weeks, not days. Tell the user this so they don't file a duplicate claim and
  spend their second slot for the 12-month period.
- If AIG requests more information, answer only what's asked, and re-check that the new
  material stays consistent with what was already filed.
