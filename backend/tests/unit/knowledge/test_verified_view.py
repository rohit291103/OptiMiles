"""The verified view of the catalog (Week 47 Session 3).

CLAUDE.md: "No optimization recommendation may be built from unverified
rows." The goal engine reads the catalog in a dozen places (Stages 2–9), so
filtering in any one stage would leak through the others. Instead the
pipeline hands every stage a catalog with the flagged rows already removed.

What "removed" means per kind (flags never inherit downward on their own, so
these are the cascade rules the view adds):
  - a flagged CARD row covers its fees and base rate, so the card goes, and
    every row that hangs off it (rules, milestones, lounge, fee waiver)
  - a flagged CURRENCY records where points can go, so its transfer links go;
    the currency row and its cards stay (their points are verified)
  - a flagged PARTNER takes its links and its award charts with it
  - any other flagged row (rule, milestone, link, chart, ...) goes on its own

`version` still names the catalog the view was built from; the view is a
pure function of (catalog, flags), and the plan names what it left out.
"""

from uuid import UUID

from app.domain import CatalogSnapshot
from app.knowledge.seed_catalog import load_unverified_ids, seed_id, snapshot_row_ids
from app.knowledge.verified import verification_digest, verified_snapshot


def _flags(seed_dir) -> frozenset[UUID]:
    return load_unverified_ids(seed_dir)


def test_no_flagged_row_survives(snapshot: CatalogSnapshot, seed_dir) -> None:
    """Except a currency row: it stays as its cards' label (the engine reads
    only its name), and what it could be wrong about, where points go, is
    withheld through its links."""
    flags = _flags(seed_dir)
    assert flags, "the seeds carry flagged rows; this test needs some"
    view = verified_snapshot(snapshot, flags)
    currencies = {c.id for c in snapshot.currencies}
    assert (snapshot_row_ids(view) & flags) <= currencies


def test_a_withheld_card_takes_its_rows_with_it(snapshot: CatalogSnapshot, seed_dir) -> None:
    """Magnus for Burgundy's card row is flagged: no rule or milestone of it
    may stay behind for a stage to price."""
    burgundy = seed_id("card", "axis-magnus-burgundy")
    assert burgundy in _flags(seed_dir)
    view = verified_snapshot(snapshot, _flags(seed_dir))
    assert burgundy not in {c.id for c in view.cards}
    assert all(r.card_id != burgundy for r in view.category_rules)
    assert all(m.card_id != burgundy for m in view.milestones)
    assert all(a.card_id != burgundy for a in view.lounge_access)
    assert all(w.card_id != burgundy for w in view.fee_waivers)


def test_a_flagged_currency_withholds_transfers_not_points(
    snapshot: CatalogSnapshot, seed_dir
) -> None:
    """A flagged currency: its points are still verified (card + rules), but
    nothing may be transferred out of it. No currency is flagged in the seeds
    since hdfc-rp-regalia was verified (2026-11-22), so the flag is pinned."""
    regalia_rp = seed_id("currency", "hdfc-rp-regalia")
    view = verified_snapshot(snapshot, frozenset({regalia_rp}))
    assert regalia_rp in {c.id for c in view.currencies}
    assert seed_id("card", "hdfc-regalia-gold") in {c.id for c in view.cards}
    assert all(link.currency_id != regalia_rp for link in view.transfer_links)


def test_a_flagged_partner_takes_its_links_and_charts(snapshot: CatalogSnapshot) -> None:
    krisflyer = seed_id("partner", "krisflyer")
    view = verified_snapshot(snapshot, frozenset({krisflyer}))
    assert krisflyer not in {p.id for p in view.partners}
    assert all(link.partner_id != krisflyer for link in view.transfer_links)
    assert all(chart.partner_id != krisflyer for chart in view.award_charts)


def test_a_flagged_lounge_program_takes_its_access_rows(
    snapshot: CatalogSnapshot,
) -> None:
    program = snapshot.lounge_access[0].program_id
    view = verified_snapshot(snapshot, frozenset({program}))
    assert all(a.program_id != program for a in view.lounge_access)


def test_every_unflagged_row_is_kept(snapshot: CatalogSnapshot, seed_dir) -> None:
    """The view removes the flagged rows and their dependants, nothing else.
    The seeds' own flags, plus one currency: none is flagged in the seeds
    since 2026-11-22, and the currency cascade must still be exercised."""
    flags = _flags(seed_dir) | {seed_id("currency", "hdfc-rp-regalia")}
    view = verified_snapshot(snapshot, flags)
    gone_cards = {c.id for c in snapshot.cards if c.id in flags}
    flagged_currencies = {c.id for c in snapshot.currencies if c.id in flags}
    expected_rules = {
        r.id for r in snapshot.category_rules if r.id not in flags and r.card_id not in gone_cards
    }
    expected_links = {
        link.id
        for link in snapshot.transfer_links
        if {link.id, link.currency_id, link.partner_id}.isdisjoint(flags)
    }
    assert {r.id for r in view.category_rules} == expected_rules
    assert {link.id for link in view.transfer_links} == expected_links
    assert {c.id for c in view.currencies} == {c.id for c in snapshot.currencies}
    assert flagged_currencies  # the cascade above is exercised by real data


def test_no_flags_is_the_catalog_itself(snapshot: CatalogSnapshot) -> None:
    assert verified_snapshot(snapshot, frozenset()) == snapshot


def test_the_view_version_names_catalog_and_flags(snapshot: CatalogSnapshot, seed_dir) -> None:
    """Lineage: a plan depends on (catalog, flags), and the flags live in the
    YAML, not in the catalog hash. So the view's version carries both, and a
    stamped result can be told apart after a flag flips."""
    flags = _flags(seed_dir)
    view = verified_snapshot(snapshot, flags)
    assert view.version == f"{snapshot.version}+v{verification_digest(flags)}"
    fewer = verified_snapshot(snapshot, flags - {next(iter(sorted(flags)))})
    assert fewer.version != view.version
    assert fewer.version.startswith(snapshot.version)
