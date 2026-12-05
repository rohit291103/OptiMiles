# OptiMiles — Weekly Goals

This file holds the plan for the current week: one goal, split into about four build sessions of roughly an hour each. It sits between two other docs:

- [`tracker.md`](tracker.md) is the current state of the whole project (what is built, what is next).
- [`decisions/`](decisions/) records *why* things were decided, and is never rewritten.
- This file says which slice of the tracker's "Next up" we are building this week, and what "done" looks like for each session.

**How it is maintained** (by the `tracker-sync` skill, alongside the tracker):

- **Start of a session:** read the current week and pick up the next unchecked session.
- **End of a session:** tick its *Done when* boxes, note anything that slipped under that session, and refresh the tracker as usual.
- **End of the week:** add one line to *Past weeks* (goal, outcome, what carried over), then replace the plan with next week's. The full detail of a finished week lives in git and the decision logs, not here.

---

## Week 49 · 30 Nov–6 Dec 2026 — "One Bank at a Time" (carried over from Week 48)

**Goal:** HDFC is **closed** and Axis is well under way. Every fact we hold about these banks sits in one dossier with its source and status, and the seeds match it.

**Why this is the goal:** research and progress had drifted apart. The same fact could sit in six places, and HDFC documents saved on 16 Nov still hold caps that never reached the seeds. From now on research runs one bank at a time (HDFC → Axis → HSBC → Amex → SBI), then one loyalty program at a time, starting with KrisFlyer. Process: [`research/coverage/README.md`](research/coverage/README.md). Decision log: `decisions/2026-11-22-coverage-dossiers.md`.

### Prep before Session 1 (you, about 20 min)

Save these as PDFs. Put HDFC ones in `TnC-docs/HDFC/` and Axis ones in `TnC-docs/Axis/`. They are never committed.

- [ ] **HDFC N1:** HDFC's own points-transfer page (SmartBuy → transfer to airline and hotel partners), with every partner and ratio.
- [ ] **HDFC N2:** the Diners Club Black Metal Reward Points T&C.
- [ ] **HDFC N3:** the Regalia Gold Reward Points T&C, or its product page.
- [ ] **Axis N1–N3** ([`research/coverage/issuers/axis.md`](research/coverage/issuers/axis.md) §1).
  - **Saved 4 Dec:**
    - the Atlas revision notice (S1);
    - the standard Magnus Burgundy Salary T&C (S2);
    - **the Travel EDGE T&C page (S3, fulfils N1);**
    - **Magnus for Burgundy's 2027 notice (S4, fulfils N4 and most of N2).**
  - **Still wanted:**
    - **N3**, Axis's lounge terms;
    - anything issuer-side on Burgundy **eligibility** (N2);
    - the transfer **fee** (N5).

### Session 1 — Close HDFC

| Time | Activity |
|---|---|
| 10 min | Decide D1 (the fee-waiver "year") and D2 (blog-only ratios) in [`research/coverage/issuers/hdfc.md`](research/coverage/issuers/hdfc.md) §5. |
| 25 min | Apply seed batch 1 after your line-by-line review. Run `validate_catalog()` and the tests. |
| 20 min | Extract N1–N3 into the dossier. Fix any 🟡 transfer rows the issuer now confirms or contradicts. |
| 5 min | Reload the live DB (with your approval) and refresh the tracker. |

**Done when:**
- [ ] The HDFC dossier has no ❓ or 🟡 rows, apart from anything waiting on N4.
- [x] Seeds match the dossier, and the live DB has been reloaded.

**Started early, 22 Nov:** D1 and D2 decided, and seed batch 1 applied (the user confirmed the PDF data as verified). HDFC has no flagged rows left. **Committed and deployed 5 Dec** (live DB reloaded first). Still to do: extract N1–N3 once you've saved them.

### Session 2 — Axis, first pass

**Done when:**
- [x] `research/coverage/issuers/axis.md` exists with every checklist row filled: Atlas, Magnus for Burgundy, EDGE Miles, EDGE Rewards, and the full Travel EDGE transfer table.
- [x] Axis seed batch 1 is drafted. This replaces the 5 Axis rows left over from Week 47.

**Done 4 Dec, partly:** the dossier exists and every row has a status, but the transfer table is mostly ❓ until Axis N1 is saved. Seed batch 1 is applied (Atlas → KrisFlyer 2:1 from Axis's notice; Atlas fees re-sourced); committed and deployed 5 Dec. The 5 Axis rows are inside the dossier now but **still flagged**: the documents saved can't clear them.

### Session 3 — Close Axis, start HSBC

**Done when:**
- [ ] Axis is closed and seeded.
- [ ] The HSBC dossier's first pass is done.

**Mostly done 4 Dec (seed batch 2, committed and deployed 5 Dec):** Axis is seeded and down to 1 flag.
- **Cleared:**
  - every Axis transfer row, at the 2027 ratios, using S3 and S4;
  - Burgundy's earn rules.
- **Not closed yet:**
  - the Burgundy card row, flagged for eligibility (A4: your call);
  - lounge terms (N3);
  - the fee (N5).

HSBC has not started.

### Session 4 — Close HSBC, start Amex

**Done when:**
- [ ] HSBC is closed and seeded.
- [ ] The Amex dossier's first pass is done.

### Not this week

- **The Listed tier** (Week 47's Session 4) is in the tracker's Next up. Goal-engine enforcement (Week 47's Session 3) was built and tested on 22 Nov and deployed 5 Dec.
- **KrisFlyer** starts once the four banks are closed.
- **SmartBuy re-check (HDFC N4):** the offer page after 30-11-2026. **Now due.**

---

## Past weeks

| Week | Goal | Outcome | Carried over |
|---|---|---|---|
| 48 (23–29 Nov) | One Bank at a Time | No sessions recorded: the source PDFs weren't saved yet. HDFC seed batch 1 had been applied early on 22 Nov (and, it turned out, never committed). | The whole plan, into Week 49 |
| 47 (16–22 Nov) | Verified by Default | Sessions 1 (partly) and 2 done: KrisFlyer India–Singapore and HDFC SmartBuy rows verified, three wrong numbers fixed, Best Card answers from verified figures only, deployed. Session 3 done 22 Nov: goal plans are built from verified rows only and name what they left out (property test + determinism green, 831 tests); London and New York chart rows removed. Committed 22 Nov (`08112b2`), not deployed. Session 4 not started. | Deploy (live DB reload first), Listed tier, Axis rows (now inside the Axis dossier), Render LLM key, sign-in with a Google account that isn't a test user |
