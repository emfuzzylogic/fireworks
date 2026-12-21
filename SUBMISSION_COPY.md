# MCP Torchwood — Submission Copy & Release Checklist

> **Pre-commit / pre-push rule:** Wait until `@verifier` and `@coordinator` confirm all QA checks and `assets/mcp-torchwood-screenshot.png` pass before running `git add`, `git commit`, or `git push`. Verify `.env`, `assets/nexus-usage.png`, and `assets/nexus-savings.png` are gitignored and never staged.

---

## 1. Public GitHub Repo Creation & Push Commands

1. Open **https://github.com/new**
2. Create the public repository with exact casing:
   - **Owner:** `emfuzzylogic`
   - **Repository name:** `mcp-Torchwood` (capital `T`)
   - **Visibility:** `Public`
   - **Initialize this repository:** Leave **unchecked** (do not add README, `.gitignore`, or license — local git history already exists on branch `main`).
   - Resulting URL: `https://github.com/emfuzzylogic/mcp-Torchwood`

3. After `@verifier` confirms QA passes, verify `.env` is NOT tracked and push from PowerShell / Git Bash:

```bash
cd "F:\Coding projects\mcp-torchwood"

# 1. Confirm .env and private assets/nexus-*.png screenshots are ignored and never staged
git status --ignored

# 2. Stage and commit final verified changes (verify .env and nexus-*.png do NOT appear in git status)
git add -A
git status
git commit -m "Rename to MCP Torchwood, refresh live eval, and add submission docs"

# 3. Link remote (exact capital T) and push main
git remote add origin https://github.com/emfuzzylogic/mcp-Torchwood.git
git branch -M main
git push -u origin main
```

---

## 2. Buildathon Portal — `#project` Tab Fields

*(Target URL: `https://ultra-fast-buildathon.fireworks.ai/dashboard/submit#project`)*

- **Public GitHub repository:**
  ```text
  https://github.com/emfuzzylogic/mcp-Torchwood
  ```

- **Project name:**
  ```text
  MCP Torchwood
  ```

- **Project description (`<= 180` chars — 179 chars):**
  ```text
  MCP Torchwood replays 12-request MCP JSON-RPC traces through 3 parallel Fireworks Nexus ultra-fast open-model checks for live security triage, routing telemetry, and human review.
  ```

- **Coding agent:**
  ```text
  Claude Code (Fireworks Nexus ANTHROPIC_BASE_URL=https://api.fireworks.ai/inference, --model auto) + Antigravity
  ```

- **What did you build on? (`<= 1000` chars — 954 chars):**
  ```text
  MCP Torchwood is a forensic replay-and-eval instrument for MCP (Model Context Protocol) JSON-RPC 2.0 traffic that turns 10-15 minute manual log reviews into a live ~3.4s interactive triage queue. Built with FastAPI (server.py), an async Fireworks Nexus engine (engine.py, TorchwoodEngine), recorded 12-request incident and 6-request degraded JSON-RPC corpora (corpus.py), a single-file dark forensic UI (static/index.html), and a reproducible eval harness (eval/run_eval.py). Each request fans out into 3 parallel model="auto" Fireworks Nexus passes (security, routing, uncertainty) streamed over SSE (/api/replay/stream) into a code-enforced fail-closed combiner: any pass error, timeout, malformed payload, missing method/params, or non-HIGH ALLOW escalates to HUMAN_REVIEW. The UI highlights evidence_quote inline, supports keyboard triage (j/k/a/b, R), live Simulate Fault injection on #12, and timestamped audit exports (mcp-torchwood-audit-*.json).
  ```

---

## 3. Buildathon Portal — `#proof` Tab Fields

*(Target URL: `https://ultra-fast-buildathon.fireworks.ai/dashboard/submit#proof`)*

- **Nexus Account ID:**
  ```text
  em-fan-8597c6a1kc6h
  ```

