# Decision Log — Axis Travel EDGE transfer terms, and Magnus for Burgundy's 2027 notice

**Date:** 2026-12-04
**Area:** backend (seed catalog, tests) / research

## Context

Earlier the same day, Axis seed batch 1 moved Atlas → KrisFlyer from 1:2 to 2:1 using Axis's Atlas notice ([`2026-12-04-axis-atlas-2027-devaluation.md`](2026-12-04-axis-atlas-2027-devaluation.md)). All five Axis rows stayed flagged, waiting on the Travel EDGE transfer T&C (dossier N1) and Magnus for Burgundy's own terms (N2).

Two sources arrived:

- **S3, the Travel EDGE terms page** (https://traveledge.axis.bank.in/travel/common/termsandcondition, read 2026-12-04, sent by the user). Section 7 is the transfer programme. For each partner and card it gives:
  - the current ratio;
  - the partner's group (A or B);
  - each card's annual Group A, Group B and overall caps;
  - the minimum transfer (500 EDGE Miles, 300 EDGE Reward Points);
  - processing time, in working days.

  It fulfils N1. The page renders client-side, so the text was taken from its embedded page data. Content that Axis has commented out (Marriott, Club ITC) was kept apart and not treated as current.
- **S4, "Important updates to your MAGNUS for BURGUNDY Credit Card"** (saved by the user; Axis URL `…/terms-and-conditions-for-revision-of-magnus-burgundy-credit-card.pdf`). It fulfils N4 and most of N2. Its changes:

  | Effective | Change |
  |---|---|
  | 01-01-2027 | Group A becomes **5 EDGE Reward Points = 2 partner miles** (5:4 today), capped at **1.5 lakh** points a year (2 lakh today). Group B becomes 5:3, capped at 6 lakh. |
  | 01-01-2027 | Travel EDGE 5X applies to the first **₹1 lakh** a month, then "12 EDGE REWARD Points per INR 200" (6.00 per ₹100). |
  | 01-01-2027 | 24 per ₹200 above ₹1.5L a month, capped at 40,000 points a month. |
  | 01-04-2027 | Burgundy points can't be pooled with other Axis cards. |
  | 01-07-2027 | Annual fee ₹40,000, waived at ₹75L Total Relationship Value. |

S3 confirms that **today** Atlas transfers to KrisFlyer at 1:2 and Burgundy at 5:4. Both notices change Group A on 1 January 2027. KrisFlyer, Air India Maharaja Club and Accor are all in Group A.

## Decisions

1. **The six Axis → KrisFlyer / Maharaja Club / Accor links are seeded from S3 and cleared.** Values:

   | Card | Ratio | Group A cap a year | Minimum | Group |
   |---|---|---|---|---|
   | Atlas | 2:1 | 30,000 | 500 | A |
   | Burgundy | 5:2 | 1,50,000 | 300 | A |

   - **Processing:** KrisFlyer up to 10 working days, Maharaja Club 5, Accor 1. These are stored as 14, 7 and 3 calendar days, by the rule n + 2·ceil(n/5), so a request placed on a Friday still fits.
   - **New routes:** Atlas and Burgundy → Maharaja Club. Accor returns for both: Axis removed it on 2026-04-02 and S3 lists it again.
   - **Marriott stays out.** It is only in commented-out page content.
   - Group B partners are not seeded. None of them is in the catalog's program list yet.
2. **Decision A1 (seed the 2027 value now) is extended to Burgundy.** Plans transfer at the end of their horizon, so every plan built today transfers after 1 January 2027. Burgundy therefore carries 5:2, the 1.5 lakh cap and the ₹1 lakh Travel EDGE cap now, not 5:4, 2 lakh and ₹2 lakh. Reason 2 of the original A1 ("the old 1:2 was never issuer-sourced") no longer holds, because S3 now sources today's ratios. Reasons 1 and 3 still decide it: a plan that used today's ratios would overstate the miles it delivers.
3. **The transfer fee stays at ₹199 + GST (₹235), from secondary sources.** Axis is silent on it in S3, the MITC and the schedule of charges. This follows the HDFC precedent: blog-sourced minor fields are allowed on verified rows (`hdfc.md` D2). It is not described as conservative, because nothing shows that it is. A wrong fee misstates a plan's fee total and the cost term of its ranking. It never misstates miles: no ratio, cap or minimum depends on it.
4. **Burgundy's two earn rules are issuer-sourced and cleared; its card row stays flagged (dossier A4).**
   - Base 6.00 per ₹100 and Travel EDGE 30.00 per ₹100 are now sourced to S4. The Travel EDGE rate applies only to bookings on the portal, up to ₹1L a month, and earns base above that.
   - The card row also carries eligibility: a Burgundy relationship (₹30L NRV, cardexpert only, not modelled). Clearing the row would let goal plans propose *acquiring* the card on terms we can't check.
   - **Result:** Best Card and Portfolio View now show a held Burgundy's figures as verified. Goal plans still leave the card out.
   - **Best Card ranks Burgundy wherever its base rate takes no part.** For example, ₹10,000 of everyday spend gives 600 points, first in a Burgundy + TravelOne wallet. This is intended: Best Card answers "which of *my* cards", and a held card's rules are issuer-sourced. It is withheld only where booking direct would fall back on the flagged card row.
   - **Test:** a pipeline test, with a control, proves the flag keeps Burgundy out of plans on a wallet where it would otherwise carry travel.
5. **The 24-per-₹200 accelerated earn above ₹1.5L a month is not seeded.** The schema can't hold "accelerated above a threshold, capped at 40,000 points". Leaving it out under-promises.
6. **Dated Burgundy changes are reviewer notes on the card row, not applied:**

   | Date | Change |
   |---|---|
   | 2027-04-01 | No pooling. Needs no seed change, because the catalog never pools across cards. |
   | 2027-07-01 | `annual_fee_inr` → 40000, and the spend-based fee waiver replaced by the ₹75L TRV test. |

   This follows the Atlas fee precedent: a renewal fee is charged on its date.
7. **Expiry text for both Axis currencies states the MITC's own conflict.** The MITC says points are forfeited "immediately after voluntary or involuntary cancellation" (p.39) and "30 days after the customer's credit card closure" (p.40). The seeded text, which Portfolio View shows, gives both and says to redeem first. It doesn't promise a grace period that the same document contradicts.
8. **Tests keep their purpose.** At 5:2, Burgundy is no longer worth acquiring on the default goal fixture: it reaches 58,640 miles, against 73,613 for the wallet alone. That emptied every test whose subject is an acquisition that helps.
   - **Variant:** `tests/catalog_variants.py` gains `burgundy_on_2026_terms` (5:4, 2 lakh cap, ₹2L Travel EDGE cap). Tests use it only where their subject needs that shape, and each says why:
     - the strategy generator's archetype shape, the one-new-card golden, milestone diversion and cap saturation;
     - two runner-up attribution goldens, which need Burgundy to out-rate Atlas on dining;
     - the narration fixture, whose hand-built plan uses 5:4 arithmetic;
     - three feasibility tests about an acquisition that lifts the bound.
   - **Real-seed companions** pin the new truth: no acquisition is worth making on the default fixture.
   - **Three guards had silently gone vacuous and now have controls:**
     - the feasibility fee-cap test;
     - the narration tests' feasible verdict;
     - the feasibility "never propose Atlas" add-card guard. Its old fixture never produced an add-card option at all, at either ratio. It now uses a 736-mile gap that only a 1:2 Atlas closes (102,480).
   - **Recomputed by hand where a real-seed answer exists:**
     - the SBI-wallet adjustments;
     - the Atlas-cap fixture (its fix is now Infinia, 133,200 miles);
     - the floor-not-round test (now 44,169.6 → 44,169);
     - the ranking golden (two slow transfers, risk 80, score 55.94).
   - **New real-seed tests:**
     - Burgundy's ₹1L Travel EDGE cap (exactly ₹1L gives 30,000 points; ₹1.5L gives 33,000 points, which is 13,200 miles);
     - the 1,50,000 cap biting a plan (151,800 earned, 150,000 sent, 60,000 miles).

## Effect

- Axis flags 5 → **1** (Magnus for Burgundy's card row). All seeds: 16 → **12**.
- Catalog `cat-a08652bf4cd5` → **`cat-d3b1af679339`**.
- Atlas → KrisFlyer is unchanged in value (2:1, at most 15,000 miles a year) but is now **verified**. Best Card and Portfolio state it as fact, and goal plans may use it. At 2:1 Atlas rarely wins a KrisFlyer plan.
- Magnus for Burgundy → KrisFlyer drops from 4.8 to **2.4 miles per ₹100 on dining** and from 24 to **12 on Travel EDGE**, at most 60,000 KrisFlyer miles a year. It is no longer the catalog's strongest KrisFlyer earner.
- Backend: **851 passed**; `ruff check`, `ruff format --check` and `mypy app` are clean. `mypy` is clean because of an uncommitted typing change to `knowledge/verified.py` that was already in the working tree.
- Reviewed by `backend-reviewer` twice: once for the Travel EDGE batch and once for the S4 delta. No critical findings. Every hand-computed golden was re-derived and confirmed, and the coverage gaps it named are closed.

## Not done (deferred)

- **A shared cap pool.** Axis's Group A cap is shared by all Group A partners per customer ID. Goal plans are exact: each currency transfers to the goal's one program (comment in `optimization/allocation.py`). **Portfolio View is not:** it prints "Up to 15,000 miles a year" on each of Atlas's three Group A links, which reads as three separate allowances. The link notes say "shared", but Portfolio View doesn't render notes. An honest fix needs a cap-pool concept in the schema, which is a design decision for its own session.
- **An effective-from field.** It now has four dated changes waiting on it: the Amex lounge gate, the Atlas fee, and Burgundy's fee/waiver and no-pooling.
- **Group B partners and the 24-per-₹200 accelerated earn.** These need, respectively, programs in the catalog and a threshold-earn schema concept.
- **Live DB reload and deploy.** This batch sits on HDFC batch 1 and Axis batch 1; none of them is committed.
