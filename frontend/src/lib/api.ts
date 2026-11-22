/**
 * Typed client for the OptiMiles backend (build-plan §7).
 *
 * The public Goal Simulator posts a *structured intent* (destination, cabin,
 * timeline chosen from menus) to `POST /simulations`, so it skips Stage 1 —
 * no LLM key is required. The response is the same discriminated union the
 * `/goals/recommendation` endpoint returns; every number in it traces to a
 * deterministic engine artifact, never to an LLM.
 *
 * Only the fields the simulator renders are typed here — the backend
 * `FinalRecommendation` is richer. Keep this in sync with
 * `backend/app/api/schemas.py` when the simulator starts showing more.
 */

const API_HOST =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";
/** The product API is versioned under /v1 (health stays at the host root). */
const API_BASE_URL = `${API_HOST}/v1`;

// ── Request ──────────────────────────────────────────────────────────────

export type SimulateIntent = {
  origin_city?: string | null;
  destination_city: string;
  cabin_class: "economy" | "premium_economy" | "business" | "first";
  timeline_months: number;
  num_passengers?: number;
  confidence: number;
};

export type WalletCardInput = {
  card_id: string;
  current_points_balance?: number;
};

export type SpendItemInput = {
  category_slug: string;
  monthly_spend_inr: number;
  pinned_card_id?: string | null;
};

export type SimulateRequest = {
  intent: SimulateIntent;
  profile_city?: string | null;
  wallet?: WalletCardInput[];
  spend_profile?: SpendItemInput[];
  /** Approximate TOTAL spend over the whole goal horizon (guided wizard).
   * Mutually exclusive with spend_profile — the server spreads it uniformly
   * (floor per month) across its default category template and flags the
   * derived profile `assumed`. */
  total_spend_inr?: number;
};

// ── Response (subset the simulator renders) ──────────────────────────────

export type ScoreBreakdown = {
  goal_achievement: string;
  efficiency: string;
  cost: string;
  simplicity: string;
  portfolio_utilization: string;
  risk: string;
};

export type MonthLedgerEntry = {
  month: number;
  // Points earned this month (base + category + milestone bonuses) — the earn
  // delta, unaffected by transfers-out. Chart its cumulative sum for progress.
  points_earned_this_month: number;
  cumulative_target_miles: number;
};

export type TransferPlanItem = {
  from_card_id: string;
  to_partner_id: string;
  points: number;
  planned_month: number;
};

export type ExpectedMilestone = {
  milestone_id: string;
  card_id: string;
  expected_month: number;
  bonus_points: number;
};

export type CandidateStrategy = {
  strategy_id: string;
  archetype: string;
  cards_used: string[];
  cards_to_acquire: string[];
  // category slug → card id
  spend_allocation: Record<string, string>;
  transfer_plan: TransferPlanItem[];
  expected_milestones: ExpectedMilestone[];
};

/** Per-category earn detail — the "why" behind a routing (rates/points).
 * The story fields (currency/ratio/label/runner-up) are optional: absent on
 * goals saved before they were persisted. */
export type AllocationDetail = {
  category_slug: string;
  card_id: string;
  monthly_spend_inr: number;
  earn_rate: string;
  effective_miles_per_100inr: string;
  monthly_points: number;
  /** floor(spend × effective miles per ₹100 / 100) — the worked example. */
  monthly_miles?: number;
  notes: string[];
  /** The points currency this card earns, e.g. "EDGE Miles". */
  currency_name?: string | null;
  /** Transfer ratio to the target program (from:to), e.g. 1:2. */
  transfer_ratio_from?: number | null;
  transfer_ratio_to?: number | null;
  /** Catalog label of the accelerated rule that priced this row — how to
   * actually get the rate (e.g. a bank travel portal). */
  category_label?: string | null;
  /** Best OTHER card available in this plan for this category — the
   * "why not my other card" comparison. */
  runner_up_card_id?: string | null;
  runner_up_miles_per_100inr?: string | null;
  /** Counterfactual-verified reason a HIGHER-rated runner-up still lost this
   * category (engine re-estimated the plan with the category swapped):
   * transfer_cap | milestone | fewer_total | equal_total | route_shape.
   * Null/absent when the chosen card simply rates higher, or on older data. */
  runner_up_reason?:
    | "transfer_cap"
    | "milestone"
    | "fewer_total"
    | "equal_total"
    | "route_shape"
    | null;
  /** Whole-plan miles lost by the swap (negative = the swap would gain but
   * this route declines it). Set exactly when runner_up_reason is. */
  runner_up_plan_delta_miles?: number | null;
};

export type RankedStrategy = {
  strategy: CandidateStrategy;
  score: string;
  score_breakdown: ScoreBreakdown;
  rank: number;
  headline_differentiator: string;
  co_recommended: boolean;
  /** Guided-flow extra-card label, set only when the current wallet can't
   * clear the goal: "cheapest" | "best_value" | "cheapest_and_best_value". */
  acquisition_role?: string | null;
  allocation_details: AllocationDetail[];
  simulation: {
    ledger: MonthLedgerEntry[];
    months_to_goal: number | null;
    miles_at_target_date: number;
    total_fees_inr: number;
    /** New-card joining fees only — what the UI headlines as "fees". */
    card_fees_inr: number;
    /** Bank program fees paid at transfer time (e.g. Axis ₹235/transfer) —
     * surfaced once in the transfer step, never in the headline. */
    transfer_fees_inr: number;
    buffer_achieved: boolean;
    misses_goal: boolean;
  };
};

