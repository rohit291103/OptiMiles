# HDFC: coverage dossier

**Cards:** Infinia Metal · Diners Club Black Metal (DCB) · Regalia Gold
**Currencies:** `hdfc-rp-premium` (Infinia and DCB) · `hdfc-rp-regalia` (Regalia Gold)
**Status:** **Open.** First pass and seed batch 1 done 2026-11-22: **HDFC now has no flagged rows** (it had 7). Still open: 4 sources to collect (N1–N4), the blog-only transfer rows (they close with N1), D3 (waits on N2), and the schema gaps.
**How this file works:** [`../README.md`](../README.md). Status marks: ✅ issuer-sourced · 🟡 blog-only · 🚩 flagged · 📥 issuer states it, not seeded · ❓ unknown · ⛔ issuer silent.

---

## 1. Sources

### Held (in `docs/TnC-docs/HDFC/`, never committed)

| Id | File | What it is | Version / date |
|---|---|---|---|
| **S1** | `mitc-in-english.pdf` | HDFC MITC for Credit Cards, 50 pages | v4.18, "Updated on 11th November'26" |
| **S2** | `rewards-points-program-terms-and-conditions.pdf` | Infinia-branded Reward Points T&C, clauses 1–18 (2 pages) | latest clause effective 1 Jul 2026 |
| **S3** | `SmartBuy _ Offer Details _ Smartbuy-1.pdf` | SmartBuy offer 15282, Offer Details tab | offer window 01-10-2026 → **30-11-2026**; printed 16-11-2026 |
| S3b | `SmartBuy _ Offer Details _ Smartbuy.pdf`, `…-2.pdf` | the same offer's other tabs | same |

Cited in the seeds but not saved locally: the HDFC fee-waiver page, the Regalia Gold and DCB product pages, and the HDFC Airport Lounge Access Program T&C (effective 2026-07-02).

### Sources we still need (you)

| Id | What | Why it matters |
|---|---|---|
| **N1** | HDFC's own page or T&C for **air-miles / points transfer** (SmartBuy → transfer points), listing every partner and ratio for each card | **The biggest gap.** 6 of our 7 HDFC transfer links rest only on pointsmath.com (§4). |
| **N2** | **Diners Club Black Metal** Reward Points T&C (the DCB counterpart of S2) | S2 is Infinia-only. We model DCB on the same currency as Infinia; if DCB's terms differ, that model is wrong. |
| **N3** | **Regalia Gold** Reward Points T&C, or its product page saved as PDF | Confirms the Regalia-tier ratios, the 5X partner merchants, and whether SmartBuy's "Regalia" column includes Regalia Gold. |
| **N4** | SmartBuy offer page **after 30-11-2026** | S3's window ends then. The 5X/10X rows and their caps must be re-checked against the next window. |

---

## 2. Cards

### Infinia Metal (`hdfc-infinia`)

