"""Deliberate variants of the real seed catalog, for tests that need a shape
the live seeds no longer have.

Use one only when the behaviour under test needs that shape, not the real
value. Say why in the test, and keep a test on the real seeds beside it.
"""

from app.domain import CatalogSnapshot
from app.knowledge.seed_catalog import seed_id

ATLAS_KF = seed_id("transfer_link", "axis-edge-miles:krisflyer")


def atlas_at_one_to_two(snapshot: CatalogSnapshot) -> CatalogSnapshot:
    """The seed catalog with Atlas → KrisFlyer at 1:2, the ratio seeded until
    2026-12-04. The seed is now 2:1 (Axis's Atlas notice, Group A from
    01-01-2027; decision log 2026-12-04-axis-atlas-2027-devaluation.md).

    At 1:2 Atlas is the catalog's strongest everyday KrisFlyer earner, which
    is what some tests need: a card that tempts the generator (the
    `acquirable` guard) or a higher-rated runner-up (cause attribution). At
    2:1 Atlas loses to every other card, so those tests would pass whether
    or not the behaviour they name still works."""
    assert any(link.id == ATLAS_KF for link in snapshot.transfer_links)
    links = tuple(
        link.model_copy(update={"ratio_from": 1, "ratio_to": 2}) if link.id == ATLAS_KF else link
        for link in snapshot.transfer_links
    )
    return snapshot.model_copy(update={"transfer_links": links})


BURGUNDY_KF = seed_id("transfer_link", "axis-edge-rewards:krisflyer")
BURGUNDY_TRAVEL = seed_id("category", "axis-magnus-burgundy:travel")


def burgundy_on_2026_terms(snapshot: CatalogSnapshot) -> CatalogSnapshot:
    """The seed catalog with Magnus for Burgundy on the terms seeded until
    2026-12-04: KrisFlyer at 5:4 with a 2,00,000 Group A cap, and Travel EDGE
    5X on ₹2L a month. The seed now carries Axis's 2027 terms (5:2, 1,50,000,
    ₹1L; decision log 2026-12-04-axis-travel-edge-transfer-terms.md).

    On its 2026 terms Burgundy is the catalog's strongest everyday KrisFlyer
    card (4.80 miles/₹100, 24.00 on Travel EDGE), which some engine tests
    need: a card worth acquiring, or a milestone or cap worth routing around.
    At 5:2 it is ordinary (2.40 / 12.00), so those tests would no longer
    reach the behaviour they name."""
    assert any(link.id == BURGUNDY_KF for link in snapshot.transfer_links)
    assert any(rule.id == BURGUNDY_TRAVEL for rule in snapshot.category_rules)
    links = tuple(
        link.model_copy(update={"ratio_from": 5, "ratio_to": 4, "max_transfer_points": 200_000})
        if link.id == BURGUNDY_KF
        else link
        for link in snapshot.transfer_links
    )
    rules = tuple(
        rule.model_copy(update={"monthly_cap_inr": 200_000}) if rule.id == BURGUNDY_TRAVEL else rule
        for rule in snapshot.category_rules
    )
    return snapshot.model_copy(update={"transfer_links": links, "category_rules": rules})
