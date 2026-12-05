"""Seed parsing → CatalogSnapshot. The real seeds ARE the fixture: these tests
are the 'seeds pass validation in CI' exit criterion (build plan Phase 1)."""

from decimal import Decimal
from pathlib import Path

import yaml

from app.domain import CatalogSnapshot, SpendCategory
from app.knowledge.seed_catalog import load_seed_snapshot, load_unverified_ids, seed_id

# ── Snapshot shape ────────────────────────────────────────────────────────


def test_loads_full_mvp_catalog(snapshot: CatalogSnapshot) -> None:
    assert len(snapshot.cards) == 9  # 2026-07-04 expansion: +Amex Plat Charge, Magnus→Burgundy
    assert len(snapshot.currencies) == 7
    assert len(snapshot.partners) == 4  # +Marriott Bonvoy, +Accor ALL (hotel)
    assert len(snapshot.transfer_links) == 18  # 6 KrisFlyer + 3 Maharaja + 4 Bonvoy + 5 Accor
    assert len(snapshot.award_charts) == 3  # India → Singapore Y/J/F (LON/NYC removed 2026-11-22)
    banks = {card.bank for card in snapshot.cards}
    assert banks == {"HDFC", "HSBC", "Axis", "Amex", "SBI"}


def test_every_card_has_a_default_category(snapshot: CatalogSnapshot) -> None:
    for card in snapshot.cards:
        slugs = {rule.category_slug for rule in snapshot.category_rules if rule.card_id == card.id}
        assert SpendCategory.DEFAULT in slugs, f"{card.card_name} lacks a default category"


def test_ids_are_deterministic_across_loads(seed_dir: Path, snapshot: CatalogSnapshot) -> None:
    """Same seeds ⇒ byte-identical snapshot — the determinism invariant starts here."""
    again = load_seed_snapshot(seed_dir)
    assert again == snapshot
    assert again.version == snapshot.version
    assert seed_id("card", "hdfc-infinia") == seed_id("card", "hdfc-infinia")
    assert seed_id("card", "hdfc-infinia") != seed_id("currency", "hdfc-infinia")


# ── Golden values traceable to the research doc ──────────────────────────


def test_golden_infinia_krisflyer_ratio_is_1_to_1(snapshot: CatalogSnapshot) -> None:
    """Research §1: HDFC Infinia/DCB tier → KrisFlyer at 1:1 (NOT the old 2:1
    example from db-schema-v1 — the research doc supersedes it)."""
    currency_id = seed_id("currency", "hdfc-rp-premium")
    partner_id = seed_id("partner", "krisflyer")
    link = next(
        li
        for li in snapshot.transfer_links
        if li.currency_id == currency_id and li.partner_id == partner_id
    )
    assert (link.ratio_from, link.ratio_to) == (1, 1)


def test_golden_atlas_bottleneck(snapshot: CatalogSnapshot) -> None:
    """Axis "Important updates to your ATLAS Credit Card" (coverage dossier
    axis.md, S1): from 01-01-2027 "Group A: 2 EDGE Miles = 1 Partner Mile".
    KrisFlyer is Group A, hard-capped at 30,000 EDGE Miles per calendar year
    ⇒ max 15,000 KrisFlyer miles/year via this link (was 60,000 at 1:2)."""
    link = next(
        li
        for li in snapshot.transfer_links
        if li.currency_id == seed_id("currency", "axis-edge-miles")
        and li.partner_id == seed_id("partner", "krisflyer")
    )
    assert (link.ratio_from, link.ratio_to) == (2, 1)
    assert link.max_transfer_points == 30000
    assert link.max_transfer_points * link.ratio_to // link.ratio_from == 15000


def test_golden_magnus_burgundy_bottleneck(snapshot: CatalogSnapshot) -> None:
    """Axis "Important updates to your MAGNUS for BURGUNDY Credit Card"
    (axis.md, S4), effective 01-01-2027: Group A "1.5 Lakh EDGE REWARD
    Points" a calendar year at "5 EDGE REWARD Points= 2 Partner Miles".
    ⇒ max 60,000 KrisFlyer miles/year (was 1,60,000: 2,00,000 at 5:4)."""
    link = next(
        li
        for li in snapshot.transfer_links
        if li.currency_id == seed_id("currency", "axis-edge-rewards")
        and li.partner_id == seed_id("partner", "krisflyer")
    )
    assert (link.ratio_from, link.ratio_to) == (5, 2)
    assert link.max_transfer_points == 150_000
    assert link.max_transfer_points * link.ratio_to // link.ratio_from == 60_000


