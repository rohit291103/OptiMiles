# OptiMiles — Project Tracker

The current state of the project, not its history. This file is **overwritten in place** after any session that changes `backend/`, `frontend/` or `docs/`. Keep it lean:
- **Done** describes what exists now, one bullet per capability.
- The *why* lives in [`decisions/`](decisions/).
- The full history lives in git; the long pre-2026-11-16 version of this file is there too.

**This week's plan:** [`weekly-goals.md`](weekly-goals.md). Both files are maintained by the `tracker-sync` skill.

---

**Last updated:** 2026-12-04, Axis seed batch 2. Two sources were added: Axis's **Travel EDGE transfer T&C** and **Magnus for Burgundy's 2027 notice**.
- Every Axis transfer row is issuer-sourced and cleared, at the 2027 ratios: Atlas 2:1, Burgundy 5:2.
- Axis flags went **5 → 1**; the Burgundy card row is still flagged, for eligibility ([`research/coverage/issuers/axis.md`](research/coverage/issuers/axis.md)).
- Backend suite **851 passed**; ruff and `mypy app` are clean.

**Not committed, not deployed:** HDFC seed batch 1 (2026-11-22) and Axis seed batches 1 and 2 (2026-12-04) are in the working tree only.

| Where | Catalog |
|---|---|
| Working tree | `cat-d3b1af679339` |
| `HEAD` | `cat-eda2f5df6edd` |
| Live DB | `cat-10cfcc27cd0b` |

## Snapshot

**Post-MVP Expansion, broadened scope** (root `CLAUDE.md`, 2026-08-26). The MVP goal engine is built and user-tested. **Roadmap Phase 1 (Daily Surface) is complete** (2026-09-02). **Phase 2 has started:** manual spend and lounge logging are live; CSV upload, actual-vs-projected progress and alerts are not built. Phase 3 (Q&A) has not started.

The **broadened scope is not yet in the catalog**. It is still the MVP's 9 cards and 7 currencies, with 4 transfer partners (KrisFlyer, Maharaja Club, Marriott Bonvoy, Accor). Since Axis batch 2 there are **18 transfer links** and **12 rows flagged `needs_verification`** (30 on 2026-11-16). **HDFC has no flagged rows; Axis has 1.** Award charts cover **India → Singapore only** (economy, business, first): the unverifiable London and New York rows were removed on 2026-11-22. The rule that no recommendation may be built from unverified rows is enforced on **Best Card**, **the goal engine** (both: unverified figures are removed, not labelled, and what was left out is named) and Portfolio View's category leader.

**Deployed:** frontend on Vercel (`opti-miles.vercel.app`), backend on Render (`optimiles-api.onrender.com`), Supabase Postgres at migration **0012**.

---

## What a user can do today

| Route | Signed in? | What it does |
|---|---|---|
| `/` and `/goals/new` | No / yes | Guided goal wizard: structured goal form (covered routes only: Singapore today), card picker, total spend, how-your-cards-earn step, optional spend split, feasibility check, add-a-card pair (cheapest / best value), best-effort plan when the goal can't be reached. **Verified figures only**; a "Left out of this plan" note names what was left out |
| `/best-card` | No | Card-first answer for an amount and category: every program the wallet reaches, portal vs direct rate, ties, "no card earns here". **Verified figures only**; a "Not compared" note names what was left out |
| `/cards` | Optional | Portfolio View (earn table, caps, milestones, transfers, lounge conditions; logged progress when signed in) plus the catalog |
| `/activity` | Yes | Log spends and lounge visits; cap use, milestone progress, fee-waiver progress with renewal month |
| `/goals`, `/goals/[id]` | Yes | Dashboard of saved goals; saved strategy detail; download; delete |
| `/login`, `/signup`, `/privacy`, `/terms` | No | Google + email sign-in via Supabase; legal pages for OAuth publishing |

---

## Backend