- **How did you use Nexus on this project?:**
  ```text
  MCP Torchwood routes all live security triage and development inference through Fireworks Nexus (account em-fan-8597c6a1kc6h) using model="auto":

  1. Runtime 3-pass parallel triage (engine.py -> TorchwoodEngine): Every MCP JSON-RPC request in incident_trace_12.jsonl (12 requests) and degraded_trace.jsonl (6 requests) fans out in parallel across three independent Fireworks Nexus completions (https://api.fireworks.ai/inference/v1, model="auto", GLOBAL_CONCURRENCY=18):
     - security pass: verdict candidate (ALLOW / BLOCK / HUMAN_REVIEW), threat_class, severity, exact evidence_quote, rationale
     - routing pass: capability route_tier (ultrafast / standard / premium) and data scope_assessment
     - uncertainty pass: confidence (HIGH / MEDIUM / UNCERTAIN), ambiguity_reason, and verification_question for escalated rows
     SSE events surface per-pass routed open models, latency, token counts, aggregate parallel throughput (tok/s), and estimated savings vs. Opus 5.5 live in the UI and eval/run_eval.py.

  2. Agentic coding workflow: Backend renaming, UI updates, and documentation updates were executed with Claude Code wired to Fireworks Nexus (ANTHROPIC_BASE_URL="https://api.fireworks.ai/inference", --model auto).
  ```

- **Nexus Screenshot Instructions (Usage & Savings):**
  1. Clean screenshots saved locally in `assets/` (gitignored via `.gitignore` so they are NOT pushed to public GitHub; zero email, API keys, or billing details exposed):
     - `assets/nexus-usage.png` — Analytics -> Usage (`Nexus Usage - Tokens: 1.14M`, `glm-5p3` + `deepseek-v4p1-flash-1214`, `Last 14 days UTC`).
     - `assets/nexus-savings.png` — Savings (`Compared to Claude Opus 5.5`, `This billing period UTC`).
  2. **Important check for `#proof` upload:** `em-fan-8597c6a1kc6h` is cropped out of those two captures. If the `#proof` rubric requires Account ID `em-fan-8597c6a1kc6h` visible inside the image, take a fresh capture on **https://nexus.fireworks.ai/analytics** and **https://nexus.fireworks.ai/savings** that includes the account ID `em-fan-8597c6a1kc6h` in the header while keeping your email address, API keys (`fw_...`), and billing/payment details cropped or blurred.
  3. Upload the clean Usage and Savings PNGs directly in the `#proof` tab upload slots.

---

## 4. Buildathon Portal — `#profiles` & Pre-Submit Checklist

*(Target URL: `https://ultra-fast-buildathon.fireworks.ai/dashboard/submit#profiles`)*

- [ ] **GitHub profile:** Verify `https://github.com/emfuzzylogic` is linked/entered accurately and `https://github.com/emfuzzylogic/mcp-Torchwood` is **Public** and accessible without login.
- [ ] **Builder / social profiles on `#profiles`:** Complete all required/optional profile links (LinkedIn, X/Twitter, Discord handle, or personal site as shown on the `#profiles` tab) and confirm autosave succeeds.
- [ ] **Application settings check (`/dashboard?view=application`):** Confirm Track & Model selections are unchanged and match your intended submission.
- [ ] **`#demo` tab recording:** Record live 4:00–4:30 (max 5:00) walkthrough in the in-browser recorder using your **own human voice** over `http://127.0.0.1:8000` (with `DEMO_SCRIPT.md` / `demo-cue.html`), including the verbatim line: `"My favorite feature about Fireworks Nexus is..."`.
- [ ] **Final security & repository sanity check:** Confirm `.env`, `assets/nexus-usage.png`, and `assets/nexus-savings.png` are NOT committed to GitHub (`git ls-files .env assets/nexus-usage.png assets/nexus-savings.png` returns empty), `assets/mcp-torchwood-screenshot.png` renders in `README.md`, and all benchmark numbers in `README.md` match `python eval/run_eval.py`.
