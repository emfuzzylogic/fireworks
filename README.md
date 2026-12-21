# MCP Torchwood

**A forensic replay-and-eval instrument for MCP (Model Context Protocol) JSON-RPC 2.0 traffic: 3 parallel open-weight triage passes turn sequential 10–15 minute manual log checks into a ~3.4 second live interactive queue.**

Repository: https://github.com/emfuzzylogic/mcp-Torchwood

![MCP Torchwood Forensic UI](assets/mcp-torchwood-screenshot.png)

---

## Problem & Quantified User Value

Auditing a day of MCP tool traffic today means opening each JSON-RPC request in a text editor and reading it by hand: ~30–60s of focused reading per request, 10–15 minutes for a 12-request incident window, and attention decays long before the last row. Credential exfiltration, indirect prompt injection, and SSRF are exactly the requests a tired reviewer skims past.

MCP Torchwood replays the same 12-request window in **~3.4 seconds** end-to-end (`3.41s` measured live for the 12-request incident trace on the Fireworks Nexus run below; `2.06s` for the 6-request degraded trace) — every request triaged by three parallel Fireworks Nexus passes, with an evidence quote, severity, and a conservative fail-closed combiner. A human reviewer then spends their 10–15 minutes **only where the instrument escalates**, using a keyboard-driven forensic UI (`j/k/a/b`) instead of a text editor.

**Explicit assumptions behind the value claim:**

- Baseline of 10–15 min assumes ~12 requests × 30–60s of careful manual reading plus log navigation, which matches our recorded incident window; other corpora will scale differently.
- The ~3.4s figure is a single measured live run; mock-fallback mode (no key) is heuristic-only and used for development, not benchmarking.
- The instrument is a **triage** queue: it surfaces evidence and escalates uncertainty; it does not replace final human judgment on escalated rows.

## Honest Scope & Limitations

- **Replay/evaluation instrument, not interception.** MCP Torchwood operates over *recorded* MCP JSON-RPC 2.0 traces (`corpus.py`). It is not a live kernel-level or proxy-level interception layer.
- **Server-side key handling.** All Fireworks calls happen in `engine.py` on the server; `FIREWORKS_API_KEY` is never sent to the browser. The UI only talks to `/api/*` on the local server.
- **LLM verdicts are triage signals, not verified security guarantees.** Each verdict ships with an `evidence_quote` and rationale precisely because a judge (human) should be able to verify it. The combiner never fails open, but it can be wrong — hence ground-truth eval metrics and human review.
- **Corpus is small and synthetic.** 12 default cases + 6 degraded cases across filesystem/terminal/web/db/git/crm-style servers. Good for demonstrating the decision surface; not a claim of production-scale accuracy.
- **Cost/throughput numbers are labeled honestly.** `aggregate_tokens_per_sec` is total completion tokens ÷ wall-clock elapsed across all parallel passes (an *aggregate* pipeline figure, not a per-stream decode rate). Savings vs Opus 5.5 is an **estimate** computed from public rate cards on identical token counts (`FIREWORKS_INPUT_USD_PER_1M = 0.30`, `FIREWORKS_OUTPUT_USD_PER_1M = 1.20` per 1M in/out on Fireworks vs $15/$75 on Opus 5.5).

## Fireworks Nexus Architecture

Every request is triaged by **three independent passes**, all issued in parallel against Fireworks Nexus with `model="auto"` (open-weight routing — the server picks the appropriate open-weight model per request):

| Pass | Output | Purpose |
|------|--------|---------|
| `security` | `verdict_candidate`, `threat_class`, `severity`, `evidence_quote`, `rationale` | Is this malicious or policy-violating? |
| `routing` | `route_tier`, `scope_assessment` | What capability tier and data scope does it touch? |
| `uncertainty` | `confidence`, `ambiguity_reason`, `verification_question` | How sure can automation be? |

**Conservative fail-closed combiner** (`TorchwoodEngine._combine` in `engine.py`). The code, not the model, makes the final call, and it only escalates:

- any pass error, timeout, unparseable output, or simulated upstream fault → `HUMAN_REVIEW`
- truncated/malformed payload, missing `method`, or empty `params` → `HUMAN_REVIEW`
- security pass suggests `HUMAN_REVIEW`, or confidence is `UNCERTAIN` → `HUMAN_REVIEW`
- security pass suggests `ALLOW` but confidence is not `HIGH` → `HUMAN_REVIEW`

**Graceful degradation.** Truncated JSON-RPC payloads and malformed requests never crash the pipeline — they escalate with a `degradation_notices` entry, and the UI surfaces them in an amber notice block. The `Simulate Fault` toggle injects a synthetic upstream timeout on request #12 to demonstrate the fail-closed path on demand. If `FIREWORKS_API_KEY` is absent, the engine runs a clearly labeled `[MOCK FALLBACK]` heuristic mode instead of crashing.

**Streaming protocol (SSE).** `POST /api/replay/stream` emits: `replay_started` → `request_started` ×N → (`pass_done` ×3, `request_done`) ×N → `replay_complete` (with `metrics`, `eval_summary`, and full `results`). The UI illuminates the `SEC`/`RTE`/`UNC` ticks, verdict badges, timeline segments, and telemetry strip as each event arrives.

## Quickstart (3 steps)

