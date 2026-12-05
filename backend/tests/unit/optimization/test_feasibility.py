"""Stage 6 — the feasibility gate over the real seed catalog.

The bound is a deliberately OPTIMISTIC upper estimate (exact-ratio conversion,
no whole-block flooring, no transfer-timing haircut): it must never falsely
declare a goal infeasible — Simulation (Stage 8) later truths whatever the
generator builds. It IS currency-cap-aware: a hard annual transfer cap
(Atlas 30k, Burgundy 1.5L) bounds real-world miles no matter how much is earned,
and ignoring it would pass structurally impossible goals.

Fixture (unless a test says otherwise): Hyderabad → Singapore, business × 2
pax, horizon 8 ⇒ required 45,000 × 2 = 90,000 miles, buffer 4,500.

Hand-computed reference numbers (seed catalog of 2026-07-04):

  Infinia-wallet earn (travel 40k, dining 30k / month):
      travel 40,000 ≤ ₹1,12,500 SmartBuy cap → 16.65 pts/₹100 → 6,660 pts/mo
      dining default 3.33 → 999 pts/mo             → 7,659 pts/mo
      8 months = 61,272 pts + 20,000 balance = 81,272 → ×1:1 = 81,272 miles

  Burgundy earn (same spend, categories rerouted there):
      travel 30 pts/₹100 → 12,000/mo; dining 6 → 1,800/mo = 13,800/mo
      8 months = 110,400 pts ≤ 1.5L link cap → ×2/5 = 44,160 miles
      + Infinia balance 20,000 (1:1)                  = 64,160 miles
  64,160 < 81,272: at Axis's 2027 5:2 no acquisition lifts this fixture (the
  Diners Club Black Metal ties Infinia's rates; nothing else comes close).

  Tests whose subject is an acquisition that DOES lift the bound price
  Burgundy on the terms seeded until 2026-12-04 (`burgundy_on_2026_terms`:
  5:4, 2L cap, ₹2L travel cap) and say so:
      110,400 pts × 4/5 = 88,320 + 20,000 = 108,320 miles
"""

from datetime import date
from decimal import Decimal
from uuid import uuid4

import pytest

from app.domain import (
    CatalogSnapshot,
    ConstraintSet,
    FeasibilityVerdict,
    GoalResolution,
    ParsedGoalIntent,
    PlanningContext,
    SpendCategory,
    SpendProfile,
    SpendProfileItem,
    TravelGoal,
    WalletCard,
)
from app.knowledge.goal_resolution import resolve_goal
from app.knowledge.requirements import estimate_requirement
from app.knowledge.seed_catalog import seed_id
from app.optimization.feasibility import assess_feasibility
from app.valuation.opportunities import enumerate_opportunities
from tests.catalog_variants import atlas_at_one_to_two, burgundy_on_2026_terms

TODAY = date(2026, 7, 4)


def _context(
    snapshot: CatalogSnapshot,
    spend: dict[SpendCategory, int] | None = None,
    wallet: dict[str, int] | None = None,
    horizon_months: int = 8,
    constraints: ConstraintSet | None = None,
) -> PlanningContext:
    intent = ParsedGoalIntent(
        origin_city="Hyderabad",
        destination_city="Singapore",
        cabin_class="business",
        timeline_months=horizon_months,
        num_passengers=2,
        confidence=0.95,
    )
    resolution = resolve_goal(intent, snapshot, today=TODAY)
    assert isinstance(resolution, GoalResolution)
    goal = TravelGoal(id=uuid4(), user_id=uuid4(), status="active", **resolution.model_dump())
    spend = (
        spend if spend is not None else {SpendCategory.TRAVEL: 40_000, SpendCategory.DINING: 30_000}
    )
    wallet = wallet if wallet is not None else {"hdfc-infinia": 20_000}
    return PlanningContext(
        user_id=goal.user_id,
        goal=goal,
        requirement=estimate_requirement(goal, snapshot, buffer_pct=5.0),
        snapshot=snapshot,
        wallet=tuple(
            WalletCard(card_id=seed_id("card", slug), current_points_balance=balance)
            for slug, balance in wallet.items()
        ),
        spend_profile=SpendProfile(
            items=tuple(
                SpendProfileItem(category_slug=cat, monthly_spend_inr=amount)
                for cat, amount in spend.items()
            )
        ),
        horizon_months=horizon_months,
        constraints=constraints if constraints is not None else ConstraintSet(),
    )


def _assess(context: PlanningContext) -> FeasibilityVerdict:
    return assess_feasibility(enumerate_opportunities(context), context)


NO_NEW_CARDS = ConstraintSet(no_new_cards=True)


# ── The bound, feasible side ──────────────────────────────────────────────