| Field | Value | Status | Source / action |
|---|---|---|---|
| Joining / annual fee | ₹12,500 / ₹12,500 | ✅ | S1 p.2 fee table |
| Fee waiver | ₹10L retail spend, preceding 12 months; excludes Cash on Call, balance transfers, cash withdrawals | ✅ | S1 p.2. How the 12 months line up with the renewal is ⛔ issuer-silent (D1, decided) |
| Retention rule | From 1 Apr 2026: ₹18L card spend (primary + add-ons) per financial year, or ₹50L relationship value | 📥 schema gap | S1 p.18. No field for it |
| Minimum income | ₹48L | 🟡 | research doc §1 only. Informational |
| Base earn | 5 RP per ₹150 (seeded 3.33 per ₹100) | ✅ | S3 p.5 worked example (333 blocks × 45 bonus = 14,985, so base is 5 per ₹150); S1 p.21 (₹150 blocks). Re-cited 2026-11-22 |
| Earning block | Multiples of ₹150; the remainder earns nothing | 📥 schema gap | S1 p.21. A smooth rate can overstate one transaction by up to ~5 RP. Engine-level |
| SmartBuy flights / hotels | 5X / 10X; bonus capped at 15,000 RP per calendar month (seeded as ₹1,12,500 spend); base rate above it | ✅ | S3 p.2, p.4, p.5. Re-check after 30-11-2026 (**N4**) |
| SmartBuy brand vouchers | 3,000 accelerated RP a month, inside the 15,000 | 📥 informational | S2 cl.18 |
| Fuel | Earns nothing | ✅ | S2 cl.2 |
| Groceries | Capped at 2,000 RP per calendar month | ✅ | S1 p.24 (m); S2 cl.12b. Seeded 2026-11-22: rate 3.33, cap ₹60,000, above it earns nothing |
| Utilities | Capped at 2,000 RP per month (telecom has its own 2,000) | ✅ | S1 p.24 (n); S2 cl.15a–b. Seeded 2026-11-22, as groceries |
| Insurance | Capped at 10,000 RP per month | 📥 schema gap | S1 p.24 (e); S2 cl.5. No `insurance` category |
| Earns nothing | Rent, government payments, EasyEMI, wallet loads, online skill gaming, education paid through apps such as CRED | 📥 schema gap | S1 p.24 (b, g, l); S2 cl.3, 12a, 15c. No categories for these |
| Per-statement cap | 2,00,000 RP | 📥 schema gap | S1 p.26 (z); S2 cl.17. Only binds above ~₹60L of spend in a cycle |
| Milestones | None | ⛔ | None in S1 or S2 |
| Lounge, domestic | Unlimited; swipe the card; Rs 2 charged and reversed | ✅ | Lounge T&C (2026-07-02); S1 p.27 (K) |
| Lounge, international | Priority Pass, unlimited for primary and add-on holders; guests USD 27 + GST | ✅ | Lounge T&C; S1 p.27 |
| Forex markup | 2% | 📥 informational | S1 p.2 fee table |

### Diners Club Black Metal (`hdfc-diners-black`)

| Field | Value | Status | Source / action |
|---|---|---|---|
| Joining / annual fee | ₹10,000 / ₹10,000 | ✅ | HDFC fee-waiver page row "Diners Club Black Metal Card Rs. 10,000 … Spend Rs. 8,00,000". Re-cited 2026-11-22 |
| Fee waiver | ₹8L, preceding 12 months | ✅ | S1 p.2. Window alignment ⛔ issuer-silent (D1) |
| Minimum income | ₹21L | 🟡 | research doc. Informational |
| Base earn | 5 RP per ₹150 (3.33) | ✅ | S1 p.21 (₹150 blocks); S3 p.2 puts DCB in Infinia's 5X/10X column, and the S3 p.5 example fixes the base at 5. Re-cited 2026-11-22. **N2** will confirm it from DCB's own T&C |
| SmartBuy flights / hotels | 5X / 10X; 10,000 bonus RP a month (seeded as ₹75,000) | ✅ | S3 p.2, p.4 |
| Fuel | Earns nothing | ✅ | S1 p.7 |
| Groceries | 2,000 RP a month | ✅ | S1 p.24 (m). Seeded: cap ₹60,000, above it earns nothing |
| Utilities | 2,000 RP a month | ✅ | S1 p.24 (n). Seeded: cap ₹60,000 |
| Insurance | 5,000 RP a month | 📥 schema gap | S1 p.24 (e) |
| Earns nothing | As Infinia | 📥 schema gap | S1 p.24 |
| Per-statement cap | 75,000 RP | 📥 schema gap | S1 p.26 (z) |
| Milestone | 10,000 RP on ₹4L spend in a calendar quarter | ✅ | DCB product page (2026-11-06) |
| Lounge, domestic | Unlimited for primary and add-on holders, no spend condition | ✅ | DCB product page |
| Lounge, international | Unlimited, Diners Club network | ✅ | Cleared 2026-11-22. S1 p.27: "Diners Club Credit Cardholders can use their credit card to avail lounge access outside India". This names the Diners Club programme, the missing piece that kept the row flagged. Also S1 p.27: Diners "card validation charges … will be levied and not reversed" |

### Regalia Gold (`hdfc-regalia-gold`)

