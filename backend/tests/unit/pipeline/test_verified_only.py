"""Goal plans are built from verified rows only (Week 47 Session 3).

CLAUDE.md: "No optimization recommendation may be built from unverified
rows." Best Card follows it since Session 2; this is the goal engine
(Stages 2–9). Same rule as Best Card (decision log
2026-11-17-best-card-verified-only.md): an unverified figure is removed, not
labelled, and the plan names what it left out (cards and programs, never a
figure).

The main guard is a property test that does not trust the implementation:
inflate every flagged row's numbers in the real seed catalog, run the whole
pipeline, and require the identical plan. If any stage read a flagged row
anywhere, some number would move. A second test proves the inflation does
move plans when the rule is switched off, so the first is not vacuous.
"""

from datetime import date
from decimal import Decimal
from pathlib import Path
from uuid import UUID

import pytest

from app.domain import (
    CatalogSnapshot,
    ConstraintSet,
    FinalRecommendation,
    ParsedGoalIntent,
    SpendCategory,
    SpendProfile,
    SpendProfileItem,
    WalletCard,
)
from app.domain.context import WithheldItem
from app.domain.enums import WithheldReason
from app.knowledge.seed_catalog import load_unverified_ids, seed_id, snapshot_row_ids
from app.optimization.ranking import load_ranking_weights
from app.pipeline.run import (
    FeasibilityProbe,
    RouteUnsupported,
    run_feasibility_probe,
    run_goal_pipeline,
)
from tests.catalog_variants import ATLAS_KF

TODAY = date(2026, 11, 22)
WEIGHTS = load_ranking_weights(Path("config/ranking-weights-v2.yaml"))
USER = UUID("00000000-0000-4000-8000-000000000001")

BURGUNDY = seed_id("card", "axis-magnus-burgundy")
ATLAS = seed_id("card", "axis-atlas")
TRAVELONE = seed_id("card", "hsbc-travelone")
INFINIA = seed_id("card", "hdfc-infinia")
REGALIA = seed_id("card", "hdfc-regalia-gold")

# Every category the engine prices, generously, so every card has something
# to win and a flagged figure would have somewhere to show up.
_EVERY_CATEGORY = SpendProfile(
    items=tuple(
        SpendProfileItem(category_slug=category, monthly_spend_inr=50_000)
        for category in SpendCategory
        if category is not SpendCategory.DEFAULT
    )
)


@pytest.fixture(scope="module")
def flags(seed_dir: Path) -> frozenset[UUID]:
    return load_unverified_ids(seed_dir)


def _intent(cabin: str = "business") -> ParsedGoalIntent:
    return ParsedGoalIntent(
        origin_city="Mumbai",
        destination_city="Singapore",
        cabin_class=cabin,
        timeline_months=8,
        num_passengers=1,
        confidence=0.95,
    )


def _wallet(*card_ids: UUID) -> tuple[WalletCard, ...]:
    return tuple(WalletCard(card_id=c, current_points_balance=10_000) for c in card_ids)


async def _plan(
    snapshot: CatalogSnapshot,
    flags: frozenset[UUID],
    *,
    wallet: tuple[WalletCard, ...],
    spend: SpendProfile = _EVERY_CATEGORY,
    cabin: str = "business",
    constraints: ConstraintSet | None = None,
):
    return await run_goal_pipeline(
        text=None,
        intent=_intent(cabin),
        snapshot=snapshot,
        unverified_ids=flags,
        weights=WEIGHTS,
        buffer_pct=5.0,
        user_id=USER,
        wallet=wallet,
        spend_profile=spend,
        constraints=constraints,
        model=None,
        today=TODAY,
    )


def _comparable(result: FinalRecommendation) -> dict:
    # The goal id is minted per run (see test_run's determinism test).
    return result.model_dump(exclude={"goal": {"id"}, "requirement": {"goal_id"}})