def test_golden_feasible_unconstrained(snapshot: CatalogSnapshot) -> None:
    """Acquisitions allowed → both categories route to Burgundy (best rates,
    on its 2026 terms — the subject is a goal made feasible by acquiring):
    110,400 pts × 4/5 = 88,320 + Infinia balance 20,000 = 108,320 ≥ 90,000."""
    verdict = _assess(_context(burgundy_on_2026_terms(snapshot)))
    assert verdict.feasible is True
    assert verdict.best_case_miles == 108_320
    assert verdict.gap_miles == 90_000 - 108_320  # ≤ 0 when feasible
    assert verdict.tight is False  # 108,320 ≥ 94,500 (required + buffer)
    assert verdict.adjustment_options == ()


def test_on_todays_seed_acquisitions_do_not_lift_the_default_fixture(
    snapshot: CatalogSnapshot,
) -> None:
    """The real seed beside the test above: Burgundy at 5:2 reaches only
    64,160 (module docstring), so allowing acquisitions leaves the bound at
    the wallet's own 81,272 and the goal infeasible."""
    verdict = _assess(_context(snapshot))
    assert verdict.feasible is False
    assert verdict.best_case_miles == 81_272
    assert "add_card" not in [option.kind for option in verdict.adjustment_options]


def test_golden_infeasible_wallet_only(snapshot: CatalogSnapshot) -> None:
    """no_new_cards → Infinia alone: 61,272 + 20,000 = 81,272 < 90,000."""
    verdict = _assess(_context(snapshot, constraints=NO_NEW_CARDS))
    assert verdict.feasible is False
    assert verdict.best_case_miles == 81_272
    assert verdict.gap_miles == 8_728


def test_golden_tight_when_buffer_missed(snapshot: CatalogSnapshot) -> None:
    """travel 49k: 8 × (8,158.5 + 999) = 73,260 + 20,000 = 93,260 —
    clears 90,000 but not 94,500 ⇒ feasible AND tight (Stage 6 failure
    scenario: 'narrate as tight, not certain')."""
    verdict = _assess(
        _context(
            snapshot,
            spend={SpendCategory.TRAVEL: 49_000, SpendCategory.DINING: 30_000},
            constraints=NO_NEW_CARDS,
        )
    )
    assert verdict.feasible is True
    assert verdict.best_case_miles == 93_260
    assert verdict.tight is True


# ── Portfolio assessment ──────────────────────────────────────────────────


def test_golden_portfolio_assessment(snapshot: CatalogSnapshot) -> None:
    """current_capability is always wallet-only (even when acquisitions are
    allowed); balances convert at actual ratios into every linked program."""
    verdict = _assess(_context(snapshot))
    portfolio = verdict.portfolio
    assert portfolio.current_capability_miles == 81_272
    assert portfolio.reward_gap_miles == 90_000 - 81_272
    assert portfolio.convertible_balances_by_program == {
        "KrisFlyer": 20_000,  # 1:1
        "Maharaja Club": 10_000,  # 2:1
        "Marriott Bonvoy": 10_000,  # 2:1
        "ALL - Accor Live Limitless": 10_000,  # 2:1
    }
    assert portfolio.strengths  # deterministic, non-empty for a linked wallet


# ── Adjustment options (the inverse problems) ─────────────────────────────


def test_golden_adjustment_options_wallet_only(snapshot: CatalogSnapshot) -> None:
    """Infeasible 81,272 vs 90,000. Every option is computed, not narrated:
    extend  : H×7,659 + 20,000 ≥ 90,000 → H=10 (96,590; H=9 gives 88,931)
    raise   : +₹10,000/mo travel → +8×1,665 = +13,320 → 94,592
    downgrade: economy = 19,000×2 = 38,000 ≤ 81,272 (bound unchanged)
    No add_card: no single acquisition beats the wallet (module docstring).
    """
    verdict = _assess(_context(snapshot, constraints=NO_NEW_CARDS))
    by_kind = {option.kind: option for option in verdict.adjustment_options}
    assert list(by_kind) == ["extend_timeline", "raise_spend", "downgrade_cabin"]

    extend = by_kind["extend_timeline"]
    assert extend.extend_to_months == 10
    assert extend.resulting_best_case_miles == 96_590

    raise_opt = by_kind["raise_spend"]
    assert raise_opt.raise_category_slug == SpendCategory.TRAVEL.value
    assert raise_opt.raise_spend_by_inr == 10_000
    assert raise_opt.resulting_best_case_miles == 94_592

    downgrade = by_kind["downgrade_cabin"]
    assert downgrade.downgrade_cabin_to == "economy"
    assert downgrade.resulting_best_case_miles == 81_272