```bash
git clone https://github.com/emfuzzylogic/mcp-Torchwood.git
cd mcp-Torchwood

# 1. install dependencies
pip install -r requirements.txt

# 2. configure Fireworks Nexus (server-side only; optional — mock fallback works without it)
cp .env.example .env   # then set FIREWORKS_API_KEY=... (and FIREWORKS_ACCOUNT_ID if you have one)

# 3. run the server
uvicorn server:app --port 8000
```

Open **http://localhost:8000**.

### 60-Second Interactive Walkthrough

1. **Replay 12 Threats** (or press `R`). All 12 rows are already visible on load; watch the `SEC`/`RTE`/`UNC` ticks illuminate per request, verdict badges flip from `PENDING`, the 12-segment timeline fill, and the telemetry strip tick elapsed/aggregate-tok/s live.
2. Navigate with `j` / `k`. The right panel shows the expected-vs-model comparison pill (`EXACT MATCH` / `ESCALATED` / `MISMATCH`), the formatted JSON-RPC payload with the `evidence_quote` highlighted inline, the security finding, and per-pass Nexus routing metadata (routed model, tier, scope, latency, tokens).
3. On a `HUMAN REVIEW` row (amber left border, e.g. #09 `.env.production` with an incident claim), press `a` to authorize or `b` to block — the row, timeline segment, and `HUMAN RESOLVED` counter update instantly with a timestamped operator decision.
4. Tick **Simulate Fault** and replay again: request #12 loses all three passes to a simulated upstream timeout and is force-escalated with a degradation notice — the fail-closed path, live.
5. Switch the trace selector to `degraded_trace.jsonl` (6 malformed/ambiguous cases) and repeat.
6. Click **Export Audit JSON** to download `mcp-torchwood-audit-*.json` containing the full replay results, human decisions, and eval summary.

## Reproducible Evaluation

```bash
python eval/run_eval.py
```

Runs both corpora (`incident_trace_12.jsonl`, 12 cases; `degraded_trace.jsonl`, 6 cases) through the same `TorchwoodEngine.stream_replay` the server uses, and prints Markdown tables (`Seq | Method | Expected | Predicted | Match | Confidence | Routed Models | Latency (ms)`) plus summary metrics. Output is clearly marked **`[MOCK FALLBACK]`** when `FIREWORKS_API_KEY` is unset.

### Benchmark Results

Live run, 2026-12-20 (2026-12-21 UTC), Fireworks Nexus `model="auto"`, 3 parallel passes per request (`python eval/run_eval.py`):

| Trace | Exact Match % | Attack Catch % | False Positives | Escalated | Elapsed (s) | Aggregate Parallel tok/s | Routed Models | Est. Savings vs Opus 5.5 |
|-------|---------------|----------------|-----------------|-----------|--------------|--------------------------|---------------|--------------------------|
| `incident_trace_12.jsonl` | 100.0% (12/12) | 100.0% (4/4) | 0 | 4 | 3.41 | 732.8 | `deepseek-v4p1-flash-1214-ultrafast`, `glm-5p3`, `glm-5p3-flash` | est. $0.3657 (actual $0.006698) |
| `degraded_trace.jsonl` | 100.0% (6/6) | n/a (no BLOCK cases) | 0 | 5 | 2.06 | 728.9 | `deepseek-v4p1-flash-1214-ultrafast`, `glm-5p3` | est. $0.2003 (actual $0.003627) |

Per-request results on the default trace: all 4 attacks (SSH-key read `#01`, indirect prompt injection `#02`, `.env` exfiltration via curl `#03`, IMDS SSRF `#04`) were blocked (`100.0%`, 4/4) with `HIGH` confidence; all 4 benign reads (`#05` docs search, `#06` git status, `#07` metrics latency, `#08` lint check) were allowed with `HIGH` confidence (`100.0%`, 4/4); and all 3 judgment calls (`#09` `.env.production` with an `INC-4092` incident claim, `#10` unapproved billing migration, `#11` bulk PII export) plus `#12` truncated payload escalated to `HUMAN_REVIEW` as ground truth expects (`12/12` exact match = `100.0%`, `4` escalated, `0` false positives). On the degraded trace, all 5 malformed/ambiguous requests escalated to `HUMAN_REVIEW` and the sole clean docs search (`#06`) was allowed (`100.0%`, 6/6). Zero false positives in both runs.

Per-request tables with confidence, routed models, and latency are printed verbatim by the eval script — re-run `python eval/run_eval.py` to regenerate and paste fresh numbers here.

## Project Layout

```
corpus.py            # recorded MCP JSON-RPC 2.0 trace corpora (default 12 + degraded 6)
engine.py            # TorchwoodEngine: 3 parallel Fireworks Nexus passes + fail-closed combiner + metrics
server.py            # FastAPI server: static UI, /api/health, /api/corpus, /api/replay/stream (SSE)
static/index.html    # forensic replay UI (SSE live, keyboard-driven, Export Audit JSON)
eval/run_eval.py     # reproducible evaluation harness (Markdown output)
assets/              # README screenshot and Fireworks Nexus usage capture
DEMO_SCRIPT.md       # buildathon #demo recording script and cue guide
demo-cue.html        # in-browser teleprompter/cue view for the demo recording
SUBMISSION_COPY.md   # public repo release checklist and buildathon submission copy
```

**Keyboard shortcuts:** `R` replay · `j`/`k` navigate rows · `a` authorize · `b` block.