export type RewardRequirement = {
  target_program_name: string;
  chart_miles_per_passenger: number;
  miles_required_total: number;
  buffer_miles: number;
};

export type FeasibilityVerdict = {
  feasible: boolean;
  best_case_miles: number;
  gap_miles: number;
  tight: boolean;
  adjustment_options: {
    kind: string;
    description: string;
    resulting_best_case_miles: number;
  }[];
};

export type Narration = {
  summary: string;
  reasoning: string;
  action_items: { priority: number; action: string; impact: string | null }[];
  comparison_notes: string | null;
  model_version: string;
};

/** Something a goal plan left out because it rests on an unverified catalog
 * row. Names only — the figure is never sent (decision log
 * 2026-11-22-goal-engine-verified-only.md). */
export type WithheldItem = {
  card_id: string;
  bank: string;
  card_name: string;
  /** false: a card the plan could have suggested adding. */
  in_wallet: boolean;
  acquirable: boolean;
  /** card: not used at all · transfer: can't earn toward this goal's program ·
   * earn_rate: not used for one category · milestone: a bonus not counted. */
  reason: "card" | "transfer" | "earn_rate" | "milestone";
  category_slug: SpendCategorySlug | null;
  program_id: string | null;
  program_name: string | null;
};

export type FinalRecommendation = {
  requirement: RewardRequirement;
  verdict: FeasibilityVerdict;
  recommended: RankedStrategy | null;
  alternatives: RankedStrategy[];
  narration: Narration | null;
  risks_and_limitations: string[];
  assumed_flags: string[];
  /** Absent from a backend older than engine 0.2.0. */
  withheld?: WithheldItem[];
  catalog_snapshot_version: string;
  engine_version: string;
};

export type ClarificationRequest = {
  questions: string[];
  missing_fields: string[];
};

export type UnsupportedRoute = {
  supported_routes: string[];
  message?: string;
};

/** The `/simulations` response, discriminated on `kind`. `persisted` is set
 * only by the authenticated save endpoint: true iff the row actually landed;
 * `saved_goal_id` accompanies a landed save so the UI can link straight to
 * the saved goal. */
export type SimulateResponse =
  | {
      kind: "recommendation";
      recommendation: FinalRecommendation;
      persisted?: boolean | null;
      saved_goal_id?: string | null;
    }
  | { kind: "clarification"; clarification: ClarificationRequest }
  | { kind: "unsupported_route"; unsupported_route: UnsupportedRoute }
  | { kind: "scope_refusal"; message: string | null };

/** POST /simulations/probe — the wizard's silent early feasibility check
 * (Stages 1–6 only, sub-second). Same request shape as /simulations; the
 * verdict carries the adjustment menu when the goal is clearly hopeless. */
export type ProbeResponse =
  | {
      kind: "feasibility";
      verdict: FeasibilityVerdict;
      miles_required_total: number;
      horizon_months: number;
      catalog_snapshot_version: string;
    }
  | { kind: "clarification"; clarification: ClarificationRequest }
  | { kind: "unsupported_route"; unsupported_route: UnsupportedRoute }
  | { kind: "scope_refusal"; message: string | null };

/** GET /catalog/education — the selected wallet's reward story, straight off
 * the catalog snapshot (matches knowledge/education.py). Deterministic and
 * instant; the wizard's education step renders it as template text. */
/** What spend ABOVE a capped rate earns, stated per rule from the issuer's
 * terms (migration 0009): the card's base rate, or nothing (SBI Cashback). */
export type OverCapEarn = "base_rate" | "nothing";

export type EducationEarnRule = {
  category_slug: string;
  category_label: string;
  earn_rate: string;
  monthly_cap_inr: number | null;
  quarterly_cap_inr: number | null;
  annual_cap_inr: number | null;
  /** What spend above the cap earns; null iff uncapped. */
  over_cap_earn: OverCapEarn | null;
  notes: string | null;
};

export type EducationTransferLink = {
  partner_id: string;
  partner_name: string;
  program_name: string;
  partner_type: string;
  ratio_from: number;
  ratio_to: number;
  min_transfer_points: number;
  max_transfer_points: number | null;
  transfer_fee_inr: number;
  processing_days_min: number;
  processing_days_max: number;
  notes: string | null;
};

export type CardEducation = {
  card_id: string;
  bank: string;
  card_name: string;
  currency: { id: string; currency_name: string; issuer: string };
  base_earn_rate: string;
  earn_rules: EducationEarnRule[];
  transfer_links: EducationTransferLink[];
};

export type EducationPayload = {
  catalog_snapshot_version: string;
  cards: CardEducation[];
  shared_partners: {
    partner_id: string;
    partner_name: string;
    program_name: string;
    partner_type: string;
    card_ids: string[];
  }[];
};