### Done
- **Five engines + 11-stage pipeline** (`pipeline/run.py`), deterministic and replayable from a versioned catalog snapshot. Standing tests guard determinism and module boundaries. Decision logs `2026-07-04-phase*` to `2026-07-05-phase6-*`.
- **LLM boundary:** only `ai_reasoning/` calls an LLM — intent extraction (Stage 1), narration (Stage 10) and the wizard's education text.
  - Every number in the output is checked against the input (number-echo validation), with a fixed-template fallback.
  - Each LLM step has a hard 10-second budget.
  - Provider: OpenRouter via `llm_base_url`.
- **Knowledge:** YAML seeds → `CatalogSnapshot` with a content-hash version; `validate_catalog()` reports every issue at once.
  - Catalog rules: `requires_portal`, over-cap earn (`base_rate` / `nothing`), zero-earn rows, fee waivers, lounge programs (4 of 9 cards covered), `acquirable` (Atlas and both Amex cards are `false`).
  - Covered routes are served at `GET /v1/catalog/routes`.
  - Issuer source documents (T&C, MITC, offer pages saved as PDF) are kept in `docs/TnC-docs/<Issuer>/`, and seed `source` fields cite them by path and page. HDFC and Axis are there now.
  - Award-chart rows carry **no taxes** until a sourced figure exists, so the API returns `taxes_fees_inr_estimate: null`.
  - **Verified view** (`knowledge/verified.py`): the goal pipeline builds it once per request, before Stage 1, so Stages 1–9 never see a flagged row.
    - A flagged card takes its rows with it; a flagged currency takes its links; a flagged partner takes its links and charts. A flagged award chart therefore means the route is "not covered".
    - `withheld_for_goal` names what each goal lost (card / transfer / earn rate per category / milestone), and Stage 5 skips withheld categories rather than falling back to the default rate.
    - `FinalRecommendation.withheld` carries the held cards, plus cards that could have been added. `unverified_ids` is a required pipeline argument.
    - `/catalog/routes` and `/goals/parse` read the view too.
    - Guarded by a property test (inflating every flagged figure must not change any plan) and per-kind tests that don't depend on today's flags.
    - Lineage: results are stamped `<catalog version>+v<flags digest>`. Engine version is now 0.2.0. Decision log `2026-11-22-goal-engine-verified-only.md`.
- **Valuation:**
  - `transfer_math.py` holds the shared maths (whole-block transfers, caps, blended earn).
  - `opportunities.py` is Stage 5.
  - `best_card.py`: card-first, with `program_verdicts`, `destinations` / `best_for` / `overall_pick`, portal vs direct, and the `too_small` / `no_card_earns` states.
    - **Verified only:** `_verified_view` drops cards whose earn rests on a flagged row, and transfer links whose link, currency or partner is flagged, before anything is priced.
    - `withheld` lists names only, never figures.
    - A property test over the real seed flags guards it. Decision log `2026-11-17-best-card-verified-only.md`.
  - `portfolio.py`: the target program is optional; the category leader is withheld when it is unverified.
- **Simulation:**
  - `projector.py` builds the month-by-month ledger (caps, milestones, transfers).
  - `periods.py` and `observed.py` read the activity log. Results are lower bounds (`ObservedStatus` has no `NOT_REACHED`).
  - Fee-waiver progress against a user-set renewal month.
- **Optimization:**
  - 5 strategy archetypes, a greedy start plus hill-climb, and Stage 6 feasibility with an adjustment menu.
  - Ranking uses the `ranking-weights-v2.yaml` profile (acquisition pair: cheapest and best value) and keeps at most 3 routes.
  - Runner-up cause attribution; unreachable goals get a best-effort plan.
- **API (`/v1`):**
  - `goals`: parse, recommendation, save, list, detail, delete
  - `simulations`: run and probe, both rate-limited
  - `catalog`: cards, routes, education, education/story
  - `best-card`, `portfolio`
  - `activity`: spend, lounge visits, renewal months, summary
  - `/health` (GET + HEAD) at the root
  - ETags include a payload digest.
