# Catalog coverage: one file per bank, then one per program

**Started:** 2026-11-22 · **Decision log:** [`../../decisions/2026-11-22-coverage-dossiers.md`](../../decisions/2026-11-22-coverage-dossiers.md)

## Why this exists

Before this, one fact could be spread across six places:

- the issuer's PDF (`docs/TnC-docs/`)
- a research note (`docs/research/*.md`)
- staged YAML (`docs/research/data/`)
- the seed row (`backend/seeds/catalog/`)
- a "parked" list inside a decision log
- a bullet in the tracker's "Next up"

Nothing tied them together, so you could not answer "how much of HDFC do we actually have?" without reading all six. Some findings never reached the seeds: the HDFC T&C we saved on 16 Nov states grocery, utility and insurance caps that the catalog still doesn't have.

**The fix:** research is done one unit at a time, and each unit has exactly one file, called a dossier. The dossier is where every finding lands, with its source, its status, and whether it has reached the seeds.

## The order

**Phase A: banks.** Finish one before starting the next.

| # | Issuer | Cards | Dossier | Status |
|---|---|---|---|---|
| 1 | HDFC | Infinia Metal, Diners Club Black Metal, Regalia Gold | [`issuers/hdfc.md`](issuers/hdfc.md) | **Open.** Seed batch 1 applied 2026-11-22; no flagged rows left. Waiting on 4 sources (N1–N4) |
| 2 | Axis | Atlas, Magnus for Burgundy | [`issuers/axis.md`](issuers/axis.md) | **Open, 1 flag.** Seed batches 1 and 2 done 2026-12-04, using Axis's Travel EDGE transfer T&C and both 2027 notices. Every Axis transfer row is cleared, at the 2027 ratios (Atlas 2:1, Burgundy 5:2). Burgundy's card row stays flagged for eligibility (A4). Waiting on N2 (eligibility), N3 (lounge) and N5 (fee) |
| 3 | HSBC | TravelOne | — | Not started |
| 4 | Amex | Platinum Travel, Platinum Charge | — | Not started |
| 5 | SBI | Cashback (the no-transfer contrast card) | — | Not started. Small |

**Phase B: loyalty programs.** These start after Phase A. The order comes from Phase A's transfer tables: a program reached by more of our currencies goes first. Today that is **KrisFlyer** (6 of our 7 currencies reach it), then **Air India Maharaja Club**. After those, the programs Phase A turns up (Turkish, Avianca, Flying Blue, the Avios group).

## Who owns which fact

The rule is simple: **a fact is owned by whoever publishes it.**

- **Bank dossier.** Everything the bank publishes:
  - fees and fee waivers
  - earn rates, caps and exclusions
  - milestones
  - currency rules (expiry, redemption values, redemption caps)
  - lounge access
  - **the outbound transfer table** (bank → program: ratio, minimum, fee, cap, timing). The bank publishes the ratio, so the bank's dossier owns it.
- **Program dossier.** Everything the program publishes:
  - award prices from India, zones and cabins
  - taxes and surcharges
  - booking rules
  - onward transfers (for example Accor → airlines)
  - the inbound transfers: **linked from the bank dossiers, never researched again.** That is how Phase B reuses Phase A.

## The loop for one dossier

1. **Collect sources.** You save the issuer's own documents into `docs/TnC-docs/<Issuer>/`. They are never committed, because the repo is public. The dossier lists each document with its version and date. A source we still need is a line under *Sources we still need*.
2. **Extract.** Claude reads every source and fills the checklist below. Every row gets a status and a citation: file plus page or clause.
3. **Seed batch.** Every row marked 📥 *ready to seed* becomes one seed change. You review it line by line, `validate_catalog()` and the tests run, and the live database is reloaded before the backend is deployed.
4. **Close.** A bank is **closed** when no row is ❓ or 🟡. Every row must be ✅, ⛔, or 📥 with a named schema gap. Then the next bank starts.

## Status legend

| Mark | Meaning |
|---|---|
| ✅ | In the seeds, and the bank's or program's own document says so. |
| 🟡 | In the seeds and treated as verified, but the only source is a third party (a blog or aggregator). Needs an issuer source. |
| 🚩 | In the seeds with `needs_verification: true`. Not used for recommendations. |
| 📥 | Stated by the issuer, but **not in the seeds yet**. The row says whether it is *ready to seed* or blocked by a *schema gap*. |
| ❓ | We don't know. A source is needed. |
| ⛔ | The issuer's documents don't state it. That is a finding, not a gap: we model it conservatively or show nothing. |

## Where unresolved findings go

- **Open items live only in the dossier.** A decision log records *why* something was decided; it no longer carries "parked" lists. The tracker carries one line per dossier, for example "HDFC: 9 open".
- The older research files stay where they are. Once a dossier has absorbed one, that file gets a pointer at the top to the dossier.

## The checklist

### Per card
1. Fees: joining and annual, fee waiver (threshold, window, exclusions), retention rules
2. Earn: base rate, earning block (₹150 or ₹200) and rounding, accelerated categories (portal-gated or not)
3. Caps: per-category caps, per-statement caps, what spend above a cap earns
4. Exclusions: categories that earn nothing
5. Milestones: spend bonuses (points or vouchers)
6. Lounge: domestic and international, program, visits, spend gate, guests, enrollment, charges
7. Informational: forex markup, fuel surcharge waiver

### Per currency
Expiry, inactivity and closure rules, redemption options with their **₹-per-point value**, redemption caps, redemption fees.

### Per transfer link (in the bank dossier)
Program, ratio for each tier, minimum, fee, cap (and whether it is per month or per year, per card or per currency), processing time. Also: is the program already in the catalog?

### Per program (Phase B)
Inbound links (linked from the bank dossiers), award chart or pricing for India-origin routes and cabins, taxes and surcharges, partner awards, stopovers, holds and cancellation, onward transfers, and a sourced ₹-per-mile value if one exists.
