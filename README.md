# Travel Insurance Agent

Tooling for preparing credit-card travel insurance claims.

## Skills

### `amex-trip-delay-claim`

Prepares American Express **Trip Delay Insurance** claims — the $500 / 6-hour benefit
underwritten by New Hampshire Insurance Company, an AIG Company, under a Group Policy
issued to American Express Trust.

The skill screens a disruption against the policy's gates before anyone gathers
paperwork, computes the two filing deadlines, builds the expense schedule, chases the
supporting documents, and prepares the answers for filing on AIG's claim portal. It is
built from the official *Guide to Benefits* for this variant;
`references/policy-terms.md` is the transcribed source of truth.

```
.claude/skills/amex-trip-delay-claim/
├── SKILL.md                        workflow, screening gates, judgment notes
├── references/
│   ├── policy-terms.md             operative policy provisions (source of truth)
│   ├── claim-strategy.md           cause mapping, documentation, denial pre-emption
│   └── portal-submission.md        what the AIG form asks for, upload conventions
├── scripts/
│   ├── claim_worksheet.py          deadlines, eligibility gates, expense and cap math
│   └── answer_sheet.py             copy-paste form answers + upload manifest
└── assets/
    ├── intake-checklist.md         question set to send the claimant
    ├── document-request-emails.md  templates for getting a delay statement from the carrier
    └── claim-letter-template.md    narrative scaffold for the claim summary
```

#### Using the scripts directly

Stdlib-only, no dependencies:

```bash
cd .claude/skills/amex-trip-delay-claim
python3 scripts/claim_worksheet.py --template > claim.json   # blank claim file
python3 scripts/claim_worksheet.py claim.json --out worksheet.md
python3 scripts/answer_sheet.py    claim.json --out answers.md
```

`claim_worksheet.py` emits BLOCKER / WARNING / OK / INFO findings and exits non-zero when
the claim fails a policy gate as described — a delay of six hours or less, a cause outside
the four covered ones, a missed notice window, an exhausted claim allowance, and so on.

`answer_sheet.py` turns the same claim file into labelled, copy-pasteable answers for the
portal, a drafted incident description, and a named list of files to upload. Missing
information comes out as `[NEEDED]` rather than a guess.

#### On the claim portal

The skill prepares the answers; the Card Member fills and submits the form themselves.
The submission carries their personal certification that the facts are true, and the
policy forfeits all benefits for material misrepresentation, so that attestation belongs
to the person who knows what happened. The skill deliberately does not automate the
portal, and does not recite a field list it has no verified capture of — it asks what the
form is actually showing and maps the prepared answers onto it.

#### Policy quick reference

| | |
|---|---|
| Benefit | Up to **$500 per Covered Trip** |
| Threshold | Delay of **more than 6 hours** to the destination |
| Frequency | **2 claims** per Eligible Card per 12 consecutive months |
| Covered causes | Inclement weather · Terrorist Action or hijacking · Common Carrier equipment failure · lost or stolen passports/travel documents |
| Notice deadline | **60 days** from the Covered Loss |
| Proof of loss | **180 days** from the loss |
| File by phone | 1-844-933-0648 |
| File online | aig.claimnotify.com/americanexpress |

Amex publishes other trip-delay variants (notably a $300 / 12-hour version). Those
thresholds do not apply here — confirm which Guide governs the card before relying on
these numbers.

## Scope

These materials help assemble accurate, well-documented claims. They do not draft claims
around facts that aren't there: the policy forfeits **all** benefits for material
misrepresentation, so an overstated claim risks more than the amount at stake. Missing
information gets marked `[NEEDED]` rather than filled in.

Nothing here is legal or insurance advice, and it does not replace the Guide to Benefits
or the Group Policy, which govern.
