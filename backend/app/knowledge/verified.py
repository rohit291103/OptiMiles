"""The verified view of the catalog: what the goal engine may build from.

CLAUDE.md → *Scope: Breadth With Depth*: "No optimization recommendation may
be built from unverified rows." Best Card enforces that inside its own
function. The goal engine cannot: Stages 2–9 read the catalog in a dozen
places, and a filter in any one of them leaks through the others. So the
pipeline hands every stage this view instead, with the flagged rows already
gone, and records what was left out (decision log
2026-11-22-goal-engine-verified-only.md).

Provenance lives in the reviewed YAML, not the snapshot, so the flags arrive
separately as `unverified_ids` (`seed_catalog.load_unverified_ids`).

REMOVAL RULES. Flags never inherit on their own (a card flag covers the card
row's facts, not its separately reviewed rules), but a row that DEPENDS on a
removed row cannot stay:

  card       flagged → gone, with its rules, milestones, lounge access and
                       fee waiver (fees and base rate are the card row's own)
  currency   flagged → its transfer links go. The row itself stays: it is
                       its cards' label (the engine reads only the name), and
                       their points come from the card and its rules
  partner    flagged → gone, with its links and award charts
  lounge program flagged → gone, with the access rows that use it
  anything else flagged (rule, milestone, link, chart, ...) → that row only

A removed category RULE is the one case where removal alone is not enough:
Stage 5 falls back to a card's default rate for a category with no rule, and
the default rate is not what the card earns there. So `withheld_for_goal`
names every such (card, category) pair, and Stage 5 skips those pairs.

LINEAGE. A plan depends on (catalog, flags), and the flags live in the YAML,
not in the catalog's content hash. So the view's `version` is
`<catalog version>+v<flags digest>` whenever any row is flagged: the stamp on
every result (`catalog_snapshot_version`, D-2) then tells two plans apart after
a flag flips. With no flags the view IS the catalog, version unchanged.
"""

import hashlib
from collections.abc import Iterable, Set
from typing import Protocol
from uuid import UUID

from app.domain import (
    Card,
    CatalogSnapshot,
    SpendCategory,
    WalletCard,
    WithheldItem,
    WithheldReason,
)


class _Row(Protocol):
    """Any catalog row: all a flag needs to match is its id."""

    @property
    def id(self) -> UUID: ...


def verification_digest(unverified_ids: Set[UUID]) -> str:
    """A short, stable digest of the flag set (order-independent)."""
    joined = ",".join(sorted(str(row_id) for row_id in unverified_ids))
    return hashlib.sha256(joined.encode()).hexdigest()[:8]


def verified_snapshot(snapshot: CatalogSnapshot, unverified_ids: Set[UUID]) -> CatalogSnapshot:
    """The catalog with every flagged row, and every row that depends on
    one, removed. No flags → the catalog itself."""
    if not unverified_ids:
        return snapshot

    def kept[R: _Row](rows: Iterable[R]) -> tuple[R, ...]:
        return tuple(row for row in rows if row.id not in unverified_ids)

    cards = kept(snapshot.cards)
    card_ids = {card.id for card in cards}
    partners = kept(snapshot.partners)
    partner_ids = {partner.id for partner in partners}
    lounge_programs = kept(snapshot.lounge_programs)
    program_ids = {program.id for program in lounge_programs}

    return snapshot.model_copy(
        update={
            "version": f"{snapshot.version}+v{verification_digest(unverified_ids)}",
            "cards": cards,
            "partners": partners,
            "transfer_links": tuple(
                link
                for link in snapshot.transfer_links
                if {link.id, link.currency_id, link.partner_id}.isdisjoint(unverified_ids)
            ),
            "category_rules": tuple(
                rule for rule in kept(snapshot.category_rules) if rule.card_id in card_ids
            ),
            "milestones": tuple(
                milestone
                for milestone in kept(snapshot.milestones)
                if milestone.card_id in card_ids
            ),
            "award_charts": tuple(
                chart for chart in kept(snapshot.award_charts) if chart.partner_id in partner_ids
            ),
            "lounge_programs": lounge_programs,
            "lounge_access": tuple(
                access
                for access in kept(snapshot.lounge_access)
                if access.card_id in card_ids and access.program_id in program_ids
            ),
            "fee_waivers": tuple(
                waiver for waiver in kept(snapshot.fee_waivers) if waiver.card_id in card_ids
            ),
        }
    )


def withheld_for_goal(
    snapshot: CatalogSnapshot,
    unverified_ids: Set[UUID],
    *,
    target_program_id: UUID,
    wallet: Iterable[WalletCard],
    categories: Iterable[SpendCategory],
) -> tuple[WithheldItem, ...]:
    """What the verified view leaves out of one goal's search space.

    `snapshot` is the FULL catalog (the view no longer has the rows to name).
    The search space is every card whose currency has a transfer link to the
    target program; a card with no route there is out of the goal for a
    reason that has nothing to do with verification, so it is not named.

    One entry per card at its widest reason: a withheld card or transfer is
    not then itemised further. Otherwise one EARN_RATE entry per spend
    category whose rule (or, with no category rule, whose default rule) is
    flagged, and one MILESTONE entry per flagged milestone. Callers filter
    for the user (held cards, cards that could be added): Stage 5 needs the
    whole list so that no card's withheld category falls back to its default.
    """
    if not unverified_ids:
        return ()

    held = {card.card_id for card in wallet}
    wanted = tuple(dict.fromkeys(categories))
    partner_names = {partner.id: partner.program_name for partner in snapshot.partners}
    link_by_currency = {
        link.currency_id: link
        for link in snapshot.transfer_links
        if link.partner_id == target_program_id
    }
    rules: dict[tuple[UUID, SpendCategory], UUID] = {
        (rule.card_id, rule.category_slug): rule.id for rule in snapshot.category_rules
    }

    items: list[WithheldItem] = []
    for card in snapshot.cards:
        link = link_by_currency.get(card.reward_currency_id)
        if link is None:
            continue
        if card.id in unverified_ids:
            items.append(_item(card, held, WithheldReason.CARD))
            continue
        if not {link.id, link.currency_id, link.partner_id}.isdisjoint(unverified_ids):
            items.append(
                _item(
                    card,
                    held,
                    WithheldReason.TRANSFER,
                    program_id=target_program_id,
                    program_name=partner_names.get(target_program_id),
                )
            )
            continue
        for category in wanted:
            rule_id = rules.get((card.id, category)) or rules.get((card.id, SpendCategory.DEFAULT))
            if rule_id in unverified_ids:
                items.append(_item(card, held, WithheldReason.EARN_RATE, category_slug=category))
        for milestone in snapshot.milestones:
            if milestone.card_id == card.id and milestone.id in unverified_ids:
                items.append(_item(card, held, WithheldReason.MILESTONE))

    # Two flagged milestones on one card name the same thing twice.
    return tuple(dict.fromkeys(sorted(items, key=WithheldItem.sort_key)))


def _item(
    card: Card,
    held: Set[UUID],
    reason: WithheldReason,
    *,
    category_slug: SpendCategory | None = None,
    program_id: UUID | None = None,
    program_name: str | None = None,
) -> WithheldItem:
    return WithheldItem(
        card_id=card.id,
        bank=card.bank,
        card_name=card.card_name,
        in_wallet=card.id in held,
        acquirable=card.acquirable,
        reason=reason,
        category_slug=category_slug,
        program_id=program_id,
        program_name=program_name,
    )
