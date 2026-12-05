"""Stage 5 — opportunity enumeration over the real seed catalog.

The search space contract: one opportunity per (eligible card × profile
category), priced at the blended cap-aware rate for routing that WHOLE
category's spend to that card — the granularity at which Stage 7 allocates.
"""

from datetime import date
from decimal import Decimal
from uuid import uuid4

from app.domain import (
    CatalogSnapshot,
    GoalResolution,
    OpportunitySet,
    OverCapEarn,
    ParsedGoalIntent,
    PlanningContext,
    RewardOpportunity,
    SpendCategory,
    SpendProfile,
    SpendProfileItem,
    TravelGoal,
    WalletCard,
)
from app.knowledge.goal_resolution import resolve_goal
from app.knowledge.requirements import estimate_requirement
from app.knowledge.seed_catalog import seed_id
from app.valuation.opportunities import enumerate_opportunities

TODAY = date(2026, 7, 4)


def _context(
    snapshot: CatalogSnapshot,
    spend: dict[SpendCategory, int] | None = None,
    wallet_slugs: tuple[str, ...] = ("hdfc-infinia",),
) -> PlanningContext:
    intent = ParsedGoalIntent(
        origin_city="Hyderabad",
        destination_city="Singapore",
        cabin_class="business",
        timeline_months=8,
        num_passengers=2,
        confidence=0.95,
    )
    resolution = resolve_goal(intent, snapshot, today=TODAY)
    assert isinstance(resolution, GoalResolution)
    goal = TravelGoal(id=uuid4(), user_id=uuid4(), status="active", **resolution.model_dump())
    spend = (
        spend if spend is not None else {SpendCategory.TRAVEL: 40_000, SpendCategory.DINING: 30_000}
    )
    return PlanningContext(
        user_id=goal.user_id,
        goal=goal,
        requirement=estimate_requirement(goal, snapshot, buffer_pct=5.0),
        snapshot=snapshot,
        wallet=tuple(
            WalletCard(card_id=seed_id("card", slug), current_points_balance=20_000)
            for slug in wallet_slugs
        ),
        spend_profile=SpendProfile(
            items=tuple(
                SpendProfileItem(category_slug=cat, monthly_spend_inr=amount)
                for cat, amount in spend.items()
            )
        ),
        horizon_months=8,
    )


def _find(
    opportunities: OpportunitySet, card_slug: str, category: SpendCategory
) -> RewardOpportunity:
    card_id = seed_id("card", card_slug)
    return next(
        o
        for o in opportunities.opportunities
        if o.card_id == card_id and o.category_slug == category
    )


def test_sbi_cashback_yields_zero_opportunities(snapshot: CatalogSnapshot) -> None:
    """Phase 2 exit criterion (build plan §5): no transfer link ⇒ no path to
    KrisFlyer ⇒ SBI never appears in the search space."""
    result = enumerate_opportunities(_context(snapshot))
    sbi = seed_id("card", "sbi-cashback")
    assert not any(o.card_id == sbi for o in result.opportunities)
    assert not any(a.card_id == sbi for a in result.card_aggregates)


def test_every_eligible_card_covers_every_profile_category(snapshot: CatalogSnapshot) -> None:
    """8 eligible cards (9 minus SBI) × 2 profile categories = 16 cells: the
    complete allocation search space, no gaps."""
    result = enumerate_opportunities(_context(snapshot))
    assert len(result.opportunities) == 16
    assert len(result.card_aggregates) == 8


def test_golden_infinia_travel_within_cap(snapshot: CatalogSnapshot) -> None:
    """₹40k travel ≤ ₹150k cap → full SmartBuy rate: 16.65 × 1:1 = 16.65."""
    opp = _find(enumerate_opportunities(_context(snapshot)), "hdfc-infinia", SpendCategory.TRAVEL)
    assert opp.effective_miles_per_100inr == Decimal("16.65")
    assert opp.in_wallet is True


def test_golden_infinia_travel_beyond_cap_blends(snapshot: CatalogSnapshot) -> None:
    """₹200k travel vs the ₹1,12,500 cap → (1,125 × 16.65 + 875 × 3.33) /
    2,000 = 21,645 / 2,000 = 10.8225 pts/₹100 × 1:1 = 10.8225, with a
    valuation note naming the cap (explainability raw material)."""
    context = _context(snapshot, spend={SpendCategory.TRAVEL: 200_000})
    opp = _find(enumerate_opportunities(context), "hdfc-infinia", SpendCategory.TRAVEL)
    assert opp.effective_miles_per_100inr == Decimal("10.8225")
    assert any("cap" in note.lower() for note in opp.valuation_notes)