export type CardSummary = {
  id: string;
  bank: string;
  card_name: string;
  annual_fee_inr: number;
  has_lounge_access: boolean;
  /**
   * "detailed"     — we hold real conditions for this card
   * "not_detailed" — the card HAS lounge access, we haven't researched it yet
   * "none"         — the card has no lounge access
   * The middle state must never be rendered as "none".
   */
  lounge_coverage: "detailed" | "not_detailed" | "none";
  lounge_access: PortfolioLoungeAccess[];
  acquirable: boolean;
};

export type CatalogCardsResponse = {
  catalog_snapshot_version: string;
  cards: CardSummary[];
};

/** GET /goals list item — one saved goal + its latest recommendation summary,
 * read straight from persisted rows (matches `SavedGoalSummary` in schemas.py). */
export type SavedGoal = {
  goal_id: string;
  goal_name: string;
  goal_type: string;
  destination_city: string | null;
  cabin_class: string | null;
  target_miles: number;
  target_date: string | null;
  status: string;
  saved_at: string;
  /** The goal's program — Best Card leads with it. */
  partner_id: string | null;
  summary: string | null;
  confidence_score: number | null;
  catalog_snapshot_version: string | null;
};

export type SavedGoalsResponse = { goals: SavedGoal[] };

/** GET /goals/{id} — the persisted strategy behind a saved goal (matches
 * `SavedGoalDetail` in schemas.py). Everything is a stored engine artifact
 * from save time; only the name maps come from the current catalog. */
export type SavedLedgerEntry = {
  month: number;
  points_earned_this_month: number;
  cumulative_target_miles: number;
};

export type SavedMilestone = {
  milestone_id: string;
  card_id: string;
  expected_month: number;
  bonus_points: number;
};

export type SavedTransferPlanItem = {
  from_card_id: string;
  to_partner_id: string;
  points: number;
  planned_month: number;
};

export type SavedScoreBreakdown = {
  goal_achievement: string;
  efficiency: string;
  cost: string;
  simplicity: string;
  portfolio_utilization: string;
  risk: string;
};

/** One tier of the "your cards → +1 → +2" comparison (persisted compactly). */
export type SavedStrategyOption = {
  strategy_id: string;
  archetype: string;
  headline_differentiator: string;
  miles_at_target_date: number;
  months_to_goal: number | null;
  total_fees_inr: number;
  /** Fee split — absent on older saves; fall back to total_fees_inr. */
  card_fees_inr?: number | null;
  transfer_fees_inr?: number | null;
  cards_used: string[];
  cards_to_acquire: string[];
  score: string | null;
  is_recommended: boolean;
  co_recommended: boolean;
  /** Guided-flow extra-card label (absent on older saves). */
  acquisition_role?: string | null;
};

export type SavedStrategy = {
  spend_allocation: Record<string, string>;
  cards_used: string[];
  cards_to_acquire: string[];
  ledger: SavedLedgerEntry[];
  months_to_goal: number | null;
  optimization_score: string | null;
  milestones: SavedMilestone[];
  transfer_plan: SavedTransferPlanItem[];
  allocation_details: AllocationDetail[];
  score_breakdown: SavedScoreBreakdown | null;
  headline_differentiator: string | null;
};

export type SavedGoalDetail = {
  goal_id: string;
  goal_name: string;
  goal_type: string;
  origin_city: string | null;
  destination_city: string | null;
  cabin_class: string | null;
  num_passengers: number | null;
  target_miles: number;
  target_date: string | null;
  status: string;
  saved_at: string;
  recommendation_type: string | null;
  summary: string | null;
  reasoning: string | null;
  action_items: { priority: number; action: string; impact: string | null }[];
  confidence_score: number | null;
  catalog_snapshot_version: string | null;
  engine_version: string | null;
  strategy: SavedStrategy | null;
  strategy_options: SavedStrategyOption[];
  /** The Stage-6 adjustment menu persisted with best-effort infeasible saves
   * ("what would close the gap"); empty on feasible and older saves. */
  adjustment_options?: { kind: string; description: string }[];
  card_names: Record<string, string>;
  partner_names: Record<string, string>;
};

// ── Calls ────────────────────────────────────────────────────────────────

export class ApiError extends Error {
  constructor(
    message: string,
    readonly status?: number,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function postJson<T>(
  path: string,
  body: unknown,
  token?: string | null,
): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
  };
  if (token) headers.Authorization = `Bearer ${token}`;
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      method: "POST",
      headers,
      body: JSON.stringify(body),
    });
  } catch {
    throw new ApiError(
      "Couldn't reach the strategy engine. Please try again in a moment.",
    );
  }
  if (!response.ok) {
    throw new ApiError(
      `The strategy engine returned an error (${response.status}).`,
      response.status,
    );
  }
  return (await response.json()) as T;
}

/** Run the deterministic pipeline for a structured goal (anonymous). */
export function simulate(request: SimulateRequest): Promise<SimulateResponse> {
  return postJson<SimulateResponse>("/simulations", request);
}

/** The wizard's silent feasibility probe — Stages 1–6 only, sub-second.
 * Callers treat failures as "no signal": the probe is an enhancement and
 * must never block the flow. */
export function probeFeasibility(
  request: SimulateRequest,
): Promise<ProbeResponse> {
  return postJson<ProbeResponse>("/simulations/probe", request);
}

/** The selected wallet's reward story (education step) — a pure catalog
 * read, instant and deterministic. */
