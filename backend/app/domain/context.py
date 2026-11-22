"""Stage 4 output: PlanningContext — everything the deterministic core may know.

Frozen by construction. Flow B (simulation replay) never mutates a context; it
builds a new one. Same goal + same context + same snapshot version ⇒
byte-identical results (the standing determinism test).
"""

from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.domain.catalog import CatalogSnapshot
from app.domain.enums import SpendCategory, WithheldReason
from app.domain.goal import RewardRequirement, TravelGoal


class WithheldItem(BaseModel):
    """Something a goal plan left out because it rests on an unverified row.

    Names only. The figure itself is never carried: an unverified number is
    removed, not shown with a label (decision logs
    2026-11-17-best-card-verified-only.md and 2026-11-22-goal-engine-verified-only.md).
    """

    model_config = ConfigDict(frozen=True)

    card_id: UUID
    bank: str
    card_name: str
    in_wallet: bool = Field(description="False: a card the plan could have suggested adding")
    acquirable: bool = Field(
        default=True, description="Can be applied for today; decides whether it is named"
    )
    reason: WithheldReason
    category_slug: SpendCategory | None = Field(
        default=None, description="Set for EARN_RATE: the one category not used"
    )
    program_id: UUID | None = Field(default=None, description="Set for TRANSFER")
    program_name: str | None = None

    def sort_key(self) -> tuple[bool, str, str, int, str, str]:
        """Held cards first, then by name; input order never shows through."""
        return (
            not self.in_wallet,
            self.card_name,
            str(self.card_id),
            list(WithheldReason).index(self.reason),
            self.category_slug.value if self.category_slug else "",
            self.program_name or "",
        )


class WalletCard(BaseModel):
    """A card the user holds, with starting balance (user_cards row)."""

    model_config = ConfigDict(frozen=True)

    card_id: UUID
    current_points_balance: int = Field(ge=0)
    monthly_spend_limit_inr: int | None = None
    is_primary: bool = False


class SpendProfileItem(BaseModel):
    model_config = ConfigDict(frozen=True)

    category_slug: SpendCategory
    monthly_spend_inr: int = Field(gt=0)
    pinned_card_id: UUID | None = Field(
        default=None, description="User pin from simulation_line_items.assigned_card_id"
    )


class SpendProfile(BaseModel):
    """Monthly spend by category — user-declared, or a default template."""

    model_config = ConfigDict(frozen=True)

    items: tuple[SpendProfileItem, ...]
    assumed: bool = Field(
        default=False,
        description="True when a default template was applied — narration must say so",
    )


class ConstraintSet(BaseModel):
    """Hard user constraints. Filter before scoring; preferences only tilt weights."""

    model_config = ConfigDict(frozen=True)

    no_new_cards: bool = False
    max_annual_fees_inr: int | None = None


class PlanningContext(BaseModel):
    """Immutable input to Stages 5–9. The only user-data read in the core (Stage 4)."""

    model_config = ConfigDict(frozen=True)

    user_id: UUID
    goal: TravelGoal
    requirement: RewardRequirement
    snapshot: CatalogSnapshot
    wallet: tuple[WalletCard, ...]
    spend_profile: SpendProfile
    horizon_months: int = Field(gt=0, description="Months until goal.target_date")
    constraints: ConstraintSet = ConstraintSet()
    withheld: tuple[WithheldItem, ...] = Field(
        default=(),
        description="What the verified view left out of this goal's search space "
        "(`knowledge/verified.py`). `snapshot` is already that view; Stage 5 reads "
        "the EARN_RATE entries so a withheld category never falls back to the default "
        "rate.",
    )