- **Auth and persistence:** Supabase HS256 JWT (fails closed). Owner-only RLS on every user table; catalog tables are public read-only. Saved goals write the full chain with `catalog_snapshot_version` + `engine_version`. Security audit 2026-11-07, hardening in migration 0012.
- **Ops:** CI (`backend-ci.yml`); keepalive jobs for Supabase and Render.

### Things to know before touching the backend
- **Supabase connection:**
  - Use the transaction pooler (`…pooler.supabase.com:6543`), not the direct host, which is IPv6-only and times out.
  - It needs `statement_cache_size=0` + `NullPool` + `pool_pre_ping`, in both `deps.py` and `alembic/env.py`.
- **Migrations:** SQL goes through the `_execute()` splitter, so never put `;` inside a SQL string literal.
- **Payload changes:** if you change a payload's shape, keep `deps.payload_digest` in its ETag, or browsers get a 304 onto the old body.
- **Local ports:** the frontend runs on `:3000` and the backend on `:8001`. Port `:8000` belongs to another project; leave it alone.
- **Snapshot loading:** the snapshot loads once and is cached. If the pooler refuses the first request, the process serves errors until it restarts (a retry is in Next up).
- **IDE:** point the Python interpreter at `backend/.venv/bin/python`; the root `.venv` is empty.

### In progress
- **Coverage dossiers** ([`research/coverage/README.md`](research/coverage/README.md)): one file per bank, then one per program. **Open findings live there, not in this file.**
  - **HDFC:** first pass and seed batch 1 done ([`issuers/hdfc.md`](research/coverage/issuers/hdfc.md)): 6 groceries/utilities cap rows added, all 7 HDFC flags cleared. To close it: sources N1–N4. The 6 blog-only transfer ratios close with N1.
  - **Axis:** seed batches 1 and 2 done 2026-12-04 ([`issuers/axis.md`](research/coverage/issuers/axis.md)).
    - All six Axis transfer links are issuer-sourced and cleared, at the 2027 ratios: Atlas 2:1, Burgundy 5:2. Maharaja Club and Accor links were added.
    - Burgundy's earn rules are cleared. **1 flag left:** Burgundy's card row, held back for eligibility (dossier A4).
    - To close Axis: N2 (eligibility), N3 (lounge terms), N5 (the transfer fee, which no Axis document states).
  - **HSBC, Amex, SBI:** not started.
- **Still on the user:** the Render LLM key and model, and a sign-in with a Google account that isn't a test user.
- **Seed changes: reload the live DB (`seeds/load_to_db.py`) before pushing the backend.** The API reads verification flags from the YAML at runtime, so a backend deployed first would mark rows verified while the DB still serves their old values. **Live is `cat-10cfcc27cd0b`; `HEAD` is `cat-eda2f5df6edd`** (London/New York chart rows removed); **the working tree is `cat-d3b1af679339`** (plus HDFC seed batch 1 and Axis seed batches 1 and 2, all uncommitted). Reload before deploying. The loader deactivates the two chart rows rather than deleting them, so saved goals that reference them keep their foreign key.
- **Issuer PDFs in `docs/TnC-docs/` are never committed** (user decision 2026-11-17: the repo is public). They are excluded locally via `.git/info/exclude`.

### Next up
- **Week 48 — one bank at a time:** close HDFC, then Axis, then HSBC, then start Amex. Details in `weekly-goals.md`.
- **Commit and deploy the seed batches.**
  - `08112b2` (Session 3) is committed, not pushed.
  - HDFC seed batch 1 and Axis seed batches 1 and 2 are **not committed**: review them line by line, then commit.
  - The `mypy app` errors in `knowledge/verified.py` are fixed by an uncommitted change in the working tree. Commit it with the batches, or CI's type-check fails.
  - Deploy order: reload the live DB (`cat-d3b1af679339`), then push the backend, then the frontend. After it: open the Listed tier.