export async function fetchEducation(
  cardIds: string[],
): Promise<EducationPayload> {
  const params = new URLSearchParams();
  for (const id of cardIds) params.append("card_ids", id);
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/catalog/education?${params}`);
  } catch {
    throw new ApiError("Couldn't load your cards' reward story.");
  }
  if (!response.ok) {
    throw new ApiError(
      `Education error (${response.status}).`,
      response.status,
    );
  }
  return (await response.json()) as EducationPayload;
}

/** LLM-phrased framing over the same education facts (decision 10) — null is
 * the norm (no key / 429 / failed number-echo check). Pure enhancement: the
 * deterministic education render never waits on this. */
export async function fetchEducationStory(
  cardIds: string[],
): Promise<string | null> {
  const params = new URLSearchParams();
  for (const id of cardIds) params.append("card_ids", id);
  const response = await fetch(
    `${API_BASE_URL}/catalog/education/story?${params}`,
  );
  if (!response.ok) return null;
  const body = (await response.json()) as { narrative: string | null };
  return body.narrative;
}

/**
 * Run the pipeline AND persist it under the signed-in user (needs a Supabase
 * access token). Same shape as `simulate`, but the result is saved server-side.
 */
export function simulateAndSave(
  request: SimulateRequest,
  token: string,
): Promise<SimulateResponse> {
  return postJson<SimulateResponse>(
    "/goals/recommendation/save",
    request,
    token,
  );
}

/** The signed-in user's saved goals, newest first (needs a Supabase token). */
export async function fetchSavedGoals(token: string): Promise<SavedGoal[]> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/goals`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  } catch {
    throw new ApiError("Couldn't reach the strategy engine. Please try again.");
  }
  if (response.status === 401) {
    throw new ApiError("Your session expired — please log in again.", 401);
  }
  if (!response.ok) {
    throw new ApiError(
      `Couldn't load your goals (${response.status}).`,
      response.status,
    );
  }
  const body = (await response.json()) as SavedGoalsResponse;
  return body.goals;
}

/** One saved goal's full stored strategy (needs a Supabase token). */
export async function fetchSavedGoal(
  goalId: string,
  token: string,
): Promise<SavedGoalDetail> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/goals/${goalId}`, {
      headers: { Authorization: `Bearer ${token}` },
    });
  } catch {
    throw new ApiError("Couldn't reach the strategy engine. Please try again.");
  }
  if (response.status === 401) {
    throw new ApiError("Your session expired — please log in again.", 401);
  }
  if (response.status === 404) {
    throw new ApiError("We couldn't find that goal.", 404);
  }
  if (!response.ok) {
    throw new ApiError(
      `Couldn't load this goal (${response.status}).`,
      response.status,
    );
  }
  return (await response.json()) as SavedGoalDetail;
}

/** Delete a saved goal (and its stored strategy) permanently. */
export async function deleteSavedGoal(
  goalId: string,
  token: string,
): Promise<void> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/goals/${goalId}`, {
      method: "DELETE",
      headers: { Authorization: `Bearer ${token}` },
    });
  } catch {
    throw new ApiError("Couldn't reach the strategy engine. Please try again.");
  }
  if (response.status === 401) {
    throw new ApiError("Your session expired — please log in again.", 401);
  }
  if (response.status === 404) {
    throw new ApiError("We couldn't find that goal.", 404);
  }
  if (!response.ok) {
    throw new ApiError(
      `Couldn't delete this goal (${response.status}).`,
      response.status,
    );
  }
}

/* ── Goal-form coverage (GET /catalog/routes) ───────────────────────────── */

export type CabinClass = "economy" | "premium_economy" | "business" | "first";

export type CityOption = { city: string; region: string };

/** Cabins with award data for one region pair, in travel order. */
export type RouteCabins = {
  origin_region: string;
  destination_region: string;
  cabins: CabinClass[];
};

/** Only combinations the engine can price — the goal form offers nothing else. */
export type RouteCoverage = {
  catalog_snapshot_version: string;
  origins: CityOption[];
  destinations: CityOption[];
  routes: RouteCabins[];
};

export async function fetchRoutes(): Promise<RouteCoverage> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/catalog/routes`);
  } catch {
    throw new ApiError("Couldn't load the supported routes.");
  }
  if (!response.ok) {
    throw new ApiError(`Route list error (${response.status}).`, response.status);
  }
  return (await response.json()) as RouteCoverage;
}

/** Supported cards for the wallet picker. */
export async function fetchCards(): Promise<CardSummary[]> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/catalog/cards`);
  } catch {
    throw new ApiError("Couldn't load the card catalog.");
  }
  if (!response.ok) {
    throw new ApiError(
      `Card catalog error (${response.status}).`,
      response.status,
    );
  }
  const body = (await response.json()) as CatalogCardsResponse;
  return body.cards;
}

/* ── Best Card for this Spend (roadmap Phase 1) ─────────────────────────── */

/** Canonical category slugs — mirrors the backend `SpendCategory` enum. */
export const SPEND_CATEGORIES = [
  { slug: "default", label: "Everything else" },
  { slug: "travel", label: "Travel" },
  { slug: "dining", label: "Dining" },
  { slug: "online", label: "Online shopping" },
  { slug: "groceries", label: "Groceries" },
  { slug: "fuel", label: "Fuel" },
  { slug: "utilities", label: "Utilities" },
  { slug: "international", label: "International" },
] as const;