# Axis's "Terms & Conditions for Points/Miles Transfer Program" on Travel EDGE
# (traveledge.axis.bank.in/travel/common/termsandcondition, read 2026-12-04;
# coverage dossier axis.md, S3). Columns: "Atlas Credit Card" (EDGE Miles) and
# "Magnus for Burgundy Credit Card" (EDGE REWARD Points). All three partners
# are in Group A, so they share one cap per currency a calendar year.
# Minimums: "500" EDGE MILES, "300" EDGE REWARD Points.
#
# Ratios and caps are the ones in force from 01-01-2027, from Axis's own
# notices (axis.md A1: a plan transfers after that date):
#   Atlas (S1)            "Group A: 2 EDGE Miles = 1 Partner Mile"; cap
#                         30,000 (S3). Today: 1:2 to KrisFlyer and Air India.
#   Magnus Burgundy (S4)  Group A "1.5 Lakh EDGE REWARD Points" a year,
#                         "5 EDGE REWARD Points= 2 Partner Miles/ Points".
#                         Today: 5:4 to KrisFlyer and Air India, cap 2,00,000.
#
# Axis states processing time in working days (Mon–Fri). The engine counts
# calendar days, so the seed holds the worst case, a request placed on a
# Friday: n working days end n + 2·ceil(n/5) calendar days later.
#   KrisFlyer "Upto 10 working days" → 10 + 2·2 = 14
#   Air India "Upto 5 working days"  →  5 + 2·1 =  7
#   ALL       "Upto 1 working day"   →  1 + 2·1 =  3
AXIS_TRAVEL_EDGE: dict[tuple[str, str], tuple[tuple[int, int], int, int, int]] = {
    # (currency, partner): ((ratio_from, ratio_to), minimum, annual cap, working days)
    ("axis-edge-miles", "krisflyer"): ((2, 1), 500, 30_000, 10),
    ("axis-edge-miles", "maharaja-club"): ((2, 1), 500, 30_000, 5),
    ("axis-edge-miles", "accor-all"): ((2, 1), 500, 30_000, 1),
    ("axis-edge-rewards", "krisflyer"): ((5, 2), 300, 150_000, 10),
    ("axis-edge-rewards", "maharaja-club"): ((5, 2), 300, 150_000, 5),
    ("axis-edge-rewards", "accor-all"): ((5, 2), 300, 150_000, 1),
}