- **Dated seed changes to make by hand** (no effective-from field yet):

  | Date | Change |
  |---|---|
  | **2027-01-01** | Amex Platinum Travel lounge gate → ₹1,00,000 |
  | **2027-07-01** | Atlas annual fee → ₹10,000 |
  | **2027-07-01** | Magnus for Burgundy annual fee → ₹40,000, and its fee waiver → a ₹75L relationship-value test |

  Burgundy's 2027-04-01 no-pooling rule needs no seed change. Both Axis cards' 2027 transfer terms were seeded early (decision logs `2026-12-04-axis-atlas-2027-devaluation.md` and `2026-12-04-axis-travel-edge-transfer-terms.md`).
- **Portfolio View overstates Axis transfer caps when its lines are read together.** It prints "Up to 15,000 miles a year" on each of Atlas's three Group A links, but Axis shares that one cap across every Group A partner. Goal plans and Best Card are exact. A fix needs a cap-pool concept: a schema decision (dossier §5). A cheap interim is to render the link notes, which already say "shared".
- **Dossier decisions for the user:**
  - Axis A4: clear the Burgundy card row and add an eligibility gate, or keep it flagged.
  - Axis A3: tell Atlas and Burgundy holders about the 1 Jan transfer devaluations.
- **Saved goals don't keep `withheld`.** The saved-goal detail is rebuilt from persisted columns, so it has no "Left out" note. That needs a migration. The flags themselves are recorded, through the version stamp.
- **Platinum Charge is withheld from Best Card wherever its base rate applies, and from every goal plan.** Its card row is flagged only for `joining_fee_inr`, but row-level provenance withholds the whole card row. To be settled in the Amex dossier.
- **Portfolio, two open questions for the user:**
  - Should the category leader become the best *verified* card, as in Best Card? Today it shows "No verified leader".
  - Should unverified rates be hidden from the earn table, instead of labelled `*`?
