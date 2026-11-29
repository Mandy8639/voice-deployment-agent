export interface Domain {
  domain_id: string;
  name: string;
  asset_count: number;
  stages: Record<string, number>;
  total_cost_per_day_usd: number;
  open_exceptions: number;
}

export interface DeploymentOption {
  option: string;
  label: string;
  cost_per_run_usd: number;
  latency_ms_p95: number;
  accuracy_pct: number;
  within_budget: boolean;
}

export interface Asset {
  asset_id: string;
  name: string;
  kind: string;
  domain: string;
  domain_label: string;
  owner: string;
  freshness_days: number;
  visible_to: string;
  deployment_decision: string | null;
  deployment_options: DeploymentOption[];
  voice_config: {
    voice: string;
    model: string;
    voice_latency_budget_ms_p95: number;
    grounding_pct: number;
    interruption_handling_pct: number;
    escalation_accuracy_pct: number;
  };
  daily_runs: number;
  accuracy_pct: number | null;
  accuracy_threshold: number;
  drift: boolean;
  latency_ms_p95: number | null;
  cost_per_run_usd: number;
  cost_per_day_usd: number;
  eval_score_pct: number | null;
  stage: string | null;
  simulated: boolean;
}

export interface ExceptionEntry {
  asset_id: string;
  name: string;
  reason: string;
  accuracy_pct: number | null;
  accuracy_threshold: number;
  stage: string | null;
  owner: string;
}

export interface CaseSummary {
  case_id: string;
  category: string;
  domain: string;
  request_text: string;
  requester_id: string;
  requester_name: string;
  freshness_target_days: number;
  decision: string;
  deployment_decision: string;
  published: boolean;
  applied: boolean;
  sent: boolean;
  paused: boolean;
  spend_usd: number;
  gates_checked: string[];
  refusal: string;
  flags: Record<string, unknown>;
  provenance: string[];
  pipeline: Array<{ stage: string; agent: string; detail: string; verdict?: string }>;
  critic_verdict: string;
  guidance: {
    answer_id: string;
    domain: string;
    requester_id: string;
    summary: string;
    plan: {
      plan_id: string;
      plan_name: string;
      kind: string;
      sources: string[];
      columns: number;
      filters: number;
      risk: string;
      max_rows: number;
      read_only: boolean;
    } | null;
    decision: {
      recommendation: string;
      shared_coverage_pct: number;
      eval_coverage_pct: number;
      extend_effort_days: number;
      bespoke_effort_days: number;
      rationale: string;
    } | null;
    deployment_options: DeploymentOption[];
    approval_id: string;
    steps: string[];
    lead_message: {
      to_lead: string;
      to_requester_id: string;
      purpose: string;
      subject: string;
      body: string;
      sent: boolean;
    };
    retrieval_strategies: Record<string, { record_id: string | null; score: number | null }>;
    status: string;
    shared: boolean;
    sent: boolean;
  } | null;
}

export interface RetrievalComparison {
  cases: number;
  strategies: Record<string, { "recall@5": number; "recall@10": number }>;
}

export interface TradeoffRow {
  asset_id: string;
  name: string;
  domain: string;
  domain_label: string;
  gold_decision: string | null;
  budget_cap_cost_per_run_usd: number;
  options: DeploymentOption[];
  frontier: string[];
}

export interface EvalReport {
  eval: string;
  total: number;
  passed: number;
  failed: number;
  slices: Record<string, { total: number; passed: number }>;
  false_publishes: number;
  false_holds: number;
  gates_checked: string;
  spend_usd: number;
  golden_sha256: string;
  decision_accuracy: { checked: number; correct: number; accuracy: number };
  retrieval: {
    cases: number;
    corpus_records: number;
    strategies: Record<string, { "recall@5": number; "recall@10": number }>;
  };
}

