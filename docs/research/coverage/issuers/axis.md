# Axis: coverage dossier

**Cards:** Atlas · Magnus for Burgundy
**Currencies:** `axis-edge-miles` (Atlas) · `axis-edge-rewards` (Magnus for Burgundy)
**Status:** **Open, 1 flag left.** First pass and seed batch 1 done 2026-12-04. Atlas → KrisFlyer was devalued from 1:2 to 2:1 by Axis's own notice. Seed batch 2 was applied the same day, from the Travel EDGE transfer T&C (S3) and Burgundy's 2027 notice (S4):
- every Axis transfer row is issuer-sourced and cleared;
- Burgundy's two earn rules are cleared;
- Axis flags went **5 → 1**.

What is still open:
- **Magnus for Burgundy's card row** stays flagged because of its eligibility (A4);
- lounge terms (N3);
- the fee, which is secondary only;
- the schema gaps.
**How this file works:** [`../README.md`](../README.md). Status marks: ✅ issuer-sourced · 🟡 blog-only · 🚩 flagged · 📥 issuer states it, not seeded · ❓ unknown · ⛔ issuer silent.

---

## 1. Sources

### Held (in `docs/TnC-docs/Axis/`, never committed)

| Id | File | What it is | Version / date |
|---|---|---|---|
| **S1** | `terms-and-conditions-for-revision-of-axis-atlas-credit-card.pdf` | "Important updates to your ATLAS Credit Card", 1 page | Undated notice. Changes effective **01-01-2027** (transfer ratios) and **01-07-2027** (annual fee). Saved 2026-12-04 |
| **S2** | `terms-and-conditions-for-magnus-credit-card-ltf-for-burgundy-salary-customers.pdf` | "Terms & Conditions – Magnus Credit Card for Burgundy Salary Customers", clauses 1–13, 4 pages | For customers onboarded on or after 1 Jul 2026. Saved 2026-12-04 |
| **S3** | `travel-edge-terms-and-conditions-2026-12-04.txt` | Travel EDGE terms page, https://traveledge.axis.bank.in/travel/common/termsandcondition. Section 7 is the Points/Miles Transfer Program: ratio per partner per card, Group A/B lists, caps per card, minimum, processing time | Live page, read 2026-12-04. Text taken from the page's embedded data, because it renders client-side. Commented-out content (Marriott, Club ITC, old caps) is kept at the end of the file and is **not** current |
| **S4** | `terms-and-conditions-for-revision-of-magnus-burgundy-credit-card.pdf` | "Important updates to your MAGNUS for BURGUNDY Credit Card", 3 pages. Axis URL: `https://www.axis.bank.in/docs/default-source/default-document-library/terms-and-conditions-for-revision-of-magnus-burgundy-credit-card.pdf` | Undated notice. Changes effective **01-01-2027** (earn, Travel EDGE cap, transfers), **01-04-2027** (no pooling) and **01-07-2027** (fee). Saved 2026-12-04 |
| — | `axis-mitc-credit-cards-2026-12-04.pdf`, `axis-sosc-credit-cards-2026-12-04.pdf` | W2 and W3 below, saved | Read 2026-12-04 |

S1's URL is `https://www.axis.bank.in/docs/default-source/default-document-library/terms-and-conditions-for-revision-of-axis-atlas-credit-card.pdf`. The seeds cite S1 and S4 by URL, which is checked to match the saved file (SHA-256).

**⚠ S2 is not about our Magnus for Burgundy card.** It covers **standard Magnus**, issued with no joining or annual fee to Burgundy *Salary* customers. The evidence:
- if the zero-fee arrangement lapses, the fee is **₹12,500**, rising to ₹15,000 (cl.6 iii). That is standard Magnus's fee. Magnus for Burgundy's is ₹30,000 (W2).
- the arrangement "is not applicable for … Other Magnus program variants" (cl.12 i).
- the other zero-fee cards in the same segment are Horizon and Select (cl.5), both standard products.
- the document never says "Magnus for Burgundy".