- **Findings waiting for their dossier** (they move into it when that bank or program starts):
  - HSBC: TravelOne travel cap (HSBC's own guide says both 50,000 and 15,000); the "eligible spend" definition for fee waivers
  - Amex: whether the ₹4L milestone points can be transferred; Platinum Travel lounge guest rules
  - SBI: the "eligible spend" definition for fee waivers
  - KrisFlyer: India → London / New York rows were **removed** 2026-11-22. Re-add only with an India-origin source (the zone-to-zone chart; never add up the legs). Also First Saver availability by Indian city
- **Schema gaps found by the dossiers** (one list, kept in the HDFC dossier §5): categories for insurance, rent, government and wallet payments; per-statement point caps; per-card monthly transfer caps; voucher milestones; earning-block rounding; a retention-rule field; a place for ₹-per-point valuations.
- **Breadth:** comes through the dossiers. Bank dossiers list every transfer partner, so the program phase gets its order from them. New issuers get their own dossier after SBI. Sourced ₹-per-point values: HDFC gives the first two (dossier §3), and storing them needs a schema decision.
- **Phase 2:**
  - statement/CSV upload (adds `spend_entries.source`; a full statement makes the log complete rather than a lower bound)
  - actual-vs-projected progress
  - milestone and cap alerts, modelled as events so they can be pushed later
  - re-plan when actual spending drifts from the plan
- **Best Card follow-ups:**
  - cap use and milestone proximity from logged spend
  - Stages 5–9 still price travel at the portal rate
- **Catalog modelling:**
  - an effective-from date (four dated changes are waiting on it; see "Dated seed changes" above)
  - a shared transfer-cap pool (Axis Group A)
  - accelerated earn above a spend threshold (Burgundy 24 per ₹200 above ₹1.5L a month)
  - a `cap_reset_anchor` per cap
  - categories for rent / wallet / insurance / tax (a vocabulary decision)
  - BR-05/06 milestone validity windows (need a plan-start date)
- **Robustness:**
  - retry the snapshot load on a cold pooler
  - a real-DB round-trip test for saving
  - `CapUse` small fixes: it can round up, its ids depend on YAML order, and it should carry `over_cap_earn`
- **Deferred:**
  - two-part streaming response (D-5)
  - preference-aware ranking weights (DP-07)
  - more Maharaja Club links (HSBC 1:1, Regalia 100:33)

---

## Frontend

### Done
- **Marketing site** (`app/page.tsx`): edge-to-edge, dark/gold, Framer Motion v12; the goal wizard is the second section.
- **Goal wizard** (`goal-wizard.tsx` + `components/wizard/`): the only goal-entry surface, on both the homepage and `/goals/new`.
- **Strategy output** (`strategy-story.tsx`): verdict first, plan tabs that swap the whole plan, per-card earn maths table, transfer and book steps, earn chart, why-this-route, fine print. Shared by live results and saved goals.
- **Best Card** (`best-card.tsx`): card-first answer; programs listed only with 2+; drill-in per card.
  - Shows no unverified figures and no `*` marks.
  - A `NotCompared` note names withheld cards and transfers, without figures.
  - A `NothingVerified` panel covers the case where every picked card is withheld.
  - Copy no longer calls a withheld transfer "can't be transferred".
- **Goal result "Left out of this plan"** (`LeftOut` in `strategy-story.tsx`): names the held cards, rates, transfers and bonuses the plan left out as unverified, and the cards it didn't consider adding. Names only, no figures.
- **Portfolio View** (`app/portfolio-view.tsx`) and the **activity log** (`app/activity-log.tsx`).
- **Signed-in app shell** (`app/app-shell.tsx`): sidebar, top bar, mobile drawer, auth gate. Includes the dashboard and saved-goal detail.
- **Shared per-device wallet** (`lib/wallet.ts`), used by the wizard, Best Card and Portfolio.
- **Shared UI:** `card-picker`, `confirm-dialog`, `plane-loader`.
- **Storybook, design-sync and mobile-first pass:** Storybook 10 with a design-sync export (`src/lib-entry.ts`); the mobile-first pass was done 2026-09-01.

### Things to know before touching the frontend
- `lucide-react` is pinned to v1.21, which has **no brand or logo icons**. Importing one crashes the dev server.
- The hero's pin-and-release reads raw `scrollY` in pixels. Don't reintroduce `useScroll({target})`; it was buggy.
- `offset-path` (the plane loader) only animates in Chromium; Safari shows it static, which is acceptable.
- The base `grid-cols-1` on the dashboard grid is load-bearing; without it, narrow screens overflow.

### In progress
- Nothing active.

### Next up
- **Click through the signed-in pages behind real Google OAuth** (dashboard, saved-goal detail, wizard save, `/activity`). So far they have been checked only with injected sessions or by reading the code.
- **Saved goals, part 2:** persist the alternatives' full plans, so saved goals get the same tab swap as live results.
- **Goal form:** return trips (engine work: `one_way` is hard-coded), and free-text entry (parked until the LLM is reliable).
- **Portfolio:** show lounge visits used on the lounge rows, and a fee calendar.
- **PWA manifest:** Phase 4 only, after Phases 1–3.
- **Docs fix:** the `2026-06-21` decision log still says "no animation library", which the 2026-06-26 adoption of Framer Motion contradicts.
- **Homepage mock** (`components/sections/strategy-output.tsx`) routes Travel and Everything else to Atlas, a pick the engine no longer makes (Atlas is 2:1 from 2027).

---

## Docs / Product

### Done
- `/docs` tree (`prd`, `architecture`, `research`, `ux`, `decisions`, `prompts`), plus `TnC-docs/` for issuer source PDFs. The decision log runs to `2026-12-04-axis-travel-edge-transfer-terms.md`.
- **Coverage dossiers** (`research/coverage/`): the process and checklist (`README.md`), and the HDFC and Axis dossiers (`issuers/hdfc.md`, `issuers/axis.md`).
- **Canonical docs:**
  - scope: `CLAUDE.md` *Scope: Breadth With Depth*
  - roadmap: `prd/product-roadmap-v1.md`
  - goal engine: `prd/mvp-scope-v2.md`
  - backend entry point: `architecture/backend-build-plan-v1.md`
- **Weekly planning:** [`weekly-goals.md`](weekly-goals.md); Gemini prompt `prompts/listed-card-research-prompt-v1.md`.

### Next up
- Mirror the roadmap, the scope-broadening decision and the weekly plan into Notion.
- (Optional) Merge the two Strategy Ranking Engine drafts, and fold build-plan §3 into a `db-schema-v2.md`.

---

## Launch checklist (on the user)

- [x] **Publish the Google OAuth consent screen.** Done 2026-11-16, per the user. Still to do: one sign-in with a Google account that isn't a test user.
- [x] **Supabase Auth URL config:** Site URL plus a `https://opti-miles.vercel.app/**` redirect. Done 2026-11-16, per the user.
- [ ] **Render:** add `LLM_API_KEY` and `LLM_MODEL=openai/gpt-4o-mini`.
  - `LLM_MODEL` is required: if it's empty, the code falls back to `gpt-4o-mini` without the `openai/` prefix, and OpenRouter rejects that name.
  - Free `:free` models are capped at about 50 requests a day (about 1,000 with $10 of credits), across the whole site. They often miss the 10-second budget, so most visitors would still see the template.
  - Until then, summaries use the fixed template (live check 2026-11-16: `model_version: template-fallback`).
- [ ] (Optional) HSTS header, leaked-password protection, hide the public `/docs`.

---

## Last session notes

2026-12-04, Axis seed batch 2 ([`research/coverage/issuers/axis.md`](research/coverage/issuers/axis.md)). Decision log `2026-12-04-axis-travel-edge-transfer-terms.md`.

- **Sources:**
  - **S3, Axis's Travel EDGE terms page** (the user's link). Section 7 gives, per card:
    - every partner's ratio and group (A or B);
    - the Group A and B caps;
    - the minimum transfer;
    - processing in working days.

    It fulfils dossier N1 and is saved as text in `TnC-docs/Axis/`.
  - **S4, Magnus for Burgundy's 2027 notice** (saved by the user). From 1 Jan 2027:
    - Group A **5:2** (5:4 today), capped at 1.5 lakh points (2 lakh today);
    - Travel EDGE 5X on ₹1L a month (₹2L today);
    - 24 per ₹200 above ₹1.5L.

    Later dates: no pooling from 1 Apr; ₹40,000 fee with a ₹75L relationship-value waiver from 1 Jul.