def test_overflow_that_earns_nothing_blends_against_zero(snapshot: CatalogSnapshot) -> None:
    """Stage 5 prices overflow through the same rule as the projector. With
    Infinia travel flipped to over_cap_earn=nothing, ₹200k travel blends to
    (1,125 × 16.65 + 875 × 0) / 2,000 = 18,731.25 / 2,000 = 9.365625, which
    quantizes (4dp ROUND_DOWN) to 9.3656 pts/₹100 (× 1:1 = 9.3656
    miles/₹100) — not 10.8225 — and the note says so."""
    rules = tuple(
        rule.model_copy(update={"over_cap_earn": OverCapEarn.NOTHING})
        if rule.id == seed_id("category", "hdfc-infinia:travel")
        else rule
        for rule in snapshot.category_rules
    )
    context = _context(
        snapshot.model_copy(update={"category_rules": rules}),
        spend={SpendCategory.TRAVEL: 200_000},
    )
    opp = _find(enumerate_opportunities(context), "hdfc-infinia", SpendCategory.TRAVEL)
    assert opp.earn_rate == Decimal("9.3656")
    assert opp.effective_miles_per_100inr == Decimal("9.3656")
    assert opp.cap_structure.over_cap_earn == OverCapEarn.NOTHING
    assert any("earns nothing" in note for note in opp.valuation_notes)


def test_golden_atlas_travel_rate(snapshot: CatalogSnapshot) -> None:
    """Atlas travel 5 EM/₹100 × 2:1 (Group A from 01-01-2027, Axis's Atlas
    notice) = 5 × 1/2 = 2.50 miles/₹100 (was 10.00 at 1:2) — and the annual
    transfer cap must be surfaced as a note, not hidden."""
    opp = _find(enumerate_opportunities(_context(snapshot)), "axis-atlas", SpendCategory.TRAVEL)
    assert opp.effective_miles_per_100inr == Decimal("2.50")
    assert opp.in_wallet is False
    assert opp.transfer_path.max_transfer_points == 30_000


def test_golden_dining_falls_back_to_default_rate(snapshot: CatalogSnapshot) -> None:
    """No card accelerates dining in the seeds: Infinia dining earns the
    default 3.33 × 1:1 = 3.33, flagged as default-rate in notes."""
    opp = _find(enumerate_opportunities(_context(snapshot)), "hdfc-infinia", SpendCategory.DINING)
    assert opp.effective_miles_per_100inr == Decimal("3.33")
    assert any("default" in note.lower() for note in opp.valuation_notes)


def test_golden_amex_and_magnus_defaults(snapshot: CatalogSnapshot) -> None:
    result = enumerate_opportunities(_context(snapshot))
    amex = _find(result, "amex-platinum-travel", SpendCategory.DINING)
    assert amex.effective_miles_per_100inr == Decimal("1")  # 2.00 × 1/2
    charge = _find(result, "amex-platinum-charge", SpendCategory.DINING)
    assert charge.effective_miles_per_100inr == Decimal("1.25")  # 2.50 × 1/2
    magnus = _find(result, "axis-magnus-burgundy", SpendCategory.DINING)
    assert magnus.effective_miles_per_100inr == Decimal("2.4")  # 6.00 × 2/5 (Burgundy 5:2)


def test_golden_magnus_burgundy_travel_edge_rate(snapshot: CatalogSnapshot) -> None:
    """Travel EDGE 30/₹100 through the Burgundy 5:2 link (Group A from
    01-01-2027, Axis's Burgundy notice) = 12.00 miles/₹100 (₹40k ≤ the ₹1L
    monthly cap). It was 24.00, the catalog's best, at 5:4."""
    opp = _find(
        enumerate_opportunities(_context(snapshot)), "axis-magnus-burgundy", SpendCategory.TRAVEL
    )
    assert opp.effective_miles_per_100inr == Decimal("12.00")
    assert opp.transfer_path.max_transfer_points == 150_000


def test_aggregates_carry_fees_and_welcome_bonus(snapshot: CatalogSnapshot) -> None:
    result = enumerate_opportunities(_context(snapshot))
    atlas = next(a for a in result.card_aggregates if a.card_id == seed_id("card", "axis-atlas"))
    assert atlas.annual_fee_inr == 5_000
    assert atlas.welcome_bonus_points == 2_500  # welcome_bonus milestone
    assert atlas.in_wallet is False
    infinia = next(
        a for a in result.card_aggregates if a.card_id == seed_id("card", "hdfc-infinia")
    )
    assert infinia.in_wallet is True
    assert infinia.welcome_bonus_points == 0


def test_aggregates_carry_acquirable_flag(snapshot: CatalogSnapshot) -> None:
    """Stage 7's one-new-card archetype reads acquirability from the aggregates:
    discontinued Atlas must arrive flagged non-acquirable."""
    result = enumerate_opportunities(_context(snapshot))
    atlas = next(a for a in result.card_aggregates if a.card_id == seed_id("card", "axis-atlas"))
    assert atlas.acquirable is False
    burgundy = next(
        a for a in result.card_aggregates if a.card_id == seed_id("card", "axis-magnus-burgundy")
    )
    assert burgundy.acquirable is True