def test_golden_adjustment_options_with_an_acquisition_that_helps(
    snapshot: CatalogSnapshot,
) -> None:
    """The same fixture with Burgundy on its 2026 terms, so an acquisition
    lifts the bound and all four option kinds appear, in order:
    add_card: best single acquisition = Burgundy → 108,320 (module docstring)
    slotted second; the other three are as in the test above."""
    verdict = _assess(_context(burgundy_on_2026_terms(snapshot), constraints=NO_NEW_CARDS))
    by_kind = {option.kind: option for option in verdict.adjustment_options}
    assert list(by_kind) == ["extend_timeline", "add_card", "raise_spend", "downgrade_cabin"]
    add = by_kind["add_card"]
    assert add.add_card_id == seed_id("card", "axis-magnus-burgundy")
    assert add.resulting_best_case_miles == 108_320


def test_golden_atlas_transfer_cap_bounds_the_goal(snapshot: CatalogSnapshot) -> None:
    """Atlas-only wallet, travel ₹1L/mo: earn 40,000 EM + 5,000 milestone
    bonuses (3L and 7.5L annual tiers on ₹8L cumulative), but the link cap is
    30,000 EM/year at 2:1 (Group A from 01-01-2027) → exactly 15,000 miles.
    Consequences the options must get
    right: extending the timeline can NEVER fix a saturated cap (no option),
    raising spend can't either (no option); adding a card with headroom can.
    The best is Infinia: travel ₹1L ≤ its ₹1,12,500 SmartBuy cap → 16,650 RP/mo
    × 8 = 133,200 at 1:1. (Burgundy no longer is: its own cap is 1,50,000
    points at 5:2 = 60,000 miles.)"""
    verdict = _assess(
        _context(
            snapshot,
            spend={SpendCategory.TRAVEL: 100_000},
            wallet={"axis-atlas": 0},
            constraints=NO_NEW_CARDS,
        )
    )
    assert verdict.feasible is False
    assert verdict.best_case_miles == 15_000
    kinds = [option.kind for option in verdict.adjustment_options]
    assert "extend_timeline" not in kinds
    assert "raise_spend" not in kinds
    add = next(o for o in verdict.adjustment_options if o.kind == "add_card")
    assert add.add_card_id == seed_id("card", "hdfc-infinia")
    assert add.resulting_best_case_miles == 133_200


def _atlas_add_card_temptation(snapshot: CatalogSnapshot) -> PlanningContext:
    """Infinia wallet (20,000), travel ₹40k + dining ₹60k, no new cards:
    8 × (6,660 + 1,998) + 20,000 = 89,264, 736 short of 90,000. Atlas priced
    at its pre-2027 1:2 (tests/catalog_variants.py) is then the only single
    addition that closes it, by taking dining:
      8 × 1,200 EDGE Miles + 2,500 (₹3L milestone, month 5) + 2,500 (welcome,
      an acquired card) = 14,600 × 2 = 29,200 miles
      53,280 (Infinia travel) + 20,000 + 29,200 = 102,480.
    Every other acquirable card ties or loses to Infinia in both categories.
    At the seeded 2:1 Atlas's dining is 1.0 mile/₹100 and tempts nothing."""
    return _context(
        atlas_at_one_to_two(snapshot),
        spend={SpendCategory.TRAVEL: 40_000, SpendCategory.DINING: 60_000},
        constraints=NO_NEW_CARDS,
    )


def test_add_card_never_proposes_discontinued_atlas(snapshot: CatalogSnapshot) -> None:
    """Atlas is acquirable: false — no adjustment option may recommend it, on
    a fixture where it is the one card that would fix the goal (control
    below). The goal stays unfixed by any card."""
    verdict = _assess(_atlas_add_card_temptation(snapshot))
    assert verdict.best_case_miles == 89_264
    assert "add_card" not in [option.kind for option in verdict.adjustment_options]


def test_control_an_acquirable_atlas_would_be_proposed(snapshot: CatalogSnapshot) -> None:
    """Positive control for the guard above: made acquirable, Atlas IS the
    add_card option, at 102,480. If this fails, the guard has stopped testing
    anything and needs a new temptation."""
    atlas = seed_id("card", "axis-atlas")
    context = _atlas_add_card_temptation(snapshot)
    unguarded = context.snapshot.model_copy(
        update={
            "cards": tuple(
                c.model_copy(update={"acquirable": True}) if c.id == atlas else c
                for c in context.snapshot.cards
            )
        }
    )
    verdict = _assess(context.model_copy(update={"snapshot": unguarded}))
    add = next(o for o in verdict.adjustment_options if o.kind == "add_card")
    assert add.add_card_id == atlas
    assert add.resulting_best_case_miles == 102_480