export type SpendCategorySlug = (typeof SPEND_CATEGORIES)[number]["slug"];

/**
 * A transfer program the user's wallet can actually reach.
 *
 * Only these may be offered as a choice — the catalog's four partners are not
 * evenly reachable (both Axis currencies reach only KrisFlyer, and Maharaja
 * Club only from HDFC's Infinia/Diners tier), so an unfiltered list would be
 * full of dead ends.
 */
export type PartnerReach = {
  partner_id: string;
  partner_name: string;
  program_name: string;
  partner_type: string;
  is_target: boolean;
  card_ids: string[];
  best_miles_per_1000_points: number;
  /** true: the partner or a contributing link is unverified. null: the
   *  endpoint supplied no provenance (Best Card today) — "not assessed",
   *  never to be read as verified. */
  needs_verification: boolean | null;
};

export type CardSpendOption = {
  card_id: string;
  bank: string;
  card_name: string;
  currency_name: string;
  category_label: string;
  is_accelerated: boolean;
  effective_earn_rate: string;
  monthly_cap_inr: number | null;
  cap_exceeded: boolean;
  /** What spend above `monthly_cap_inr` earns; null when there is no cap. */
  over_cap_earn: OverCapEarn | null;
  points_earned: number;
  /** null exactly when the card has no transfer route to the target program. */
  miles_earned: number | null;
  miles_per_100: string | null;
  /** The portal this rate needs (e.g. "HDFC SmartBuy"); null = however you pay. */
  requires_portal: string | null;
  /** The same spend booked DIRECT (equal to the above when no portal). */
  direct_points_earned: number;
  direct_miles_earned: number | null;
  transfer_ratio_from: number | null;
  transfer_ratio_to: number | null;
  /** Always false from /v1/best-card: unverified figures are withheld, not
   * labelled (see `BestCardResult.withheld`). null = not assessed. */
  needs_verification: boolean | null;
  /** The same, for the booked-direct figure (base rate, not the portal rule). */
  direct_needs_verification: boolean | null;
  /** Every program this card transfers to, and what this spend becomes there. */
  destinations: CardDestination[];
  /** Program ids where this card is the top card (ties included). */
  best_for: string[];
  /** Place in the no-program order; equal standing shares a number. */
  order_position: number | null;
};

export type CardDestination = {
  program_id: string;
  program_name: string;
  partner_name: string;
  partner_type: "airline" | "hotel";
  partner_units: number;
  direct_partner_units: number;
  ratio_from: number;
  ratio_to: number;
  /** true = the conversion rests on an unverified row; null = not assessed. */
  needs_verification: boolean | null;
};

/** One card's figure inside one program's verdict, in that program's unit. */
export type VerdictPick = {
  card_id: string;
  bank: string;
  card_name: string;
  partner_units: number;
  requires_portal: string | null;
  needs_verification: boolean | null;
};

/** The answer for one program the wallet reaches. `winner` is null when
 * nobody earns there; `tied` means no honest winner; `direct_winner` is set
 * only when the winner's rate needs a portal. */
export type ProgramVerdict = {
  program_id: string;
  program_name: string;
  partner_name: string;
  partner_type: "airline" | "hotel";
  is_target: boolean;
  winner: VerdictPick | null;
  runner_up: VerdictPick | null;
  lead: number | null;
  tied: boolean;
  /** No winner only because the spend rounds to under one unit — not an exclusion. */
  too_small: boolean;
  direct_winner: VerdictPick | null;
  /** The booked-direct alternative is itself a tie. */
  direct_tied: boolean;
};

export type BestCardResult = {
  catalog_snapshot_version: string;
  amount_inr: number;
  category: SpendCategorySlug;
  /**
   * How much the order of `ranked` means. "miles" is a real ranking in a unit
   * the user chose. "points" is a listing across incomparable currencies —
   * the UI must NOT crown a winner on it.
   */
  ranking_basis: "miles" | "points";
  /** null until the user picks a program. Never defaulted. */
  target_program_id: string | null;
  target_program_name: string | null;
  ranked: CardSpendOption[];
  unroutable: CardSpendOption[];
  partner_reach: PartnerReach[];
  /** Every reachable program's winner, chosen target first. */
  program_verdicts: ProgramVerdict[];
  /** The sole top card in every program where anyone earns; null when the
   * answer depends on the program. */
  overall_pick: string | null;
  /** Nothing in the wallet earns on this spend — no winner is named. Never
   * true while a card's earn is withheld (we don't know what it earns). */
  no_card_earns: boolean;
  /** Left out of the answer because it rests on an unverified row. Names
   * only: the figure is never sent, so it can never be shown or picked. */
  withheld: WithheldFigure[];
};

/** A card (or one card's transfer) Best Card did not compare. */
export type WithheldFigure = {
  card_id: string;
  bank: string;
  card_name: string;
  /** null: the card's own earn on this spend is unverified — left out
   * everywhere. Set: only its transfer into this program is unverified. */
  program_id: string | null;
  program_name: string | null;
};