def test_golden_axis_links_match_the_travel_edge_tnc(snapshot: CatalogSnapshot) -> None:
    links = {(li.currency_id, li.partner_id): li for li in snapshot.transfer_links}
    axis = {seed_id("currency", "axis-edge-miles"), seed_id("currency", "axis-edge-rewards")}
    expected = {(seed_id("currency", c), seed_id("partner", p)) for c, p in AXIS_TRAVEL_EDGE}
    # Exactly these: Axis's page keeps its Marriott Bonvoy row commented out.
    assert {route for route in links if route[0] in axis} == expected

    for (currency, partner), (ratio, minimum, cap, working) in AXIS_TRAVEL_EDGE.items():
        link = links[(seed_id("currency", currency), seed_id("partner", partner))]
        where = f"{currency} → {partner}"
        assert (link.ratio_from, link.ratio_to) == ratio, where
        assert link.min_transfer_points == minimum, where
        assert link.max_transfer_points == cap, where
        calendar = working + 2 * -(-working // 5)
        assert (link.processing_days_min, link.processing_days_max) == (0, calendar), where


def test_golden_magnus_burgundy_earn_from_axis_2027_notice(
    snapshot: CatalogSnapshot, seed_dir: Path
) -> None:
    """Axis "Important updates to your MAGNUS for BURGUNDY Credit Card"
    (axis.md, S4), effective 01-01-2027: base "12 EDGE REWARD Points per INR
    200" = 6.00/₹100; Travel EDGE "5X EDGE REWARD Points (60 points per INR
    200 spent) on Travel EDGE bookings of up to INR 1 Lakhs cumulatively in a
    calendar month. Thereafter, you will earn 12" = 30.00/₹100, ₹1,00,000 a
    month, then base. Both rules are issuer-sourced and unflagged; the card
    row stays flagged for eligibility (a Burgundy relationship, blog-only and
    not modelled: axis.md A4), so the card is still withheld."""
    burgundy = seed_id("card", "axis-magnus-burgundy")
    card = next(c for c in snapshot.cards if c.id == burgundy)
    assert card.base_earn_rate == Decimal("6.00")
    rules = {r.category_slug: r for r in snapshot.category_rules if r.card_id == burgundy}
    travel = rules[SpendCategory.TRAVEL]
    assert travel.earn_rate == Decimal("30.00")
    assert travel.monthly_cap_inr == 100_000
    assert travel.requires_portal == "Axis Travel EDGE"
    assert travel.over_cap_earn == "base_rate"
    assert rules[SpendCategory.DEFAULT].earn_rate == Decimal("6.00")

    flags = load_unverified_ids(seed_dir)
    assert burgundy in flags
    for slug in ("default", "travel"):
        rule_id = seed_id("category", f"axis-magnus-burgundy:{slug}")
        assert rules[SpendCategory(slug)].id == rule_id  # the id the flag file uses
        assert rule_id not in flags, slug


def test_axis_links_are_verified(seed_dir: Path) -> None:
    """The issuer page gives every engine-read field above. The fee is the one
    exception: Axis's transfer T&C, MITC and schedule of charges are silent on
    it, so the secondary ₹199 + GST stays, as HDFC's blog-sourced figures do
    (hdfc.md D2). Not confirmed either way: a wrong fee would misstate fee
    totals and the ranking's cost term, never miles."""
    flags = load_unverified_ids(seed_dir)
    for currency, partner in AXIS_TRAVEL_EDGE:
        assert seed_id("transfer_link", f"{currency}:{partner}") not in flags, (currency, partner)


def test_golden_amex_mr_ratio_2_to_1(snapshot: CatalogSnapshot) -> None:
    link = next(
        li
        for li in snapshot.transfer_links
        if li.currency_id == seed_id("currency", "amex-mr")
        and li.partner_id == seed_id("partner", "krisflyer")
    )
    assert (link.ratio_from, link.ratio_to) == (2, 1)


def test_golden_dcb_quarterly_milestone(snapshot: CatalogSnapshot) -> None:
    """Research §4: HDFC DCB — 10,000 RP on ₹4L quarterly spend."""
    milestone = next(
        m
        for m in snapshot.milestones
        if m.card_id == seed_id("card", "hdfc-diners-black") and m.milestone_type == "spend_bonus"
    )
    assert milestone.spend_threshold_inr == 400000
    assert milestone.bonus_points == 10000
    assert milestone.period == "quarterly"


def test_golden_infinia_base_rate(snapshot: CatalogSnapshot) -> None:
    card = next(c for c in snapshot.cards if c.id == seed_id("card", "hdfc-infinia"))
    assert card.base_earn_rate == Decimal("3.33")


def test_golden_closed_to_new_applicants(snapshot: CatalogSnapshot) -> None:
    """Three cards are closed to new applicants; Stage 7's one-new-card
    archetype must never recommend acquiring them, but existing holders keep
    full support.
    - Atlas: discontinued for new applicants (catalog-expansion log, 2026-07-04).
    - Amex Platinum Travel + Platinum Charge: Amex India states "We are
      temporarily pausing the acceptance of new card applications in India"
      on both product pages (checked 2026-11-02)."""
    closed = {
        seed_id("card", "axis-atlas"),
        seed_id("card", "amex-platinum-travel"),
        seed_id("card", "amex-platinum-charge"),
    }
    for card in snapshot.cards:
        assert card.acquirable is (card.id not in closed), card.card_name


def test_every_capped_seed_rule_states_its_overflow(snapshot: CatalogSnapshot) -> None:
    """Golden overflow behaviour per capped rule (issuer terms, 2026-11-02):
    SBI online + offline pay NOTHING past ₹2,000 cashback/cycle; Atlas T&C
    pays the 2/₹100 base rate past ₹2L. HDFC SmartBuy and Magnus Travel EDGE
    are base_rate but needs_verification (not issuer-sourced). HSBC
    TravelOne travel (cap added 2026-11-06) pays the 2/₹100 base rate past
    its cap per HSBC's own service guide. HDFC groceries + utilities (added
    2026-11-22, MITC v4.18 p.24 (m)/(n)) cap the POINTS earned at 2,000 RP a
    calendar month, so spend past the cap earns nothing more."""
    from app.domain import OverCapEarn

    expected = {
        "sbi-cashback:online": OverCapEarn.NOTHING,
        "sbi-cashback:default": OverCapEarn.NOTHING,
        "axis-atlas:travel": OverCapEarn.BASE_RATE,
        "hdfc-infinia:travel": OverCapEarn.BASE_RATE,
        "hdfc-diners-black:travel": OverCapEarn.BASE_RATE,
        "axis-magnus-burgundy:travel": OverCapEarn.BASE_RATE,
        "hsbc-travelone:travel": OverCapEarn.BASE_RATE,
        "hdfc-infinia:groceries": OverCapEarn.NOTHING,
        "hdfc-infinia:utilities": OverCapEarn.NOTHING,
        "hdfc-diners-black:groceries": OverCapEarn.NOTHING,
        "hdfc-diners-black:utilities": OverCapEarn.NOTHING,
        "hdfc-regalia-gold:groceries": OverCapEarn.NOTHING,
        "hdfc-regalia-gold:utilities": OverCapEarn.NOTHING,
    }
    by_id = {seed_id("category", key): value for key, value in expected.items()}
    capped = [
        r
        for r in snapshot.category_rules
        if r.monthly_cap_inr is not None
        or r.quarterly_cap_inr is not None
        or r.annual_cap_inr is not None
    ]
    assert {r.id for r in capped} == set(by_id)
    for rule in capped:
        assert rule.over_cap_earn == by_id[rule.id], rule.category_label
    sbi_offline = next(r for r in capped if r.id == seed_id("category", "sbi-cashback:default"))
    # ₹2,000 max offline cashback per cycle ÷ 1% = ₹2,00,000 of spend.
    assert sbi_offline.monthly_cap_inr == 200_000


def test_sbi_cashback_has_no_transfer_links(snapshot: CatalogSnapshot) -> None:
    """The deliberate negative case (build plan §6)."""
    sbi_currency = seed_id("currency", "sbi-cashback-inr")
    assert not any(li.currency_id == sbi_currency for li in snapshot.transfer_links)


# ── Provenance discipline (build plan §6) ─────────────────────────────────


def test_every_seed_row_carries_source_and_verified_on(seed_dir: Path) -> None:
    def check_rows(rows: list[dict[str, object]], file: str) -> None:
        for row in rows:
            assert row.get("source"), f"{file}: row missing source: {row}"
            assert row.get("verified_on"), f"{file}: missing verified_on"
            for child_key in ("categories", "milestones"):
                children = row.get(child_key)
                if isinstance(children, list):
                    check_rows(children, f"{file}[{child_key}]")

    for path in sorted(seed_dir.glob("*.yaml")):
        rows = yaml.safe_load(path.read_text())
        assert isinstance(rows, list) and rows, f"{path.name} should be a non-empty list"
        check_rows(rows, path.name)


# Issuer domains whose terms may state a cap's overflow behaviour as fact.
_ISSUER_DOMAINS = (
    "sbicard.com",
    "axis.bank.in",
    "axisbank.com",
    "hdfcbank.com",
    "hdfc.bank.in",  # HDFC and HSBC India moved to .bank.in in 2026; the
    "hsbc.co.in",  # old domains now 301 there, and both are the issuer.
    "hsbc.bank.in",
    "americanexpress.com",
)


def _is_issuer_url(value: str) -> bool:
    from urllib.parse import urlparse

    host = urlparse(value.strip()).hostname or ""
    return value.strip().startswith("https://") and any(
        host == domain or host.endswith("." + domain) for domain in _ISSUER_DOMAINS
    )


def test_unsourced_overflow_keeps_its_rule_unverified(seed_dir: Path) -> None:
    """Every capped category rule names where its `over_cap_earn` came from
    in `over_cap_earn_source`: an issuer https URL, or "secondary: …".
    A rule whose overflow is NOT issuer-sourced must stay
    needs_verification: true — breadth never earns the right to state a
    guess as fact (CLAUDE.md, tiered coverage)."""
    cards = yaml.safe_load((seed_dir / "cards.yaml").read_text())
    capped_seen = 0
    for card in cards:
        for rule in card.get("categories", []):
            if not any(
                rule.get(k) is not None
                for k in ("monthly_cap_inr", "quarterly_cap_inr", "annual_cap_inr")
            ):
                assert "over_cap_earn_source" not in rule, (card["slug"], rule["category_slug"])
                continue
            capped_seen += 1
            where = f"{card['slug']}:{rule['category_slug']}"
            source = rule.get("over_cap_earn_source")
            assert isinstance(source, str) and source.strip(), f"{where}: no over_cap_earn_source"
            sourced = not source.strip().lower().startswith("secondary") and _is_issuer_url(source)
            if not sourced:
                assert rule.get("needs_verification") is True, (
                    f"{where}: over_cap_earn is not issuer-sourced ({source!r}) "
                    "but the row is not needs_verification: true"
                )
    assert capped_seen == 13  # the thirteen capped rules pinned in the golden above


def test_golden_hdfc_category_point_caps_never_overstate(snapshot: CatalogSnapshot) -> None:
    """HDFC caps grocery and utility POINTS at 2,000 RP a calendar month on
    all three cards (MITC v4.18 p.24 (m)/(n)). Seeded as the spend that
    earns exactly 400 whole blocks:
      Infinia, DCB: 5 RP per ₹150 → 400 × ₹150 = ₹60,000
      Regalia Gold: 5 RP per ₹200 → 400 × ₹200 = ₹80,000
    At the cap, the smooth seeded rate must not exceed HDFC's 2,000 RP
    (3.33 × 600 = 1,998; 2.50 × 800 = 2,000)."""
    expected_cap = {
        "hdfc-infinia": 60_000,
        "hdfc-diners-black": 60_000,
        "hdfc-regalia-gold": 80_000,
    }
    for card_slug, cap in expected_cap.items():
        for category in ("groceries", "utilities"):
            rule = next(
                r
                for r in snapshot.category_rules
                if r.id == seed_id("category", f"{card_slug}:{category}")
            )
            assert rule.monthly_cap_inr == cap, (card_slug, category)
            assert rule.earn_rate * cap / 100 <= 2_000, (card_slug, category)


def test_overflow_source_classifier() -> None:
    assert _is_issuer_url("https://www.sbicard.com/sbi-card-en/assets/docs/pdf/x.pdf")
    assert _is_issuer_url("https://www.axis.bank.in/docs/x.pdf")
    assert _is_issuer_url("https://www.hsbc.bank.in/content/dam/x.pdf")
    assert not _is_issuer_url("https://hsbc.bank.in.evil.example/x")
    assert not _is_issuer_url("https://insideflyer.com/posts/hdfc")
    assert not _is_issuer_url("https://www.sbicard.com.evil.example/x")
    assert not _is_issuer_url("http://www.sbicard.com/x")  # not https


def test_version_ignores_decimal_trailing_zeros(snapshot: CatalogSnapshot) -> None:
    """3.33 and 3.330 are the same content — the version hash must agree,
    or a NUMERIC(6,2) DB column could 'change' the catalog version."""
    padded_rules = tuple(
        r.model_copy(update={"earn_rate": Decimal(str(r.earn_rate) + "0")})
        for r in snapshot.category_rules
    )
    padded = snapshot.model_copy(update={"category_rules": padded_rules})
    from app.knowledge.versioning import content_version

    groups = lambda s: [  # noqa: E731
        s.currencies,
        s.partners,
        s.transfer_links,
        s.cards,
        s.category_rules,
        s.milestones,
        s.award_charts,
    ]
    assert content_version(groups(padded)) == content_version(groups(snapshot))


def test_db_read_queries_are_order_deterministic() -> None:
    """Every catalog SELECT in store.py must ORDER BY id — Postgres row order
    is undefined otherwise, and snapshot equality is order-sensitive
    (reviewer finding, 2026-07-04)."""
    from pathlib import Path

    import app.knowledge.store as store

    source = Path(store.__file__).read_text()
    # 10 since migration 0010 added card_fee_waivers.
    assert source.count("WHERE is_active ORDER BY id") == 10


def test_portal_gated_rules_are_exactly_the_issuer_portal_rates(
    snapshot: CatalogSnapshot,
) -> None:
    """Golden: the three bonus rates that only apply when booked through the
    issuer's own portal (HDFC SmartBuy; Axis Travel EDGE). Atlas earns its
    travel rate on direct airline/hotel bookings too, and TravelOne on any
    airline / aggregator MCC — neither is gated."""
    gated = {
        r.id: r.requires_portal for r in snapshot.category_rules if r.requires_portal is not None
    }
    assert gated == {
        seed_id("category", "hdfc-infinia:travel"): "HDFC SmartBuy",
        seed_id("category", "hdfc-diners-black:travel"): "HDFC SmartBuy",
        seed_id("category", "axis-magnus-burgundy:travel"): "Axis Travel EDGE",
    }