def test_golden_sbi_wallet_infeasible_with_computed_fixes(
    snapshot: CatalogSnapshot,
) -> None:
    """SBI-only wallet: zero opportunities → capability 0; with acquisitions
    allowed the bound is the best acquisition's routing: Infinia (or the
    Diners Club Black Metal, same rates) 8 × 7,659 = 61,272, short of 90,000.
    Single-change fixes the engine must find:
      extend to 12 months: 12 × 7,659 = 91,908 ✓ (11 gives 84,249)
      raise travel +30k:   8 × (70,000×.1665 + 999) = 8 × 12,654 = 101,232 ✓
                           (+20k gives 8 × 10,989 = 87,912)
      downgrade economy:   38,000 ≤ 61,272 ✓
    No add_card option — acquisitions were never blocked (already counted)."""
    verdict = _assess(_context(snapshot, wallet={"sbi-cashback": 50_000}))
    assert verdict.feasible is False
    assert verdict.best_case_miles == 61_272
    assert verdict.portfolio.current_capability_miles == 0
    by_kind = {option.kind: option for option in verdict.adjustment_options}
    assert list(by_kind) == ["extend_timeline", "raise_spend", "downgrade_cabin"]
    assert by_kind["extend_timeline"].extend_to_months == 12
    assert by_kind["extend_timeline"].resulting_best_case_miles == 91_908
    assert by_kind["raise_spend"].raise_spend_by_inr == 30_000
    assert by_kind["raise_spend"].resulting_best_case_miles == 101_232
    assert by_kind["downgrade_cabin"].resulting_best_case_miles == 61_272


def test_max_annual_fee_constraint_excludes_expensive_cards(snapshot: CatalogSnapshot) -> None:
    """max_annual_fees 10,000 removes Burgundy (30,000) from the acquirable
    set: best routing falls back to the wallet's Infinia rates → 81,272, not
    the unconstrained 108,320. Burgundy is on its 2026 terms so that it is
    worth excluding (on today's seed the bound is 81,272 either way and this
    test would pass without the constraint doing anything)."""
    tempting = burgundy_on_2026_terms(snapshot)
    assert _assess(_context(tempting)).best_case_miles == 108_320  # control
    verdict = _assess(_context(tempting, constraints=ConstraintSet(max_annual_fees_inr=10_000)))
    assert verdict.best_case_miles == 81_272


def test_determinism(snapshot: CatalogSnapshot) -> None:
    context = _context(snapshot, constraints=NO_NEW_CARDS)
    a = assess_feasibility(enumerate_opportunities(context), context)
    b = assess_feasibility(enumerate_opportunities(context), context)
    assert a == b


@pytest.mark.parametrize(("travel", "feasible_case"), [(49_000, True), (40_000, False)])
def test_gap_sign_convention(snapshot: CatalogSnapshot, travel: int, feasible_case: bool) -> None:
    """gap_miles = required − best_case: ≤ 0 exactly when feasible. Wallet
    only: travel 49k reaches 93,260 (feasible), 40k reaches 81,272 (not)."""
    verdict = _assess(
        _context(
            snapshot,
            spend={SpendCategory.TRAVEL: travel, SpendCategory.DINING: 30_000},
            constraints=NO_NEW_CARDS,
        )
    )
    assert verdict.feasible is feasible_case
    assert (verdict.gap_miles <= 0) is feasible_case


def test_bound_is_exact_decimal_not_float(snapshot: CatalogSnapshot) -> None:
    """travel 49k → 8,158.50 pts/mo must accumulate exactly (73,260 + 20,000
    = 93,260) — a float path would drift off this integer."""
    verdict = _assess(
        _context(
            snapshot,
            spend={SpendCategory.TRAVEL: 49_000, SpendCategory.DINING: 30_000},
            constraints=NO_NEW_CARDS,
        )
    )
    assert verdict.best_case_miles == 93_260
    assert Decimal(verdict.best_case_miles) == Decimal("93260")


def test_golden_bound_floors_never_rounds_the_conversion(snapshot: CatalogSnapshot) -> None:
    """The bound's final conversion must FLOOR, not round — an optimistic
    bound that rounds up could pass a goal the whole-block projector can't
    reach. Burgundy-only wallet, travel 40k / dining 30,050:
        8 × (40,000×30 + 30,050×6)/100 = 8 × 13,803 = 110,424 pts (≡ 4 mod 5)
        × 2/5 = 44,169.6 → floor 44,169 (round would give 44,170)."""
    verdict = _assess(
        _context(
            snapshot,
            spend={SpendCategory.TRAVEL: 40_000, SpendCategory.DINING: 30_050},
            wallet={"axis-magnus-burgundy": 0},
            constraints=NO_NEW_CARDS,
        )
    )
    assert verdict.best_case_miles == 44_169  # floored, NOT 44,170