/** Which card to swipe for one purchase. Anonymous — no token needed. */
export async function fetchBestCard(args: {
  amountInr: number;
  category: SpendCategorySlug;
  cardIds: string[];
  targetProgramId?: string;
}): Promise<BestCardResult> {
  const params = new URLSearchParams({
    amount_inr: String(args.amountInr),
    category: args.category,
  });
  for (const id of args.cardIds) params.append("card_ids", id);
  if (args.targetProgramId)
    params.set("target_program_id", args.targetProgramId);

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/best-card?${params}`);
  } catch {
    throw new ApiError("Couldn't work out the best card right now.");
  }
  if (!response.ok) {
    throw new ApiError(
      `Best-card error (${response.status}).`,
      response.status,
    );
  }
  const body = (await response.json()) as Partial<BestCardResult>;
  // Fail closed: a backend without `withheld` predates the verified-only
  // rule and may still rank unverified figures, which this page no longer
  // labels. Showing nothing beats showing them unmarked (deploy order safety).
  if (!Array.isArray(body.withheld)) {
    throw new ApiError("Couldn't work out the best card right now.");
  }
  return body as BestCardResult;
}

/* ── Portfolio View (roadmap Phase 1) ───────────────────────────────────── */

export type PortfolioEarnRule = {
  category_slug: SpendCategorySlug;
  category_label: string;
  earn_rate: string;
  /** null exactly when the card has no transfer route to the target program. */
  miles_per_100: string | null;
  is_accelerated: boolean;
  monthly_cap_inr: number | null;
  quarterly_cap_inr: number | null;
  annual_cap_inr: number | null;
  /** What spend above the cap earns; null iff uncapped. */
  over_cap_earn: OverCapEarn | null;
  notes: string | null;
  /** True when the seed row is still `needs_verification` (Listed tier). The
   *  UI must say so wherever the row is shown. */
  needs_verification: boolean;
};

export type PortfolioMilestone = {
  /** The snapshot row id — the key `/activity/summary` reports progress under. */
  milestone_id: string;
  milestone_type: string;
  period: string;
  spend_threshold_inr: number | null;
  bonus_points: number;
  bonus_miles: number | null;
  description: string | null;
  needs_verification: boolean;
};

export type PortfolioTransferLink = {
  partner_id: string;
  partner_name: string;
  program_name: string;
  partner_type: string;
  is_target: boolean;
  ratio_from: number;
  ratio_to: number;
  miles_per_1000_points: number;
  min_transfer_points: number;
  max_transfer_points: number | null;
  /** What the link's yearly points cap is worth in the target program. */
  annual_ceiling_miles: number | null;
  transfer_fee_inr: number;
  processing_days_min: number;
  processing_days_max: number;
  notes: string | null;
  needs_verification: boolean;
};

export type PortfolioLoungeAccess = {
  program_name: string;
  scope: "domestic" | "international";
  /** null means UNLIMITED. 0 means none granted. Opposite answers — never
   *  render a null as "no access". */
  visits_per_period: number | null;
  is_unlimited: boolean;
  period: string;
  reset_anchor: string;
  guest_visits_per_period: number | null;
  guests_share_allowance: boolean;
  /** Visits unlocked only by spending this much in the PRECEDING period. */
  spend_gate_inr: number | null;
  spend_gate_period: string | null;
  needs_activation: boolean;
  enrollment_url: string | null;
  conditions: string | null;
  /** The access row or its programme is unverified. Sent by /portfolio only
   *  (the catalog listing shares this type), so only `true` means flagged. */
  needs_verification?: boolean;
};

export type PortfolioCard = {
  card_id: string;
  bank: string;
  card_name: string;
  card_network: string;
  currency_id: string;
  currency_name: string;
  currency_expiry_rules: string | null;
  annual_fee_inr: number;
  joining_fee_inr: number;
  base_earn_rate: string;
  has_lounge_access: boolean;
  /**
   * "detailed"     — we hold real conditions for this card
   * "not_detailed" — the card HAS lounge access, we haven't researched it yet
   * "none"         — the card has no lounge access
   * The middle state must never be rendered as "none".
   */
  lounge_coverage: "detailed" | "not_detailed" | "none";
  lounge_access: PortfolioLoungeAccess[];
  acquirable: boolean;
  /** The header's facts (fee, base rate, currency) are unverified. */
  needs_verification: boolean;
  /** null when no program has been chosen — not false, which would read as
   *  "no route", a claim we haven't been asked to make. */
  reaches_target: boolean | null;
  earn_rules: PortfolioEarnRule[];
  milestones: PortfolioMilestone[];
  transfer_links: PortfolioTransferLink[];
};

export type PortfolioCategoryRow = {
  card_id: string;
  card_name: string;
  category_label: string;
  earn_rate: string;
  miles_per_100: string | null;
  is_accelerated: boolean;
  monthly_cap_inr: number | null;
  /** Follows the row the rate came from (category rule, or card base rate). */
  needs_verification: boolean;
};

export type PortfolioCategory = {
  category_slug: SpendCategorySlug;
  category_label: string;
  /** null when no program is chosen, and when a chosen program is reachable
   *  by no card in the wallet. Either way: no honest winner to name. */
  leader_card_id: string | null;
  /** A ranking existed but its winner rests on an unverified row, so no
   *  leader is named. The UI says "no verified leader". */
  leader_withheld_unverified: boolean;
  /** Cards reach the program, but the best of them earns 0 here (an issuer
   *  excludes the category, e.g. fuel). No leader; the UI says so. */
  no_card_earns: boolean;
  rows: PortfolioCategoryRow[];
};

export type WalletPortfolio = {
  catalog_snapshot_version: string;
  /** null until the user picks a program. Never defaulted. */
  target_program_id: string | null;
  target_program_name: string | null;
  cards: PortfolioCard[];
  categories: PortfolioCategory[];
  partner_reach: PartnerReach[];
  /** null when no program is chosen — the question has no answer yet. */
  cards_reaching_target: number | null;
  lounge_cards_detailed: number;
  lounge_cards_undetailed: number;
  total_annual_fees_inr: number;
  total_joining_fees_inr: number;
  /** Always false: this anonymous read is catalog-only. Signed-in progress
   *  comes from `fetchActivitySummary`, composed client-side. */
  spend_data_available: boolean;
  caveat: string;
};

/** The user's own wallet, priced against a transfer program. Anonymous. */
export async function fetchPortfolio(args: {
  cardIds: readonly string[];
  targetProgramId?: string;
}): Promise<WalletPortfolio> {
  const params = new URLSearchParams();
  for (const id of args.cardIds) params.append("card_ids", id);
  if (args.targetProgramId)
    params.set("target_program_id", args.targetProgramId);

  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/portfolio?${params}`);
  } catch {
    throw new ApiError("Couldn't load your portfolio.");
  }
  if (response.status === 404) {
    // A card id we hold no longer exists in the catalog — the wallet is stale.
    throw new ApiError(
      "One of your saved cards is no longer in the catalog. Edit your wallet to fix it.",
      404,
    );
  }
  if (!response.ok) {
    throw new ApiError(
      `Portfolio error (${response.status}).`,
      response.status,
    );
  }
  return (await response.json()) as WalletPortfolio;
}

