# Decision Log — Catalog research moves to one dossier per bank, then per program

**Date:** 2026-11-22
**Area:** product / backend (seed catalog process)

## Context

The user said the research and the progress felt disconnected. They were: a single catalog fact could live in six places with nothing linking them:

- the issuer's PDF
- a research note
- staged YAML
- the seed row
- a "parked" list inside a decision log
- a tracker bullet

There was no way to answer "how complete is HDFC?" short of reading all six.

The cost was real. The HDFC Infinia Reward Points T&C and the MITC were saved on 2026-11-16, yet they state grocery, utility and insurance caps, per-statement caps, a monthly transfer cap and two ₹-per-point values that never reached the seeds. The verification pass on 2026-11-16 was scoped to the rows already flagged, so everything else went into a "parked" list in that decision log.

## Decisions

1. **Research runs one unit at a time, banks first, then loyalty programs.** This is the user's proposal.
   - Banks: HDFC → Axis → HSBC → Amex → SBI.
   - Programs: ordered by how many of our currencies reach them. KrisFlyer first, then Air India Maharaja Club.
   - A bank is finished before the next one starts.
2. **Each unit has exactly one file, its dossier, under `docs/research/coverage/`.**
   - The dossier lists the unit's sources, plus a fixed checklist of every field we care about. Each row has a status mark and a citation (file plus page or clause).
   - The process and the checklist are in `docs/research/coverage/README.md`.
3. **A fact is owned by whoever publishes it.**
   - The bank dossier owns the outbound transfer table (ratio, minimum, fee, cap, timing), because the bank publishes it.
   - Program dossiers link to those rows instead of researching them again. This is how the program phase reuses the bank phase.
4. **"Verified" and "issuer-sourced" are now kept apart.**
   - The 🟡 mark is for rows the seeds treat as verified whose only source is a blog or aggregator.
   - The first pass found that 6 of the 7 HDFC transfer links are in this state: pointsmath.com only.
   - Closing a bank means it has no 🟡 rows and no ❓ rows left.
5. **Open findings live only in the dossier.**
   - Decision logs stop carrying "parked" lists.
   - The tracker carries one line per dossier.
   - Older research files stay where they are, with a pointer to the dossier that absorbed them.
6. **Seeds are still the engine's only source of truth.**
   - A dossier never feeds the engine directly. Its 📥 *ready to seed* rows become a seed batch, which gets the existing line-by-line review, `validate_catalog()` run and DB-reload-before-deploy order.
7. **HDFC's first pass is done** (`issuers/hdfc.md`). Extracted from the MITC v4.18, the Infinia Reward Points T&C and SmartBuy offer 15282. It found:
   - **Seed batch 1, ready for review:** 6 groceries and utilities cap rows across the three cards, and 4 flags that can be cleared from issuer text.
   - **Four sources still needed:** HDFC's own transfer page, the Diners Club Black Metal T&C, the Regalia Gold T&C, and the SmartBuy page after 30-11-2026.
   - **The first two sourced ₹-per-point figures:** ₹1.00 on SmartBuy for Infinia and DCB, and ₹0.15 cashback for Regalia Gold.
   - **A monthly transfer cap our schema cannot hold:** Infinia's 1,50,000 RP a month, shared between flights, hotels and air-miles transfers.

## Not done (deferred)

- ~~**Seed batch 1 is not applied.**~~ Applied the same day; see the update below.
- **Week 47's Session 4 (the Listed tier) is not done** and moves to the tracker's Next up. Session 3 (goal-engine enforcement) was being finished in a parallel session the same day.
- **Schema gaps are recorded once, in the HDFC dossier, and not designed here:**
  - spend categories for insurance, rent, government and wallet payments
  - per-statement point caps
  - per-card monthly transfer caps
  - voucher milestones
  - earning-block rounding
  - a retention-rule field
  - a place for ₹-per-point valuations
- **Avios multi-hop routing** (from `hdfc-transfer-partner-infographics-v1.md` §3) is still an open design question. It belongs to the program phase.

## Update, same day: HDFC seed batch 1 applied

The user confirmed that the data in the HDFC PDFs is verified, and asked for everything to be applied and committed.

1. **D1 decided, option A.** HDFC never says how its 12-month fee-waiver window lines up with the renewal. That is treated as the issuer being silent, not as unknown data, and the 3 fee-waiver flags are cleared. The conditions text already warns that counts near the window's start may differ by a few days.
2. **D2 decided as recommended.** The 6 transfer ratios that rest only on pointsmath.com stay unflagged until HDFC's own transfer page (N1) is in hand. If it can't be found, they get flagged then.
3. **Seed batch 1:**
   - Groceries and utilities rows, capped at 2,000 points a month, on all three cards. Spend above the cap earns nothing.
   - All 7 HDFC flags cleared.
   - Three rows re-cited to HDFC's own documents.
   - Catalog `cat-eda2f5df6edd` → `cat-55c2f1f93095`. Flagged rows: 23 → 16.
4. **Tests that used HDFC's flags as their example** (Regalia Gold's currency, the HDFC fee waivers) were re-pointed to rows that are still flagged, mostly Atlas → KrisFlyer, or given a pinned flag set. None was loosened. A new golden test checks that the smooth seeded rate never exceeds HDFC's 2,000-point cap.
5. **Effect:** Regalia Gold's transfers are back in Best Card and in goal plans. Their ratios are still pointsmath's (D2).