So S2 verifies nothing in our seeds. Its facts are kept in §2 in case standard Magnus is added later.

### Cited in the seeds, read online but not saved

| Id | Document (axis.bank.in) | Used for | Read |
|---|---|---|---|
| W1 | Terms and Conditions of features of Axis Bank Atlas Credit Card | Atlas earn rates, travel cap, over-cap earn, milestone table | 2026-11-02 |
| W2 | Axis MITC for credit cards (`mitc-credit-cards.pdf`) | fees for both cards; Burgundy fee waiver and its exclusions; point forfeiture (pp.39–40). **Silent on the transfer fee** | 2026-11-02; saved 2026-12-04 |
| W3 | Schedule of Service Charges (`sosc-credit-cards.pdf`) | Atlas has no fee waiver ("-"). **Silent on the transfer fee** | 2026-11-02; saved 2026-12-04 |
| W4 | Revision of Magnus for Burgundy T&C (w.e.f. 2024-04-20) | fuel, insurance and gold earn nothing; KrisFlyer is in Group A; the 2L Group A cap | 2026-11-06 |
| W5 | Accelerated-35 EDGE Reward Points T&C | Travel EDGE 5X "calculated on Base EDGE Reward points" | 2026-11-07 |
| W6 | Atlas privileges page | lounge (names no programme) | 2026-11-06 |
| W7 | axisbank.com Atlas product page | welcome bonus | 2026-11-02 |

Saving W1 and W4 as PDFs would put them beside the others, as HDFC's are.

W8, the Travel EDGE partner-list page (`/travel/pointstransfer/partnerlist`), is no longer needed: S3 gives the same partners together with groups, caps, minimum and timing.

### Sources we still need (you)

| Id | What | Why it matters |
|---|---|---|
| **N1** | ~~Travel EDGE miles-transfer T&C~~ | ✅ **S3**, 2026-12-04. Everything except the transfer fee, which no Axis document states |
| **N2** | The **Magnus for Burgundy** card's own T&C or features page | **Mostly done by S4**: base rate, Travel EDGE 5X and its cap. Still wanted: anything issuer-side on **eligibility** (the Burgundy relationship), which is what keeps the card row flagged (A4) |
| **N3** | Axis's lounge programme T&C, or the Atlas and Burgundy privilege pages saved as PDF | Neither card has lounge rows. The vendor is contradictory (LoungeOne vs DreamFolks, `lounge_programs.yaml`) |
| N4 | ~~Any Axis notice for Magnus for Burgundy effective 2027~~ | ✅ **S4** |
| N5 | Any Axis document that states the **transfer fee** | ₹199 + GST is secondary only (§4) |

---

## 2. Cards

### Atlas (`axis-atlas`)

| Field | Value | Status | Source / action |
|---|---|---|---|
| New applications | Closed; existing holders keep benefits | 🟡 | paisabazaar, cardinsider (2026). Seeded `acquirable: false` |
| Joining / annual fee | ₹5,000 / ₹5,000 | ✅ | W2 fee table; S1 (renewals before 1 Jul 2027). Re-cited 2026-12-04 |
| Annual fee from 1 Jul 2027 | **₹10,000** + taxes, for renewal dates on or after 1 Jul 2027 | 📥 schema gap | S1. No effective-from field. The seed carries a reviewer note: change `annual_fee_inr` to 10000 on 2027-07-01 |
| Fee waiver | None | ✅ | W3 ("-"); W2 |
| Minimum income | ₹12L | 🟡 | paisabazaar. Informational |
| Base earn | 2 EDGE Miles per ₹100 | ✅ | W1 |
| Travel | 5 per ₹100 on Travel EDGE, direct airlines and direct hotels; ₹2L of spend a month; 2 per ₹100 above it | ✅ | W1 (not portal-gated; OTAs earn base) |
| Earning block and rounding | not recorded | ❓ | Re-read W1 |
| Earns nothing | Seed note lists gold, rent, wallet, government, insurance, fuel, utilities and telecom, gift cards, tolls | ❓ | The default row's note lists them, but no Axis citation is recorded for the list. **If W1 states it, fuel and utilities can be seeded as zero-earn rows now** (Burgundy already has fuel). Today Atlas fuel earns 2.00 through the default row: an overstatement if the list is right. The rest need categories (§5) |
| Milestones | 2,500 at ₹3L; +2,500 at ₹7.5L; +5,000 at ₹15L (annual, cumulative) | ✅ | W1 milestone table |
| Welcome | 2,500 EDGE Miles on first transaction within 37 days | ✅ | W7. Moot while applications are closed |
| Lounge, domestic | not seeded (`has_lounge_access` only) | ❓ | W6 names no programme. **N3** |
| Lounge, international | not seeded | ❓ | Priority Pass is reported by secondary sources only. **N3** |
| Forex markup | not recorded | ❓ | Informational |

