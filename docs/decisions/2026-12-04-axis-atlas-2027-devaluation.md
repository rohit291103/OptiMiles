# Decision Log — Axis Atlas: the 2027 transfer devaluation is seeded early, and the saved Magnus T&C is the wrong card

**Date:** 2026-12-04
**Area:** backend (seed catalog) / research

## Context

The user saved the first two Axis documents into `docs/TnC-docs/Axis/` and asked for the engine to be updated if needed. This is the Axis dossier's first pass: [`research/coverage/issuers/axis.md`](../research/coverage/issuers/axis.md).

- **S1, "Important updates to your ATLAS Credit Card".** Effective 01-01-2027, Axis's Miles Transfer Program becomes "Group A: 2 EDGE Miles = 1 Partner Mile/ Point; Group B: 1 EDGE Mile = 1 Partner Mile/ Point". Effective 01-07-2027, the annual fee is ₹10,000 for renewal dates on or after 1 July 2027 (₹5,000 before). The notice names no partners.
- **S2, "Terms & Conditions – Magnus Credit Card for Burgundy Salary Customers".** A zero-fee arrangement for Burgundy Salary customers onboarded from 1 July 2026.

We had seeded Atlas → KrisFlyer at **1:2**, from blogs only, with the row flagged. Under S1, if KrisFlyer stays in Group A, the ratio is **2:1**: four times fewer miles per point.

The schema has no effective-from date. The precedent for an announced change is the Amex Platinum Travel lounge gate: keep today's value and change the seed by hand on the date.

## Decisions

1. **Atlas → KrisFlyer is seeded at 2:1 now, not on 1 Jan 2027.** This departs from the Amex precedent, for four reasons:
   - A plan's transfer happens at the end of its horizon. On 2026-12-04 every plan's transfer lands after 1 Jan 2027, so 1:2 would overstate it fourfold. The Amex gate is different: it governs visits in the current quarter.
   - The old 1:2 never had an issuer source; the new 2:1 does.
   - 2:1 is the conservative reading whichever group KrisFlyer is in. If Axis moved it to Group B, the ratio would be 1:1.
   - The row is flagged, so no recommendation used it before or uses it now. What changes is Portfolio View's labelled-unverified figures: Atlas travel shows 2.5 KrisFlyer miles per ₹100, not 10.

   The cost: an Atlas holder who transfers in December 2026 sees a worse ratio than they get. We accept it, because under-promising is the catalog's seeding policy.
2. **The row stays flagged.** S1 gives the Group A ratio but not KrisFlyer's group. The 30,000-a-year cap, the 500 minimum, the ₹199 + GST fee and the timing are also still secondary. They close with Axis's Travel EDGE transfer T&C (dossier N1).
3. **Atlas's July 2027 fee rise is recorded but not applied.** It is a reviewer note on the card row: change `annual_fee_inr` to 10000 on 2027-07-01. This follows the Amex precedent: a renewal fee is charged on its date, and Atlas takes no new applicants, so nothing is acquired at the new price. The current ₹5,000 is now cited to the Axis MITC and S1 instead of paisabazaar.
4. **S2 is not about our Magnus for Burgundy card, and verifies nothing in the seeds.** Its fallback annual fee is ₹12,500 (₹15,000 from 1 July 2027). That is standard Magnus's fee; Magnus for Burgundy's MITC fee is ₹30,000. S2 also excludes "Other Magnus program variants", and it never names Magnus for Burgundy. Its facts are kept in the dossier for when standard Magnus is added. The three flagged Burgundy rows still need Burgundy's own T&C (dossier N2).
5. **Tests that used Atlas's old ratio keep their purpose rather than just changing numbers.**
   - Pure ratio goldens were recomputed by hand.
   - Several tests used Atlas as "the card that wins": Best Card ordering, ties, portal vs direct, and Portfolio's withheld leader. Each now uses another card in that part, so it still tests what its name says. Example: the tie with a portal card is now built by raising Atlas's travel rate, because Atlas is the only card that sorts before Infinia by name, and the test depends on that ordering.
   - Two kinds of test need an *attractive* Atlas, and price it at 1:2 through one shared helper, `tests/catalog_variants.py`:
     - the runner-up attribution goldens (`test_explain.py`), whose logic needs a higher-rated runner-up;
     - the "Atlas is never acquired" guards (`test_strategies.py`, `tests/integration/test_optimization_pipeline.py`).
     The `backend-reviewer` pass found the guards had lost their teeth at 2:1: the generator never wants Atlas, so they passed with the `acquirable` guard deleted (confirmed by mutation: an acquirable Atlas is picked 3 times at 1:2, 0 at 2:1). Each guard now has a positive control proving its setup does tempt the generator. A real-seed test covers Atlas at 2:1 (no runner-up excuse fires).

## Effect

- Catalog `cat-55c2f1f93095` → `cat-a08652bf4cd5`. No flags changed.
- Atlas → KrisFlyer is at most **15,000 miles a year** (30,000 EDGE Miles cap ÷ 2). It was 60,000. Even once verified, Atlas will rarely be part of a KrisFlyer plan; until now it was the catalog's second-best everyday earner for KrisFlyer.
- Backend suite: 835 passed (832 + 3 new). Lint clean. `mypy app` reports 10 errors in `app/knowledge/verified.py`, from the committed `08112b2` and not this change; CI's type-check would fail on push until they are fixed.

## Later the same day

[`2026-12-04-axis-travel-edge-transfer-terms.md`](2026-12-04-axis-travel-edge-transfer-terms.md) closes most of what was open here.

- Axis's Travel EDGE T&C (N1) places KrisFlyer in Group A, so 2:1 stands. The row is now **cleared**, along with the cap, minimum and timing.
- The same page shows **1:2 as today's issuer ratio**, so reason 2 of decision 1 ("the old 1:2 never had an issuer source") no longer holds. Reasons 1 and 3 still decide it.
- The same approach was extended to Magnus for Burgundy's 2027 notice.

The record above is left as written.

## Not done (deferred)

- **An effective-from field.** This is the second dated change waiting on it, after the Amex lounge gate. It stays in the tracker's catalog-modelling list.
- **Telling Atlas holders about the change** (dossier A3). Portfolio could state the 2027 ratio from S1 without the unverified old one. That is a product decision and has not been built.
- **Clearing the Atlas flag** (dossier A2). It waits on N1.
- **Live DB reload and deploy.** This batch sits on top of HDFC seed batch 1, which is also not yet committed or deployed.