| Field | Value | Status | Source / action |
|---|---|---|---|
| Joining / annual fee | ₹2,500 / ₹2,500 | ✅ | product page; S1 p.2 |
| Fee waiver | ₹4L, preceding 12 months | ✅ | S1 p.2. Window alignment ⛔ issuer-silent (D1) |
| Minimum income | ₹12L (salaried, government) | ✅ | product page |
| Base earn | 5 RP per ₹200 (2.50) | ✅ | product page; S1 p.21 (₹200 blocks) |
| 5X partner merchants | Not modelled | ❓ | **N3** |
| SmartBuy accelerated earn | Not seeded | ❓ | S3's column says "Regalia", never "Regalia Gold". **N3** |
| Groceries | 2,000 RP a month | ✅ | S1 p.24 (m) names Regalia Gold. Seeded: rate 2.50, cap ₹80,000, above it earns nothing |
| Utilities | 2,000 RP a month | ✅ | S1 p.24 (n). Seeded: cap ₹80,000 |
| Insurance | 2,000 RP a month ("all other credit cards") | 📥 schema gap | S1 p.24 (e) |
| Per-statement cap | 50,000 RP | ✅ in notes | S1 p.26 (z). Not modelled; binds only near ₹20L in a cycle |
| Milestones | ₹5,000 flight vouchers at ₹5L and ₹7.5L; ₹1,500 vouchers on ₹1.5L quarterly | 📥 schema gap | product page. Milestones can only hold points |
| Lounge, domestic | 3 visits a calendar quarter after ₹60,000 spend in the preceding quarter; swipe | ✅ | product page; S1 p.27 confirms the quarterly spend gate. No HDFC source states a domestic guest rule, so it is now "not stated" (was 0, from cardexpert). Cleared 2026-11-22 |
| Lounge, international | Priority Pass, 6 a calendar year; request it through phone banking after 4 transactions; guests USD 27 + taxes | ✅ | product page; S1 p.9 (m) guests charged USD 27 + taxes per person; S1 p.27 enrollment. Cleared 2026-11-22; the conditions text now says Priority Pass in India is charged |
| ⚠ Priority Pass inside India | **Charged USD 27 + taxes per visit.** Use the card swipe in India, not Priority Pass | 📥 informational | S1 p.9 (m). Worth telling users |

---

## 3. Currencies