/* ── Activity log (roadmap Phase 1 lounge visits + Phase 2 spend) ────────── */

/**
 * ONE logging pattern for both, matching the backend's single resource family.
 * Every figure derived from a log is a BOUND, not a fact — the field names say
 * so (`visits_logged_at_least`, `remaining_at_most`) and the UI must keep that
 * wording. A user who reads "1 visit left" as certain gets turned away at a
 * lounge desk; that is the failure this naming exists to prevent.
 */

export type ObservedStatus = "reached" | "not_proven";

export type PeriodWindow = {
  start: string;
  end: string;
  label: string;
};

export type SpendEntry = {
  id: string;
  card_id: string;
  occurred_on: string;
  amount_inr: number;
  category_slug: string;
  note: string | null;
};

export type LoungeVisitEntry = {
  id: string;
  card_id: string;
  occurred_on: string;
  scope: "domestic" | "international";
  guest_count: number;
  airport_code: string | null;
  note: string | null;
};

export type CapUse = {
  card_id: string;
  category_slug: string;
  category_label: string;
  period: string;
  window: PeriodWindow;
  cap_inr: number;
  logged_spend_inr: number;
  remaining_inr_at_most: number;
  fraction_used_at_least: string;
  anchor_assumed: boolean;
};

export type MilestoneProgress = {
  card_id: string;
  milestone_id: string;
  description: string | null;
  bonus_points: number;
  threshold_inr: number;
  window: PeriodWindow | null;
  logged_spend_inr: number;
  remaining_inr_at_most: number;
  status: ObservedStatus;
  anchor_assumed: boolean;
};

export type SpendGateState = {
  threshold_inr: number;
  window: PeriodWindow;
  logged_spend_inr: number;
  status: ObservedStatus;
};

export type LoungeAllowanceUse = {
  card_id: string;
  program_id: string;
  program_name: string;
  scope: "domestic" | "international";
  is_unlimited: boolean;
  allowance: number | null;
  period: string;
  window: PeriodWindow | null;
  visits_logged_at_least: number;
  guest_visits_logged: number;
  remaining_at_most: number | null;
  guests_share_allowance: boolean;
  enrollment_required: boolean;
  enrollment_url: string | null;
  gate: SpendGateState | null;
  conditions: string | null;
};

export type UncountableAllowance = {
  card_id: string;
  scope: "domestic" | "international";
  reason: string;
};

/**
 * Annual-fee waiver terms, as the issuer publishes them. `kind: "none"` is a
 * SOURCED "no waiver"; a card we have not researched has no waiver at all
 * (coverage `not_covered`) — never render the two the same way.
 */
export type FeeWaiver = {
  id: string;
  card_id: string;
  kind: "spend_based" | "none";
  threshold_inr: number | null;
  /** `more_than` = the figure itself does not qualify ("exceeds ₹8,00,000"). */
  threshold_comparison: "at_least" | "more_than" | null;
  window_kind:
    | "preceding_card_year"
    | "current_card_year"
    | "days_365_before_fee_date"
    | null;
  waives_renewal_fee: boolean;
  waives_joining_fee: boolean;
  excluded_categories: string[];
  /** Exclusions our log cannot separate (rent, wallet loads…), or a statement
   *  that the issuer's "eligible spend" is undefined. */
  unmodelled_exclusions: string[];
  has_unmodelled_exclusions: boolean;
  conditions: string | null;
};

/** What the log proves toward one waiver over the counted window — the 11
 *  whole months between renewal months. A LOWER bound, like every log figure. */