### Magnus for Burgundy (`axis-magnus-burgundy`)

| Field | Value | Status | Source / action |
|---|---|---|---|
| Card row (fees, base rate, eligibility) | ₹30,000 / ₹30,000; base 6.00 | 🚩 **A4** | Fees: W2. Base rate: S4. **Still flagged for eligibility** (next row): clearing it would let goal plans propose acquiring the card |
| Annual fee from 1 Jul 2027 | **₹40,000** + taxes; waived at a **₹75L Total Relationship Value** held 9 of the 12 preceding months. Applies to holders on ₹0 fee too | 📥 schema gap | S4. Reviewer note on the card row: change `annual_fee_inr` and the waiver on 2027-07-01 |
| Fee waiver | ₹30L eligible spend in the preceding card anniversary year; excludes rent, wallet, utilities, government, EMI, cash, insurance, gold, fuel. **Ends 30 Jun 2027** | ✅ | W2 and its footnote; end date S4 |
| Eligibility | Burgundy relationship (₹30L NRV) | 🟡 | cardexpert. Not modelled. **N2** |
| Base earn | 12 EDGE RP per ₹200 (6.00 per ₹100) | ✅ | S4 ("Thereafter, you will earn 12 EDGE REWARD Points per INR 200 spent"). Cleared 2026-12-04 |
| Spend above ₹1.5L a month | **24 per ₹200 from 1 Jan 2027** (35 before, blog), capped at 40,000 points a month or credit limit + ₹1.5L | 📥 schema gap | S4. The schema can't hold "accelerated above a threshold". Not seeded (under-promises) |
| Travel EDGE | 5X = 60 per ₹200 (30 per ₹100), **₹1L of spend a month from 1 Jan 2027** (₹2L before, blog), portal-gated; 12 per ₹200 above the cap | ✅ | S4. Seeded at ₹1L now (A1). Cleared 2026-12-04 |
| Points pooling | From 1 Apr 2027, Burgundy points can't be combined with other Axis cards' points | 📥 | S4. Needs no seed change: the catalog never pools across cards |
| Fuel | Earns nothing | ✅ | W4 |
| Insurance, gold | Earn nothing | 📥 schema gap | W4. No categories |
| Utilities (earning) | not stated | ❓ | The exclusion we hold (W2) is for the fee waiver, not earning. **N2** |
| Welcome | ₹5,000 Yatra voucher | 📥 schema gap | cardexpert. Milestones can only hold points |
| Lounge | not seeded | ❓ | **N3** |

### Not in the catalog: standard Magnus on the Burgundy Salary offer (S2)

Kept for when standard Magnus is added. Every fact is from S2.