def test_deterministic_output_order(snapshot: CatalogSnapshot) -> None:
    """Same context ⇒ identical OpportunitySet, including order — the
    byte-replayability invariant applies to intermediate artifacts too."""
    a = enumerate_opportunities(_context(snapshot))
    b = enumerate_opportunities(_context(snapshot))
    assert [o.card_id for o in a.opportunities] == [o.card_id for o in b.opportunities]
    assert a.opportunities == b.opportunities


def test_golden_remaining_cards_all_pinned(snapshot: CatalogSnapshot) -> None:
    """Exit criterion is EVERY (card, category, KrisFlyer) path hand-computed —
    DCB, Regalia Gold and HSBC TravelOne were previously only counted, not
    asserted (reviewer finding, 2026-07-04).

    Hand-computed:
      DCB travel        16.65 pts/₹100 × 1:1           = 16.65
      DCB dining        3.33 (default) × 1:1           = 3.33
      Regalia default   2.50 × 1:2 value (2:1 link)    = 1.2500  (5 RP/₹200 since 15 May 2026)
      HSBC travel       4.00 × 1:1                     = 4.00
      HSBC dining       2.00 (default) × 1:1           = 2.00
    """
    result = enumerate_opportunities(_context(snapshot))
    expectations = [
        ("hdfc-diners-black", SpendCategory.TRAVEL, Decimal("16.65")),
        ("hdfc-diners-black", SpendCategory.DINING, Decimal("3.33")),
        ("hdfc-regalia-gold", SpendCategory.DINING, Decimal("1.2500")),
        ("hsbc-travelone", SpendCategory.TRAVEL, Decimal("4.00")),
        ("hsbc-travelone", SpendCategory.DINING, Decimal("2.00")),
    ]
    for slug, category, expected in expectations:
        actual = _find(result, slug, category).effective_miles_per_100inr
        assert actual == expected, f"{slug}/{category.value}: {actual} != {expected}"


def test_golden_dcb_shares_infinia_currency_blend(snapshot: CatalogSnapshot) -> None:
    """DCB rides the same hdfc-rp-premium currency as Infinia, so it reaches
    KrisFlyer through the same 1:1 link — a currency-sharing regression
    canary (D-1). Its SmartBuy cap is its OWN (₹75,000 = 10,000 bonus RP,
    seeded 2026-11-06), so ₹200k travel blends to (750 × 16.65 + 1,250 ×
    3.33) / 2,000 = 16,650 / 2,000 = 8.3250 pts/₹100 — and through the
    shared 1:1 link, the identical 8.3250 miles/₹100."""
    context = _context(snapshot, spend={SpendCategory.TRAVEL: 200_000})
    opp = _find(enumerate_opportunities(context), "hdfc-diners-black", SpendCategory.TRAVEL)
    assert opp.earn_rate == Decimal("8.3250")
    assert opp.effective_miles_per_100inr == Decimal("8.3250")


# ── Verified only (Week 47 Session 3) ────────────────────────────────────


def test_a_withheld_earn_rate_does_not_fall_back_to_the_default(
    snapshot: CatalogSnapshot,
) -> None:
    """TravelOne's travel rule is unverified. The verified view drops the
    rule, and without the withheld entry Stage 5 would price travel at the
    card's default rate, a figure nobody published for travel. It must skip
    the pair instead, while TravelOne's verified dining rate stays."""
    from app.domain.context import WithheldItem
    from app.domain.enums import WithheldReason
    from app.knowledge.verified import verified_snapshot

    travel_rule = next(
        r.id
        for r in snapshot.category_rules
        if r.card_id == seed_id("card", "hsbc-travelone")
        and r.category_slug == SpendCategory.TRAVEL
    )
    view = verified_snapshot(snapshot, frozenset({travel_rule}))
    context = _context(view, wallet_slugs=("hsbc-travelone",)).model_copy(
        update={
            "withheld": (
                WithheldItem(
                    card_id=seed_id("card", "hsbc-travelone"),
                    bank="HSBC",
                    card_name="TravelOne",
                    in_wallet=True,
                    reason=WithheldReason.EARN_RATE,
                    category_slug=SpendCategory.TRAVEL,
                ),
            )
        }
    )
    pairs = {(o.card_id, o.category_slug) for o in enumerate_opportunities(context).opportunities}
    travelone = seed_id("card", "hsbc-travelone")
    assert (travelone, SpendCategory.TRAVEL) not in pairs
    assert (travelone, SpendCategory.DINING) in pairs
