# Decision Log — Goal engine builds from verified rows only

**Date:** 2026-11-22
**Area:** backend / product

## Context

Root `CLAUDE.md` says no optimization recommendation may be built from unverified rows. Best Card has followed that rule since 2026-11-17 (`2026-11-17-best-card-verified-only.md`). The goal engine (Stages 2–9) did not: it planned over every seed row, including the 25 still flagged `needs_verification: true`. This was Week 47 Session 3.

The plan for the session left one product question open: what to do with goals whose **award-chart row** is unverified. Only India → London (108,500) and India → New York (117,000) were left. Both figures are Singapore-origin zone prices. No source showed them for an Indian origin, and the airline's miles calculator only prices nonstops, so it could not confirm them.

## Decisions

1. **Same rule as Best Card: removed, not labelled.** A plan never uses an unverified figure, and it names what it left out (cards, programs, categories) without any numbers. A plan with omissions is "the best of what we could check".

2. **The rule is enforced at the pipeline's entry, not inside each stage.** Stages 2–9 read the catalog in about a dozen places, so a filter in one stage would leak through the others. `knowledge/verified.py` builds a *verified view* of the catalog once per request (`verified_snapshot`), and every stage from Stage 1 onward sees only that view. Removal rules:
   - **flagged card:** the card goes, with its rules, milestones, lounge access and fee waiver
   - **flagged currency:** its transfer links go. The currency row stays as its cards' label; only its name is read
   - **flagged partner:** goes, with its links and award charts
   - **flagged lounge program:** goes, with the access rows that use it
   - **any other flagged row:** goes on its own

3. **A withheld earn rate is skipped, never repriced at the default.** With a category rule removed, Stage 5 would fall back to the card's default rate, which is not what the card earns there. `withheld_for_goal` names every such (card, category) pair on `PlanningContext.withheld`, and Stage 5 skips those pairs. TravelOne on travel is the live case.

4. **A flagged card row takes the whole card out, including a held card's balance.** The card row carries its fees and base rate, and the view has nothing left to price the card with. Consequence: Platinum Charge is out of every goal, although only its `joining_fee_inr` is flagged. That is the same effect as in Best Card. The fix is still to verify the fee (or record it as "not stated"), or to give the base rate its own flag.

5. **What the user is told.** `FinalRecommendation.withheld` lists:
   - the cards the user holds
   - cards the plan could have suggested adding (acquirable, and new cards allowed)

   Cards nobody can apply for, or that the user ruled out, are left out. The goal result page shows a "Left out of this plan" note (`LeftOut`, mirroring Best Card's "Not compared").

6. **London and New York chart rows deleted (user decision).** They could not be sourced, and under this rule a flagged chart row could never back a plan anyway. KrisFlyer does publish India → Europe / North America awards via Singapore; the rows went because we have no India-origin source, not because the routes don't exist. Re-add a row only with an India-origin source (the full zone-to-zone chart), and never by adding up the legs. Follow-on changes:
   - **The route picker hides them** (user choice: hide, not grey out). `/v1/catalog/routes` now reads the verified view, and its ETag includes the verification tier.
   - **The cities stay mapped,** so a typed "London" gets "not covered yet" rather than "which city?".
   - **"Supported today: …" is derived from the catalog** in Stage 1 and Stage 2. It was a hard-coded "Singapore, London, New York".
   - **`validate_catalog`'s required routes** are now India → Southeast Asia only.
   - **Saved goals:** the DB loader deactivates rows it no longer finds rather than deleting them, so saved goals that reference these charts keep their foreign key.

7. **An unverified award chart means the route is not covered.** The miles target underlies the whole plan, so a plan priced against an unverified chart is built from it. Stage 2 sees the verified view, so such a route gets the same `RouteUnsupported` as a route we have no chart for.

8. **The flags are a required argument.** `run_goal_pipeline` and `run_feasibility_probe` take `unverified_ids` with no default, so forgetting them is an error rather than a silent "everything is verified". `/v1/goals/parse` also reads the verified view, so the cities it names are the ones a plan can cover.

9. **Lineage records the flags.** A plan now depends on (catalog, flags), and the flags live in the YAML, not in the catalog's content hash.
   - So the view's version is `<catalog version>+v<flags digest>`. That stamp goes on every result as `catalog_snapshot_version`, so two plans made under different flags can be told apart.
   - With no flags, the version is unchanged. `verification_digest` (knowledge) is now also behind the API's ETag `tier_digest`.
   - `ENGINE_VERSION` goes from 0.1.0 to 0.2.0, because the same catalog version now produces different plans.
   - Found by the `backend-reviewer` pass: an earlier draft kept the bare catalog version.

10. **The guard is a test that doesn't trust the implementation.** `tests/unit/pipeline/test_verified_only.py` makes every flagged row's numbers far more attractive in the real seed catalog: rates, ratios, bonuses, fees, caps, thresholds and transfer limits. It then requires the same plan, across four wallet and cabin scenarios plus the feasibility probe.
    - **Proof the inflation matters:** a companion test shows it moves plans when the rule is off.
    - **No kind can pass vacuously:** today no award-chart row is flagged, so per-kind tests flag one chosen row of each kind on purpose (card, earn rate, transfer link, currency, partner, milestone, award chart). Each must move the outcome with the rule off, and must not with it on.
    - **Mutation checks by hand:** keeping flagged milestones fails the test, and so does keeping flagged rules with the Stage 5 skip removed.

**Effect with today's seeds, for a KrisFlyer goal:**
- Magnus for Burgundy and Platinum Charge are out (card rows flagged).
- Atlas is out (its 1:2 ratio is flagged).
- Regalia Gold is out (its currency is flagged).
- TravelOne is not used on travel.
- Platinum Travel's spend milestone is not counted.

Verifying the Axis rows brings Atlas and Burgundy back with no code change.

## Not done (deferred)

- **Saved goals don't keep `withheld`.** The saved-goal detail is rebuilt from persisted columns, so it doesn't show the "Left out" note. Persisting the list needs a migration. The flags themselves are recorded, through the version stamp.
- **Feasibility's "add a card" adjustment under no-new-cards** draws from verified cards only, but doesn't name the withheld ones.
- **Portfolio's two open questions** (best verified leader; hide vs `*`) are unchanged.
- **Deploy:** this is a seed change, so reload the live DB (`seeds/load_to_db.py`) before pushing the backend.