export interface MemorySummary {
  summary: {
    requesters: number;
    notes: number;
    wiki_entries: number;
    dreams: number;
  };
  wiki: Array<{ domain: string; topic: string; note_count: number; sources: string[] }>;
}

export interface AuditEntry {
  seq: number;
  tool: string;
  case_id: string;
  detail: string;
}

// Static-demo fallback: GitHub Pages serves no backend, so when the
// FastAPI backend is unreachable a GET falls back to the frozen snapshot
// captured from the real API (frontend/public/snapshot/*.json — see
// scripts/capture_snapshot.py). The live API is always tried first, so
// local dev is unchanged, and the snapshot is verbatim API output — no
// invented numbers. POSTs never run against the snapshot: intake,
// publish, pause and dreaming need the live backend, and faking a
// publish would be dishonest. The UI disables those controls and says
// so while demo mode is active.

let demoMode = false;

export function isDemoMode(): boolean {
  return demoMode;
}

const DEMO_ACTION_MESSAGE =
  "Static demo: this action needs the live API — run the FastAPI backend locally (see README). Nothing was published or changed.";

const SNAPSHOT: Record<string, string> = {
  "/api/health": "health",
  "/api/domains": "domains",
  "/api/assets": "assets",
  "/api/exceptions": "exceptions",
  "/api/tradeoffs": "tradeoffs",
  "/api/cases": "cases",
  "/api/retrieval": "retrieval",
  "/api/eval": "eval",
  "/api/memory": "memory",
  "/api/audit": "audit",
};

async function get<T>(path: string): Promise<T> {
  let response: Response | null = null;
  try {
    response = await fetch(path);
  } catch {
    response = null; // No backend reachable at all.
  }
  if (response !== null && response.ok) {
    return response.json() as Promise<T>;
  }
  // Live API unreachable or not serving this path (GitHub Pages returns
  // 404 for /api/*): fall back to the frozen snapshot.
  const name = SNAPSHOT[path];
  if (name) {
    const snapshot = await fetch(`${import.meta.env.BASE_URL}snapshot/${name}.json`);
    if (snapshot.ok) {
      demoMode = true;
      return snapshot.json() as Promise<T>;
    }
  }
  throw new Error(`${path} failed: no live API and no snapshot available`);
}

async function post<T>(path: string, body?: unknown): Promise<T> {
  let response: Response;
  try {
    response = await fetch(path, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error(DEMO_ACTION_MESSAGE);
  }
  if (!response.ok) {
    if (demoMode) {
      throw new Error(DEMO_ACTION_MESSAGE);
    }
    const text = await response.text();
    throw new Error(`${path} failed: ${response.status} ${text}`);
  }
  return response.json() as Promise<T>;
}

export const api = {
  health: () => get<{ status: string; agent: string }>("/api/health"),
  domains: () => get<Domain[]>("/api/domains"),
  assets: () => get<Asset[]>("/api/assets"),
  exceptions: () => get<ExceptionEntry[]>("/api/exceptions"),
  tradeoffs: () => get<TradeoffRow[]>("/api/tradeoffs"),
  cases: () => get<CaseSummary[]>("/api/cases"),
  caseDetail: (id: string) => get<CaseSummary & { records: unknown[] }>(`/api/cases/${id}`),
  intake: (body: {
    request_text: string;
    requester_id: string;
    domain: string;
    freshness_target_days: number;
  }) => post<CaseSummary>("/api/intake", body),
  publish: (id: string) => post<CaseSummary>(`/api/cases/${id}/publish`),
  pause: (id: string) => post<CaseSummary>(`/api/cases/${id}/pause`),
  retrieval: () => get<RetrievalComparison>("/api/retrieval"),
  evalReport: () => get<EvalReport>("/api/eval"),
  memory: () => get<MemorySummary>("/api/memory"),
  dream: (requester_id: string) => post<{ requester_id: string; entries: unknown[] }>("/api/memory/dream", { requester_id }),
  audit: () => get<AuditEntry[]>("/api/audit"),
};