def _inflate(snapshot: CatalogSnapshot, flags: frozenset[UUID]) -> CatalogSnapshot:
    """The same catalog with every number on a flagged row made far more
    attractive. A transfer figure rests on its link, currency and partner,
    so a link is inflated when any of the three is flagged. The version is
    kept, so a leak shows up as a changed plan, not a changed stamp."""

    def rate(value: Decimal) -> Decimal:
        return value * 10 + 1

    return snapshot.model_copy(
        update={
            "cards": tuple(
                c.model_copy(
                    update={
                        "base_earn_rate": rate(c.base_earn_rate),
                        "annual_fee_inr": c.annual_fee_inr // 10,
                        "joining_fee_inr": c.joining_fee_inr // 10,
                    }
                )
                if c.id in flags
                else c
                for c in snapshot.cards
            ),
            "category_rules": tuple(
                r.model_copy(
                    update={
                        "earn_rate": rate(r.earn_rate),
                        "monthly_cap_inr": _wider(r.monthly_cap_inr),
                        "quarterly_cap_inr": _wider(r.quarterly_cap_inr),
                        "annual_cap_inr": _wider(r.annual_cap_inr),
                    }
                )
                if r.id in flags
                else r
                for r in snapshot.category_rules
            ),
            "milestones": tuple(
                m.model_copy(
                    update={
                        "bonus_points": m.bonus_points * 10 + 50_000,
                        "spend_threshold_inr": (
                            None if m.spend_threshold_inr is None else m.spend_threshold_inr // 10
                        ),
                    }
                )
                if m.id in flags
                else m
                for m in snapshot.milestones
            ),
            "transfer_links": tuple(
                link.model_copy(
                    update={
                        "ratio_to": link.ratio_to * 3,
                        "min_transfer_points": link.min_transfer_points // 10,
                        "max_transfer_points": _wider(link.max_transfer_points),
                    }
                )
                if not {link.id, link.currency_id, link.partner_id}.isdisjoint(flags)
                else link
                for link in snapshot.transfer_links
            ),
            "award_charts": tuple(
                a.model_copy(update={"miles_required": a.miles_required // 2})
                if a.id in flags
                else a
                for a in snapshot.award_charts
            ),
        }
    )


def _wider(limit: int | None) -> int | None:
    return None if limit is None else limit * 10


_SCENARIOS = [
    # Every card held: every flagged figure is in reach of the plan.
    pytest.param(lambda s: _wallet(*(c.id for c in s.cards)), "business", id="all-cards"),
    pytest.param(lambda s: _wallet(*(c.id for c in s.cards)), "economy", id="all-cards-economy"),
    # One card held: the add-a-card suggestions are in play.
    pytest.param(lambda s: _wallet(REGALIA), "business", id="acquisitions"),
    pytest.param(lambda s: (), "first", id="empty-wallet"),
]


# ── The property: a flagged row cannot move a plan ───────────────────────


@pytest.mark.parametrize(("wallet_of", "cabin"), _SCENARIOS)
async def test_flagged_rows_cannot_move_any_plan(
    snapshot: CatalogSnapshot, flags: frozenset[UUID], wallet_of, cabin: str
) -> None:
    wallet = wallet_of(snapshot)
    real = await _plan(snapshot, flags, wallet=wallet, cabin=cabin)
    inflated = await _plan(_inflate(snapshot, flags), flags, wallet=wallet, cabin=cabin)
    assert isinstance(real, FinalRecommendation)
    assert _comparable(inflated) == _comparable(real)


async def test_the_inflation_moves_plans_when_the_rule_is_off(
    snapshot: CatalogSnapshot, flags: frozenset[UUID]
) -> None:
    """Without the rule, the same inflation changes the plan, so the
    property above has teeth."""
    wallet = _wallet(*(c.id for c in snapshot.cards))
    real = await _plan(snapshot, frozenset(), wallet=wallet)
    inflated = await _plan(_inflate(snapshot, flags), frozenset(), wallet=wallet)
    assert _comparable(inflated) != _comparable(real)


@pytest.mark.parametrize(("wallet_of", "cabin"), _SCENARIOS)
async def test_flagged_rows_cannot_move_the_feasibility_probe(
    snapshot: CatalogSnapshot, flags: frozenset[UUID], wallet_of, cabin: str
) -> None:
    async def probe(catalog: CatalogSnapshot) -> FeasibilityProbe:
        result = await run_feasibility_probe(
            text=None,
            intent=_intent(cabin),
            snapshot=catalog,
            unverified_ids=flags,
            buffer_pct=5.0,
            user_id=USER,
            wallet=wallet_of(snapshot),
            spend_profile=_EVERY_CATEGORY,
            today=TODAY,
        )
        assert isinstance(result, FeasibilityProbe)
        return result

    assert await probe(_inflate(snapshot, flags)) == await probe(snapshot)


# ── Every row kind, one at a time, independent of today's seed flags ────
#
# The property above runs over the REAL flags, so a kind with nothing flagged
# today (award charts, since London/New York were removed) would pass it
# vacuously. Here one chosen row of each kind is flagged on purpose: the
# inflation must move the outcome with the rule off, and must not with it on.

DCB = seed_id("card", "hdfc-diners-black")


def _rule_id(snapshot: CatalogSnapshot, card: UUID, category: SpendCategory) -> UUID:
    return next(
        r.id for r in snapshot.category_rules if r.card_id == card and r.category_slug == category
    )


def _sea_chart(snapshot: CatalogSnapshot) -> UUID:
    return next(
        a.id
        for a in snapshot.award_charts
        if a.destination_region == "Southeast Asia" and a.cabin_class == "business"
    )


_ONE_ROW = [
    # A held card's row (fees, base rate) barely shows: Infinia has a rule for
    # every category and held fees aren't scored. As a card to ADD, its fees
    # decide the ranking, so it is tested from an empty wallet.
    pytest.param(lambda s: INFINIA, (), id="card"),
    pytest.param(lambda s: _rule_id(s, INFINIA, SpendCategory.TRAVEL), (INFINIA,), id="earn-rate"),
    pytest.param(
        lambda s: seed_id("transfer_link", "hdfc-rp-premium:krisflyer"),
        (INFINIA,),
        id="transfer-link",
    ),
    pytest.param(lambda s: seed_id("currency", "hdfc-rp-premium"), (INFINIA,), id="currency"),
    pytest.param(lambda s: seed_id("partner", "krisflyer"), (INFINIA,), id="partner"),
    pytest.param(
        lambda s: next(m.id for m in s.milestones if m.card_id == DCB), (DCB,), id="milestone"
    ),
    pytest.param(_sea_chart, (INFINIA,), id="award-chart"),
]


def _outcome(result) -> dict:
    if isinstance(result, FinalRecommendation):
        return _comparable(result)
    return result.model_dump()


@pytest.mark.parametrize(("row_of", "held"), _ONE_ROW)
async def test_every_row_kind_is_guarded(
    snapshot: CatalogSnapshot, row_of, held: tuple[UUID, ...]
) -> None:
    flagged = row_of(snapshot)
    assert flagged in snapshot_row_ids(snapshot)
    flags = frozenset({flagged})
    wallet = _wallet(*held)
    inflated = _inflate(snapshot, flags)

    async def outcome(catalog: CatalogSnapshot, rule_flags: frozenset[UUID]) -> dict:
        return _outcome(await _plan(catalog, rule_flags, wallet=wallet))

    # Teeth: with the rule off, this row's inflation changes the outcome.
    assert await outcome(inflated, frozenset()) != await outcome(snapshot, frozenset())
    # The rule: with it on, it cannot.
    assert await outcome(inflated, flags) == await outcome(snapshot, flags)


# ── The plan names what it left out ──────────────────────────────────────


def _named(result: FinalRecommendation) -> set[tuple]:
    return {
        (w.card_name, w.reason, w.category_slug, w.program_name, w.in_wallet)
        for w in result.withheld
    }


_NAMED_WALLET = (BURGUNDY, ATLAS, TRAVELONE, INFINIA)
_NAMED_SPEND = SpendProfile(
    items=(
        SpendProfileItem(category_slug=SpendCategory.TRAVEL, monthly_spend_inr=50_000),
        SpendProfileItem(category_slug=SpendCategory.DINING, monthly_spend_inr=30_000),
    )
)


async def test_the_plan_names_what_it_left_out(
    snapshot: CatalogSnapshot, flags: frozenset[UUID]
) -> None:
    """Hand-derived, KrisFlyer goal, one reason of each kind:
    - Magnus for Burgundy: its card row (fees, base rate) is unverified → out
    - Atlas: its KrisFlyer link is unverified → out of this goal
    - TravelOne: its travel rate is unverified → not used on travel only
    The first and third are today's seed flags. No transfer link in the seeds
    is flagged since 2026-12-04, so this adds one (Atlas → KrisFlyer) to keep
    the TRANSFER reason covered. Infinia is fully verified and named nowhere."""
    result = await _plan(
        snapshot,
        flags | {ATLAS_KF},
        wallet=_wallet(*_NAMED_WALLET),
        spend=_NAMED_SPEND,
    )
    assert isinstance(result, FinalRecommendation)
    assert _named(result) == {
        ("Magnus for Burgundy", WithheldReason.CARD, None, None, True),
        ("Atlas", WithheldReason.TRANSFER, None, "KrisFlyer", True),
        ("TravelOne", WithheldReason.EARN_RATE, SpendCategory.TRAVEL, None, True),
    }

    presented = [result.recommended, *result.alternatives]
    assert presented[0] is not None
    for ranked in presented:
        plan = ranked.strategy
        assert {BURGUNDY, ATLAS}.isdisjoint({*plan.cards_used, *plan.cards_to_acquire})
        assert plan.spend_allocation.get(SpendCategory.TRAVEL) != TRAVELONE
        assert all(m.card_id not in {BURGUNDY, ATLAS} for m in plan.expected_milestones)


async def test_with_todays_seed_flags_a_verified_route_is_not_named(
    snapshot: CatalogSnapshot, flags: frozenset[UUID]
) -> None:
    """Atlas was named here until Axis's Travel EDGE T&C verified its
    KrisFlyer link (2026-12-04), and Regalia Gold until its currency was
    verified (2026-11-22). Both may now be used; only the two rows still
    flagged are named."""
    result = await _plan(snapshot, flags, wallet=_wallet(*_NAMED_WALLET), spend=_NAMED_SPEND)
    assert isinstance(result, FinalRecommendation)
    assert _named(result) == {
        ("Magnus for Burgundy", WithheldReason.CARD, None, None, True),
        ("TravelOne", WithheldReason.EARN_RATE, SpendCategory.TRAVEL, None, True),
    }


async def test_a_flagged_card_row_keeps_its_verified_rules_out_of_plans(
    snapshot: CatalogSnapshot, flags: frozenset[UUID]
) -> None:
    """Decision A4: Magnus for Burgundy's earn rules are verified (Axis's 2027
    notice) but its card row is not (eligibility), so the card stays out of
    every plan. Wallet Burgundy + Atlas + TravelOne, no new cards, so nothing
    out-earns Burgundy on travel: Travel EDGE 30 × 2/5 = 12 miles/₹100 against
    Atlas's 2.5. The control proves that, with the card row cleared, Burgundy
    WOULD carry travel, so the assertion below is not vacuous."""
    wallet = _wallet(BURGUNDY, ATLAS, TRAVELONE)
    no_new_cards = ConstraintSet(no_new_cards=True)

    control = await _plan(
        snapshot, flags - {BURGUNDY}, wallet=wallet, spend=_NAMED_SPEND, constraints=no_new_cards
    )
    assert isinstance(control, FinalRecommendation)
    assert control.recommended is not None
    assert control.recommended.strategy.spend_allocation[SpendCategory.TRAVEL] == BURGUNDY

    result = await _plan(
        snapshot, flags, wallet=wallet, spend=_NAMED_SPEND, constraints=no_new_cards
    )
    assert isinstance(result, FinalRecommendation)
    presented = [r for r in (result.recommended, *result.alternatives) if r is not None]
    assert presented
    for ranked in presented:
        assert BURGUNDY not in {*ranked.strategy.cards_used, *ranked.strategy.cards_to_acquire}
    assert ("Magnus for Burgundy", WithheldReason.CARD) in {
        (w.card_name, w.reason) for w in result.withheld
    }


async def test_no_new_cards_names_only_the_wallet(
    snapshot: CatalogSnapshot, flags: frozenset[UUID]
) -> None:
    result = await _plan(
        snapshot,
        flags,
        wallet=_wallet(BURGUNDY, INFINIA),
        constraints=ConstraintSet(no_new_cards=True),
    )
    assert isinstance(result, FinalRecommendation)
    assert {w.card_name for w in result.withheld} == {"Magnus for Burgundy"}


async def test_a_fully_verified_wallet_names_nothing_it_holds(
    snapshot: CatalogSnapshot, flags: frozenset[UUID]
) -> None:
    result = await _plan(
        snapshot, flags, wallet=_wallet(INFINIA), constraints=ConstraintSet(no_new_cards=True)
    )
    assert isinstance(result, FinalRecommendation)
    assert result.withheld == ()


async def test_withheld_is_sorted_and_carries_no_figures(
    snapshot: CatalogSnapshot, flags: frozenset[UUID]
) -> None:
    result = await _plan(snapshot, flags, wallet=_wallet(*(c.id for c in snapshot.cards)))
    assert isinstance(result, FinalRecommendation)
    assert list(result.withheld) == sorted(result.withheld, key=WithheldItem.sort_key)
    assert set(WithheldItem.model_fields) == {
        "card_id",
        "bank",
        "card_name",
        "in_wallet",
        "acquirable",
        "reason",
        "category_slug",
        "program_id",
        "program_name",
    }


# ── An unverified award chart is not a covered route ─────────────────────


async def test_an_unverified_award_chart_route_is_not_covered(
    snapshot: CatalogSnapshot, flags: frozenset[UUID]
) -> None:
    """The miles target is the plan's foundation: a plan priced against an
    unverified chart row is built from it. So the route is refused, the
    same answer as a route we have no chart for."""
    sea_business = next(
        a.id
        for a in snapshot.award_charts
        if a.destination_region == "Southeast Asia" and a.cabin_class == "business"
    )
    result = await _plan(snapshot, flags | {sea_business}, wallet=_wallet(INFINIA))
    assert isinstance(result, RouteUnsupported)


async def test_a_wallet_of_withheld_cards_plans_without_them(
    snapshot: CatalogSnapshot, flags: frozenset[UUID]
) -> None:
    """Every held card withheld outright: no error. With new cards ruled out
    there is nothing to plan with, said honestly, and the card is named."""
    held_only = await _plan(
        snapshot, flags, wallet=_wallet(BURGUNDY), constraints=ConstraintSet(no_new_cards=True)
    )
    assert isinstance(held_only, FinalRecommendation)
    assert held_only.recommended is None
    assert not held_only.verdict.feasible
    assert [(w.card_name, w.reason) for w in held_only.withheld] == [
        ("Magnus for Burgundy", WithheldReason.CARD)
    ]

    with_new_cards = await _plan(snapshot, flags, wallet=_wallet(BURGUNDY))
    assert isinstance(with_new_cards, FinalRecommendation)
    if with_new_cards.recommended is not None:
        assert BURGUNDY not in with_new_cards.recommended.strategy.cards_used
