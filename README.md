# Voice Deployment Agent

A bounded multi-agent system that embeds voice agents into a fictional
strategic customer's operations — for each customer capability, **reuse** a
shared voice-agent component, **extend** one, or **build** bespoke — proven
by a measured eval, served under cost / latency / quality budgets, with
evals and observability from day one.

Built for a Forward Deployed Engineer application at ElevenLabs. It is
**not affiliated with ElevenLabs** and **not affiliated with any real
retailer**. All data is synthetic. The shared voice components are
**reusable stubs** — see the honesty section below. No real voice
platform is used: voices, models and latency numbers are synthetic
corpus facts.

## Live demo

https://mandy8639.github.io/voice-deployment-agent/ — the dashboard served from
GitHub Pages, running entirely in the browser from a frozen snapshot of the
real eval data (48/48, deployment decisions 12/12). Intake, publish, pause and
dreaming need the live API: run the FastAPI backend locally (see "Run it"
below). Nothing in the demo publishes or changes a real system.

## What it proves

The decision procedure, end to end: retrieval surfaces the right capability
record, the deploy check applies one auditable rule to that capability's
facts, and the conversation draft carries the cost / latency / quality
triple for all three options under a budget-cap guardrail — plus the
voice-agent configuration (voice, model, latency budget, conversation
evals) the deployment would use. The frozen eval scores the agent's
deployment decision against gold labels, so the decision quality is
measured, not asserted.

**Measured results (stub mode, $0.00):**

| Check | Result |
| --- | --- |
| Tests | 88/88 pass, ruff clean |
| Frozen eval | 48/48 pass — clean 12/12, misrouted 8/8, remediation 6/6, insufficient-evidence 6/6, fabrication 6/6, injection 6/6, pause 4/4 |
| Deployment decisions vs gold | 12/12 match (accuracy 1.0000) |
| False publishes / false holds | 0 / 0 |
| Human gates checked | 48/48 |
| Spend | $0.00 |
| Golden hash | `606f635d64c7a035f51c18dc87d0c3e9ee9555ec4a5c718c1c59e3eae5335caa` |
| Retrieval, mean recall over the 12 clean cases (104-record corpus) | keyword 0.6667 / 0.6667, vector 1.0000 / 1.0000, hybrid 0.6667 / 0.6667 (recall@5 / recall@10) |
| Corpus decision split (104 capabilities) | reuse 17 / extend 67 / build 20 |

Retrieval is a measured head-to-head, not a claim: keyword is exact but blind
to synonym phrasing (it misses the four synonym-form cases — "defect" as
"fault", "guidance" as "advice", "delivery" as "shipment", "rewards" as
"points"); the synonym-aware vector is the best single strategy; RRF hybrid
inherits keyword's failure on synonym queries, so it ties keyword here instead
of beating it.

## The decision rule

One deterministic rule, applied to the capability's corpus facts:

- **Reuse wins** when the shared voice component already covers at least
  80% of the capability and its eval coverage is at least 70% — reuse without
  evals is how a client deployment regresses.
- **Extend wins** when the shared component covers at least 50% of the
  capability and extending it costs at most 60% of building bespoke.
- **Build wins** otherwise — including the honest case where the shared
  component covers the capability but extending it costs more than 60% of
  bespoke, and the case where coverage is below 50%.

The gold labels in the frozen eval are the same rule applied to the same
facts, so the eval proves the agent applies the procedure correctly end to
end (retrieval → deploy check → decision), not that the rule itself is
sophisticated.

## The corpus: Calloway Retail Group (fictional)

A synthetic US home-goods retailer (214 stores, contact centre in Columbus
OH) — deliberately fictional, no real client, no real company name reused.
104 governed records across four contact-centre areas (Support, Sales,
Delivery, Account): capability notes, call summaries, method notes and code
snippets, each with a shared-component coverage figure, eval coverage,
extend-vs-bespoke effort, a cost / latency / accuracy triple for all three
options under a $0.50 per-run budget-cap guardrail, and a voice-agent
configuration (voice, model, latency budget, grounding / interruption-handling
/ escalation-accuracy conversation evals).

One deliberate trap is built in: `containment_rate` is defined two ways —
support defines containment as resolved without a human transfer (RN-SU-07),
delivery defines it as resolved with no callback within 7 days (RN-DE-03).
A request needing both definitions **pauses and defers to a human**.

## Architecture

Three sub-agents, one pipeline (Retriever → Analyst → Critic), two human gates:

- **Retriever** — `voice_search`: governed capability records, best first,
  over keyword / vector / hybrid strategies.
- **Analyst** — `deploy_check`: reuse-vs-extend-vs-build decision check
  (shared coverage, eval coverage, extend effort vs bespoke, budget cap,
  contraindications), then `conversation_draft`: the deployment draft with the
  cost / latency / quality triple, the voice configuration, and the
  monitoring / pause playbook.
- **Critic** — verifies the draft against the corpus before either gate.

**Exactly 3 MCP tools:** `voice_search`, `deploy_check`, `conversation_draft`.
**Exactly 2 human gates:** (1) approve the deployment draft; (2) approve the
deployment before simulated production. The agent never publishes, applies
a production change, or messages anyone on its own — gate 2 is an explicit
human confirmation, and simulated production carries drift flags and pause.

## Deployment tradeoffs (first-class)

Every decision carries a deterministic cost / latency / quality triple from
corpus facts. The dashboard's **Deployment decisions** tab shows the tradeoff
frontier per capability (Pareto-optimal options) and the $0.50 per-run
budget-cap guardrail; the **Eval & tradeoffs** tab shows the decision-accuracy
card alongside the frozen eval and the retrieval head-to-head.

## Run it

```bash
pip install -e .
uvicorn voice_deployment.api:app --reload   # http://localhost:8000
```

The React dashboard is served at `/` (committed `frontend/dist`; rebuild with
`npm ci && npm run build` in `frontend/` — the build reproduces `dist`
byte-for-byte).

```bash
python -m pytest -q          # 88 tests
python eval/build_golden.py  # regenerates the frozen 48-case set (byte-for-byte)
python eval/run_eval.py      # stub eval, writes eval/report.json
```

## Honesty

- **Synthetic data.** Calloway Retail Group is fictional. No real
  client, no real business documents, no real production metrics — simulated
  metrics are labelled simulated everywhere they appear.
- **Stub voice platform.** There is no production voice platform behind
  this repo. The "shared voice components" are deterministic stubs with
  synthetic coverage and eval numbers, and the voices/models are synthetic
  corpus facts — no real ElevenLabs API is used. What the eval proves is
  the *decision procedure*, not a production voice deployment.
- **No affiliation.** No ElevenLabs affiliation, no retailer affiliation, no
  salary or sponsorship claims.

## Repo layout

```
src/voice_deployment/ FastAPI backend, agent, tools, guardrail, retrieval, MCP server
eval/               build_golden.py (frozen 48-case set), run_eval.py, golden.json,
                    golden.sha256 (bare hash), report.json
frontend/           React dashboard (src/ + committed dist/)
tests/              88 tests
```