- **No joining or annual fee** for Burgundy Salary customers onboarded or migrated on or after 1 Jul 2026 (cl.1, 2 vii, 3 i). The waiver continues while salary is credited in **at least 9 of 12 months** of the preceding card membership year (cl.1, 6 iv).
- **One net salary credit of ₹2,00,000 or more** is required before issuance (cl.2 iii).
- **No welcome benefits** (cl.4 i). Ongoing card benefits continue (cl.4 ii); S2 does not list them.
- If the arrangement lapses: annual fee **₹12,500 + taxes, ₹15,000 from 1 Jul 2027** (cl.6 iii).
- It can't be held alongside a zero-fee Horizon or Select in the same segment (cl.5).
- Add-on cards are not covered unless stated (cl.12).

---

## 3. Currencies

| Field | `axis-edge-miles` (Atlas) | `axis-edge-rewards` (Burgundy) | Source |
|---|---|---|---|
| Expiry | No expiry date stated ✅ | same ✅ | W2 p.40. Re-sourced 2026-12-04 (it was the secondary research doc) |
| Card closure | Forfeited. **W2 contradicts itself:** "immediately after voluntary or involuntary cancellation" (p.39) and "30 days after the customer's credit card closure" (p.40, effective 1 Oct 2025). The seeded text gives both and says to redeem first ✅ | same ✅ | W2 pp.39–40 |
| Minimum due unpaid | Forfeited once more than 90 days overdue ✅ | same ✅ | W2 p.40 |
| ₹ per point | ❓ | ❓ | None sourced. W2 p.45's ₹0.20 per point and ₹1 per mile convert a **negative** balance into a debit. They are not a valuation and must not be seeded as one |
| Redemption fees | ❓ (the transfer fee is in §4) | ❓ | |

---

## 4. Outbound transfers (Phase B reads this table)

Ratio = Axis points : partner miles. Today's ratios are from S3. The 2027 Group A ratios are from S1 (Atlas) and S4 (Burgundy), and are what the seed carries (A1).

| Program | Group | Atlas (EDGE Miles): today → 2027 | Burgundy (EDGE Rewards): today → 2027 | Processing (S3) | Status |
|---|---|---|---|---|---|
| Singapore KrisFlyer | A | 1:2 → **2:1** | 5:4 → **5:2** | up to 10 working days | ✅ both. Seeded at the 2027 ratios, cleared 2026-12-04 |
| Air India Maharaja Club | A | 1:2 → **2:1** | 5:4 → **5:2** | up to 5 working days | ✅ both. **New links**, 2026-12-04 |
| Accor ALL | A | 2:1 → 2:1 | 5:2 → 5:2 | up to 1 working day | ✅ both. **Back**: removed 2026-04-02, listed again in S3 |
| Marriott Bonvoy | — | — | — | — | Not a partner. It appears only in commented-out page content. No Axis link |
| Flying Blue, Qantas, Aeroplan, Etihad, United, Turkish, Cathay, British Airways, Qatar (Privilege Club), Thai, Finnair, JAL, Ethiopian, Vietnam, Wyndham | A | S3 lists them | S3 lists them | S3 | 📥 Not in the catalog's program list. Phase B |
| Air Asia, Hilton, IHG, IndiGo BluChip, Miles & More, Orchid, Postcard, Radisson, SpiceJet | B | S3; Group B is 1:1 for Atlas from 2027 (S1) | S3; 5:3 from 2027 (S4) | S3 | 📥 Not in the catalog. Phase B |

**Rules that apply to every link:**