export type FeeWaiverCount = {
  renewal_label: string;
  /** The fee this window decides — the renewal at its end, or for a
   *  `current_card_year` waiver (HSBC) the fee charged at its start. */
  decides_fee_label: string;
  window: PeriodWindow;
  logged_spend_inr: number;
  remaining_inr_at_most: number;
  status: ObservedStatus;
  /** A REACHED is "reached on your log, subject to the issuer's exclusions". */
  subject_to_exclusions: boolean;
  note: string | null;
};

export type FeeWaiverCoverage =
  | "tracked"
  | "needs_renewal_month"
  | "no_waiver"
  | "not_covered";

export type FeeWaiverProgress = {
  card_id: string;
  coverage: FeeWaiverCoverage;
  waiver: FeeWaiver | null;
  /** true = Listed tier (label it); null = not assessed — never "verified". */
  needs_verification: boolean | null;
  renewal_month: number | null;
  reason: string | null;
  count: FeeWaiverCount | null;
};

export type ActivitySummary = {
  as_of: string;
  card_ids: string[];
  caps: CapUse[];
  milestones: MilestoneProgress[];
  lounge: LoungeAllowanceUse[];
  uncountable: UncountableAllowance[];
  /** One per wallet card, in wallet order. */
  fee_waivers: FeeWaiverProgress[];
  logged_spend_total_inr: number;
  logged_visit_total: number;
  earliest_entry_on: string | null;
  caveat: string;
};

async function activityFetch<T>(
  path: string,
  token: string,
  init?: RequestInit,
): Promise<T> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}/activity${path}`, {
      ...init,
      headers: {
        ...(init?.body ? { "Content-Type": "application/json" } : {}),
        Authorization: `Bearer ${token}`,
      },
    });
  } catch {
    throw new ApiError("Couldn't reach your activity log. Please try again.");
  }
  if (response.status === 401) {
    throw new ApiError("Your session expired — please log in again.", 401);
  }
  if (response.status === 404) {
    throw new ApiError(
      "One of your cards is no longer in the catalog. Edit your wallet to fix it.",
      404,
    );
  }
  if (!response.ok) {
    throw new ApiError(
      `Activity log error (${response.status}).`,
      response.status,
    );
  }
  // 204 on delete — no body to parse.
  return response.status === 204
    ? (undefined as T)
    : ((await response.json()) as T);
}

export async function logSpend(
  entry: {
    card_id: string;
    occurred_on: string;
    amount_inr: number;
    category_slug: string;
    note?: string | null;
  },
  token: string,
): Promise<SpendEntry> {
  return activityFetch<SpendEntry>("/spend", token, {
    method: "POST",
    body: JSON.stringify(entry),
  });
}

export async function logLoungeVisit(
  visit: {
    card_id: string;
    occurred_on: string;
    scope: "domestic" | "international";
    guest_count?: number;
    airport_code?: string | null;
    note?: string | null;
  },
  token: string,
): Promise<LoungeVisitEntry> {
  return activityFetch<LoungeVisitEntry>("/lounge-visits", token, {
    method: "POST",
    body: JSON.stringify(visit),
  });
}

export async function fetchSpendEntries(token: string): Promise<SpendEntry[]> {
  const body = await activityFetch<{ entries: SpendEntry[] }>("/spend", token);
  return body.entries;
}

export async function fetchLoungeVisits(
  token: string,
): Promise<LoungeVisitEntry[]> {
  const body = await activityFetch<{ visits: LoungeVisitEntry[] }>(
    "/lounge-visits",
    token,
  );
  return body.visits;
}

export async function deleteSpendEntry(
  id: string,
  token: string,
): Promise<void> {
  await activityFetch<void>(`/spend/${id}`, token, { method: "DELETE" });
}

export async function deleteLoungeVisit(
  id: string,
  token: string,
): Promise<void> {
  await activityFetch<void>(`/lounge-visits/${id}`, token, {
    method: "DELETE",
  });
}

/** What the log proves for a wallet — caps, milestones, lounge allowances. */
export async function fetchActivitySummary(
  cardIds: string[],
  token: string,
): Promise<ActivitySummary> {
  const params = new URLSearchParams();
  for (const id of cardIds) params.append("card_ids", id);
  return activityFetch<ActivitySummary>(`/summary?${params}`, token);
}

/** Tell us (or correct) the month a card's annual fee is charged, 1-12. */
export async function setRenewalMonth(
  cardId: string,
  renewalMonth: number,
  token: string,
): Promise<{ card_id: string; renewal_month: number }> {
  return activityFetch(`/renewal-months/${cardId}`, token, {
    method: "PUT",
    body: JSON.stringify({ renewal_month: renewalMonth }),
  });
}

/** Forget a card's renewal month. Already-forgotten is not an error. */
export async function clearRenewalMonth(
  cardId: string,
  token: string,
): Promise<void> {
  try {
    await activityFetch<void>(`/renewal-months/${cardId}`, token, {
      method: "DELETE",
    });
  } catch (err) {
    // activityFetch words every 404 as a stale-wallet card; here a 404 only
    // means there was no month to clear, which is the state we wanted.
    if (err instanceof ApiError && err.status === 404) return;
    throw err;
  }
}