- **Seed batch 2** (in the working tree, not committed). Catalog `cat-d3b1af679339`, 12 flags (16 before):
  - **Six Axis links cleared:** KrisFlyer, Maharaja Club (new) and Accor (back), for each currency, at the 2027 ratios (A1, now extended to Burgundy).
    - Processing is stored in calendar days: 14, 7 and 3.
    - The ₹235 fee stays secondary; no Axis document states it.
  - **Burgundy:** base rate and Travel EDGE rate cleared (S4); Travel EDGE cap ₹1L. The card row stays flagged for eligibility (A4), so goal plans never propose acquiring it.
  - **Axis points expiry:** the MITC contradicts itself on closure ("immediately" on p.39, "30 days after" on p.40). The text shows both.
- **Effect:**
  - Burgundy drops from 24 to 12 KrisFlyer miles per ₹100 on Travel EDGE, and from 4.8 to 2.4 elsewhere.
  - On the default goal fixture no acquisition is worth making any more.
  - Atlas → KrisFlyer is now verified, at 2:1.
- **Tests:**
  - **Variant:** `burgundy_on_2026_terms` keeps the generator, attribution and feasibility mechanics tests that need a strong Burgundy.
  - **Real-seed companions** pin the new answers.
  - **Three vacuous guards** gained controls: the fee cap, the narration verdict, and the Atlas add-card guard.
  - **New real-seed tests:** Burgundy's ₹1L cap, the 1.5 lakh cap biting a plan, and the card flag keeping Burgundy out of plans.
  - **Result:** 851 pass; ruff and mypy are clean.
  - **Review:** `backend-reviewer` reviewed it twice, with no critical findings.
- **Waiting on the user:**
  - review and commit HDFC batch 1 and Axis batches 1 and 2;
  - approve the live DB reload and deploy;
  - decide Axis A4 and A3;
  - save Axis N3 (lounge terms) and HDFC N1–N3.