| Field | Atlas | Burgundy | Status |
|---|---|---|---|
| Group A ratio, 2027 | 2 EDGE Miles = 1 partner mile | 5 EDGE Reward Points = 2 partner miles | ✅ S1, S4 |
| Group B ratio, 2027 | 1:1 | 5:3 | 📥 S1, S4. No Group B partner is seeded |
| Group A cap a calendar year | 30,000 EDGE Miles (15,000 KrisFlyer miles at 2:1) | **1,50,000** from 2027 (2,00,000 today, S3); 60,000 KrisFlyer miles at 5:2 | ✅ S3, S4 |
| Group B cap a calendar year | 1,20,000 | 6,00,000 from 2027 (8,00,000 today) | 📥 S3, S4 |
| Cap scope | **Shared** by every Group A partner, per customer ID; with several cards, the highest card's cap applies within a currency | same | ✅ S3. Modelled per link: exact for plans, misleading in Portfolio View (§5) |
| Minimum | 500 EDGE Miles | 300 EDGE Reward Points | ✅ S3 |
| Processing | Working days, Mon–Fri. Seeded as n + 2·ceil(n/5) calendar days: 10 → 14, 5 → 7, 1 → 3 | same | ✅ S3 |
| Fee | ₹199 + GST ≈ ₹235 | same | 🟡 secondary. S3, W2 and W3 are all silent (HDFC D2 precedent). **N5** |
| Changes without notice | "bank reserves the right to add, edit, modify or remove partners including changes to miles conversion ratios, group limits and classification of partners, without any prior intimation" | same | ✅ S1, S4. Informational: a reason to re-check this table often |

---

## 5. Open items

### Decisions

- **A1: seed Atlas's 2027 ratio now, or on 1 Jan 2027? Applied now (2026-12-04), for your review.** The precedent (the Amex lounge gate) keeps the old value until the date. This row is different:
  - A plan transfers at the end of its horizon, so on 2026-12-04 every plan's transfer lands after 1 Jan 2027. The old 1:2 would overstate it four times over.
  - The old 1:2 was never issuer-sourced; the new 2:1 is.
  - 2:1 is the conservative reading whichever group KrisFlyer is in (Group B would be 1:1).
  - The row is flagged, so no recommendation uses it either way. Only Portfolio View's labelled figures change.
  - The cost: an Atlas holder who transfers in December 2026 would see a worse ratio than they actually get.
  - **Update, batch 2:**
    - S3 now sources today's 1:2, so the second reason above no longer holds. The others decide it.
    - **A1 is extended to Burgundy:** 5:2, the 1.5 lakh cap and the ₹1L Travel EDGE cap, all seeded now.
- **A2: clear the Atlas → KrisFlyer flag once N1 places KrisFlyer in Group A?** ✅ **Done 2026-12-04.**
  - S3 places KrisFlyer in Group A and confirms the cap, minimum and timing.
  - The fee is still secondary. It was kept under the HDFC D2 precedent rather than holding the flag.
  - The Burgundy → KrisFlyer row was cleared the same way.
- **A3: tell Atlas holders about the change?** Portfolio could say "Axis changes Atlas's Group A transfer ratio to 2:1 on 1 Jan 2027". That needs only S1, now backed by S3's current 1:2. It is a product decision and has not been built. The same question now applies to Burgundy holders (5:4 → 5:2).
- **A4: Burgundy's card row stays flagged, for your review.**
  - S4 sources its base rate and W2 its fees, so only **eligibility** rests on a blog.
  - Clearing the row would let goal plans propose *acquiring* Magnus for Burgundy. Those plans would never check the ₹30L Burgundy relationship it needs.
  - The two earn rules are cleared, so a user who **holds** the card gets verified figures in Best Card and Portfolio View.
  - **Option:** clear the row and add an eligibility gate later.

**What this means for users:**
- **Atlas:** 2.5 KrisFlyer miles per ₹100 on travel and 1.0 on everything else (it was 10 and 4), at most 15,000 a year.
- **Burgundy:** 12 per ₹100 on Travel EDGE and 2.4 on everything else (it was 24 and 4.8), at most 60,000 a year.
- Neither is the catalog's strongest KrisFlyer earner any more. On the default goal fixture, no acquisition is worth making.

### Seed batch 1: applied 2026-12-04

Catalog `cat-55c2f1f93095` → **`cat-a08652bf4cd5`**. No flags changed (16 across all seeds).