| Field | `hdfc-rp-premium` (Infinia, DCB) | `hdfc-rp-regalia` (Regalia Gold) | Source |
|---|---|---|---|
| Expiry | 3 years ✅ | 2 years ✅ (S1 names the 3-year cards; Regalia Gold isn't one of them). Cleared 2026-11-22 | S1 p.23 (a); S2 cl.6 |
| Inactivity | Points cancelled if the card is unused for 365 days 📥 | same 📥 | S1 p.25 (p); S2 cl.7 |
| Card closure | Redeem within 30 days of closure, by manual form only 📥 | same 📥 | S1 p.26 (y) |
| **₹ per point: SmartBuy flights & hotels** | **₹1.00**, up to 70% of the booking 📥 | **₹0.50 if "Regalia" includes Regalia Gold** ❓ (**N3**) | S3 p.3 "Rewards Redemption Calculation"; S1 p.25 (s) 70% |
| ₹ per point: cashback against the statement | not stated ⛔ | **₹0.15** 📥 | S1 p.25 (x) names Regalia Gold |
| Flights & hotels redemption cap | 1,50,000 RP a month (Infinia), 75,000 (DCB) 📥 | 50,000 a month 📥 | S1 p.24 (h). **For Infinia, S2 cl.12c says air-miles transfers count toward the cap.** See §4 |
| Cashback redemption cap | 50,000 RP a month 📥 | 50,000 📥 | S1 p.24 (j); S2 cl.14 |
| Redemption fees | none ✅ | ₹99 + GST per catalogue redemption, ₹50 + GST per cashback redemption 📥 | S1 p.8 (f, g) |

The two ₹-per-point figures marked 📥 are the **first sourced valuations we have**. Tracker: "Sourced ₹-per-point valuations". Seeding them needs a place for valuations in the schema, which doesn't exist yet.

---

## 4. Outbound transfers (Phase B reads this table)

Ratio = HDFC points : partner miles. "Premium" = Infinia and DCB.

| Program | Premium | Regalia tier | In catalog | Status |
|---|---|---|---|---|
| Singapore KrisFlyer | 1:1 | 2:1 | yes | 🟡 pointsmath.com only |
| Air India Maharaja Club | 2:1 | not seeded | yes (premium) | 🟡 pointsmath.com only |
| Marriott Bonvoy | 2:1 | 100:33 | yes | 🟡 pointsmath.com only |
| Accor ALL | 2:1 | 2:1 | yes | Premium ✅ for Infinia (S2 cl.13; seed re-cited 2026-11-22); applying it to DCB is an inference (**N2**). Regalia 🟡 (user-confirmed 2026-08-10 against an infographic) |
| Turkish Miles&Smiles | **2:1** | ? | no | 📥 Infinia (S2 cl.13). New program, so it goes to Phase B |
| Avianca LifeMiles | **2:1** | ? | no | 📥 Infinia (S2 cl.13). Phase B |
| Finnair Plus (Avios) | 1:1 (claimed) | 2:1 (claimed) | no | ❓ infographic only ([`hdfc-transfer-partner-infographics-v1.md`](../../hdfc-transfer-partner-infographics-v1.md)) |
| Air France-KLM Flying Blue | 1:1 (claimed) | 2:1 (claimed) | no | ❓ infographic only |
| British Airways / Qatar (Avios) | 2:1 (claimed) | ? | no | ❓ infographic only |
| Every other HDFC partner | ? | ? | — | ❓ **N1** |

**Rules that apply to every link:**

| Field | Seeded | Status |
|---|---|---|
| Minimum transfer | 1,000 points | 🟡 pointsmath; the seed's own note says "unconfirmed" |
| Fee | ₹0 | 🟡. Not stated in S1 or S2 |
| Processing time | KrisFlyer 7–10 days; Maharaja 2–4; hotels 0–1 | 🟡 pointsmath |
| **Monthly cap** | **none (uncapped)** | 📥 **schema gap.** S2 cl.12c: Infinia's flights, hotels **and air-miles transfers** share a 1,50,000 RP monthly cap. The seeds say "uncapped". The cap is **per card and per month**, but our transfer caps are per currency and per year, so it cannot be stored as is. It rarely binds (it is 18L points a year), but it is the issuer's rule |

---

## 5. Open items

### Decisions (all taken 2026-11-22)

- **D1: fee-waiver "year". Decided: option A.** HDFC's documents never say how the 12-month window lines up with the renewal (S1 p.2; the fee page says "12 billing cycles of your anniversary year"). It is treated as ⛔ issuer-silent: the "12 months before renewal" model stays, and the 3 flags are cleared. The conditions text already says counts near the window's start may differ by a few days.
- **D2: blog-sourced ratios marked verified. Decided: leave them as they are until N1.** 6 of the 7 HDFC links rest on pointsmath.com alone. If HDFC's own transfer page (N1) can't be found, flag them then.
- **D3: does DCB share Infinia's currency?** If N2 shows DCB transfers differently from Infinia, `hdfc-rp-premium` splits in two. This waits on N2.

### Seed batch 1: applied 2026-11-22

The user confirmed the PDF data as verified. Catalog `cat-eda2f5df6edd` → **`cat-55c2f1f93095`**; flagged rows across all seeds went from 23 to **16**.

1. Added `groceries` and `utilities` capped rows on all 3 cards (6 rows). Above the cap they earn nothing. Caps: ₹60,000 for Infinia and DCB, ₹80,000 for Regalia Gold. A golden test pins the check: 3.33 × 600 = 1,998 RP and 2.50 × 800 = 2,000 RP, both within HDFC's 2,000.
2. Cleared the 3 fee-waiver flags (D1).
3. Cleared the `hdfc-rp-regalia` currency flag (S1 p.23). Regalia Gold's transfers are back in Best Card and goal plans. Their ratios are still pointsmath's (D2).
4. Cleared DCB's international lounge (S1 p.27).
5. Regalia Gold lounges: the domestic guest rule is now "not stated", and the Priority Pass row cites S1 p.9 and p.27. Both are cleared.
6. Changed sources only, no values: the Infinia and DCB card rows, and the premium → Accor link.

### Blocked by schema gaps (not this pass)

Each gap is listed once, for every issuer:

- insurance, rent, government and wallet categories (the tracker's "vocabulary decision")
- per-statement point caps
- per-card monthly transfer and redemption caps
- voucher milestones
- earning-block rounding
- a retention-rule field
- ₹-per-point valuations