1. `axis-edge-miles → krisflyer`: ratio 1:2 → **2:1** (S1). Still flagged. The note now gives the cap as 15,000 KrisFlyer miles a year.
2. `axis-atlas` card row: fees re-cited to W2 and S1. The 1 Jul 2027 rise is a reviewer note, not applied (schema gap).
3. Tests: every golden that priced Atlas at 1:2 was recomputed by hand. Where Atlas had been "the card that wins" (Best Card ordering, ties, portal-vs-direct; Portfolio's withheld leader), the test now uses another card, so it still tests what it says. Two kinds of test need an *attractive* Atlas, so they price it at 1:2 through `tests/catalog_variants.py`: the runner-up attribution goldens, and the "Atlas is never acquired" guards. At 2:1 the generator never wants Atlas, so the guards would have passed with the guard deleted; each now has a positive control. A real-seed test covers Atlas at 2:1. 835 tests pass (832 + 3 new).

### Seed batch 2: applied 2026-12-04

Catalog `cat-a08652bf4cd5` → **`cat-d3b1af679339`**. Axis flags 5 → **1**; all seeds 16 → 12. Decision log [`2026-12-04-axis-travel-edge-transfer-terms.md`](../../../decisions/2026-12-04-axis-travel-edge-transfer-terms.md).

1. **Six Axis links**, all issuer-sourced and cleared:
   - KrisFlyer, Maharaja Club and Accor, for each currency;
   - the Maharaja Club and Accor links are new;
   - ratio, minimum, cap and processing come from S3, S1 and S4 (§4);
   - fee ₹235, secondary.
2. **Burgundy earn rules:**
   - base 6.00 and Travel EDGE 30.00 are cleared (S4);
   - Travel EDGE cap ₹2L → ₹1L, base rate above it.
3. **Burgundy card row:** re-sourced (fees W2, base S4) and still flagged (A4). The 2027-04-01 and 2027-07-01 changes are reviewer notes.
4. **Both Axis currencies:** expiry re-sourced to W2 pp.39–40.
5. **Accor partner row:** issuer membership moved to the links (the partner row's source covers the program only).
6. **Tests:**
   - `burgundy_on_2026_terms` (`tests/catalog_variants.py`) keeps the mechanics tests that need a strong Burgundy;
   - real-seed companions pin "no acquisition is worth making";
   - three vacuous guards gained controls;
   - real-seed tests cover Burgundy's ₹1L Travel EDGE cap and the 1,50,000 cap biting a plan;
   - a pipeline test proves the card flag keeps Burgundy out of plans;
   - every other golden was recomputed by hand.

   851 pass. Ruff and `mypy app` are clean.

### Ready once a source confirms it

- Atlas zero-earn rows for fuel and utilities, if W1 says so (§2).

### Blocked by schema gaps

Shared with HDFC where marked; each gap is listed once in [`hdfc.md`](hdfc.md) §5.

- **effective-from dates:**
  - Atlas's annual fee rises on 1 Jul 2027;
  - Burgundy's fee rises and its waiver changes on 1 Jul 2027;
  - Burgundy's no-pooling rule starts 1 Apr 2027;
  - Amex Platinum Travel's lounge gate rises on 1 Jan 2027.
- **accelerated-above-threshold earn:** Burgundy's 24 per ₹200 above ₹1.5L a month from 2027, capped at 40,000 points a month
- **a shared cap pool:** Axis's Group A cap is shared by every Group A partner. Plans are exact, because each currency goes to the goal's one program. Portfolio View prints "Up to N miles a year" on each Group A link, so Atlas shows 15,000 three times, which reads as 45,000. The link notes say "shared", but Portfolio View doesn't render notes
- **eligibility gates:** Burgundy's relationship requirement (A4)
- voucher milestones: Burgundy's Yatra voucher (shared)
- categories for insurance, gold, rent, wallet and government (shared)
- ₹-per-point valuations: none sourced for Axis yet (shared)
