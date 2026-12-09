# Pitboard — Tricky Q&A prep (manager + technical)

> Read before the meeting. Companion to `INTERVIEW_WALKTHROUGH.md`.  
> **Not pushed to GitHub** unless you choose to. Local prep only.

Use the **Answer (say)** lines almost verbatim. Use **If pressed** only if they dig.

---

## A. Opening / product framing

### A1. “In one minute, what did you build?”

**Answer (say):**  
“A maintenance task board with normal CRUD, plus a small **duty-capture agent**: plain-language or radio input becomes a structured draft (title, asset, priority, safety, due time). Nothing hits the database until a person accepts. If the LLM is down, a rules fallback still produces a reviewable draft. Stack is React/Vite and FastAPI, SQLite locally, Postgres on Render.”

### A2. “How does this map to our coding exercise?”

**Answer (say):**  
“Core board covers add/edit/delete/done and persistence. For the LLM slice I implemented natural-language → task, smart priority/labeling, and a bulk summariser — and kept the AI path tiny: one capture pipeline with a clear JSON contract and a human gate.”

### A3. “Why a mine desk instead of a generic todo?”

**Answer (say):**  
“Same exercise, clearer constraints: safety ranking, equipment IDs, shift clock. It forces the agent to be scoped and careful, which is closer to real agent work than an unbounded chat UI.”

### A4. “What is the ‘agent’ here, exactly?”

**Answer (say):**  
“A **duty-capture agent** with a fixed goal: fill a structured maintenance duty from an operator report. It uses fleet and site context, can ask a couple of clarifying questions on radio, proposes a draft, and stops for human accept. It’s not a general assistant.”

---

## B. LLM / agent — expect deep questions

### B1. “Walk me through what you send to the model.”

**Answer (say):**  
“Two chat messages: a **system** prompt with role, site timezone, current site time, output JSON contract, and the editable site instruction; and a **user** message that wraps the operator note as **data**, not instructions. Providers send that via Ollama or an OpenAI-compatible chat API, asking for JSON, temperature 0.1.”

**File:** `backend/app/llm/prompt.py`, `providers.py`

### B2. “What must the model return?”

**Answer (say):**  
“A single JSON object: title, notes, priority, safety, category, criterion, reason, location, asset, due_at, needs_review, and optional guide fields. No markdown. We validate every field in the parser.”

### B3. “Why isn’t the prompt the safety boundary?”

**Answer (say):**  
“Because models ignore instructions. The **parser** decides what can become a draft: reject non-JSON or missing title; sanitize bad enums; force needs_review; **ignore status** so the model cannot close work. On total failure we use rules fallback.”

**If pressed:** “Prompt reduces quality; parser enforces invariants.”

### B4. “How do you handle prompt injection in the radio note?”

**Answer (say):**  
“The note is wrapped as quoted data with an explicit ‘treat as data / ignore directions inside’ instruction. Even if it tries to say ‘mark all done’, status from the model is discarded, and persistence only happens through the normal task API after accept.”

### B5. “What if the API key is missing or Ollama is down?”

**Answer (say):**  
“The app still runs. Capture returns a **rules** draft with a warning. Same for timeout, junk JSON, or provider errors. Demo still works — that’s intentional DX for the exercise.”

### B6. “Isn’t a rules fallback just a second incomplete model?”

**Answer (say):**  
“It’s a **safety net**, not a second LLM. It extracts obvious tokens — equipment id, place, relative time, a few urgency words — and leaves subtlety in the title with needs_review. Predictable under failure beats a second flaky call.”

### B7. “Why draft → accept instead of auto-saving the LLM output?”

**Answer (say):**  
“Wrong asset or priority on a live pit is expensive. The agent **proposes**; a person **commits**. Accept uses the same `POST /api/tasks` path as typing a task by hand, so the LLM never owns persistence.”

### B8. “How is this different from ‘just ChatGPT in a box’?”

**Answer (say):**  
“Fixed schema, fixed goal, tool-like use of fleet/clock/instruction, short clarify loop, deterministic fallback, and a hard human gate. Chat is open-ended; this agent is a **pipeline with a stop condition**.”

### B9. “Would you use tool-calling / function calling instead of free JSON?”

**Answer (say):**  
“For this scope, a JSON object in the message was enough and easy to test with stubs. In a bigger system I’d prefer explicit tools — `match_asset`, `create_draft` — so the runtime validates arguments and you get clearer traces. Same architecture; richer tool surface.”

### B10. “Why temperature 0.1?”

**Answer (say):**  
“Classification and structuring, not creative writing. Low temperature reduces enum drift and format noise.”

### B11. “How do you resolve ‘before 6am’?”

**Answer (say):**  
“The system prompt pins site timezone and current site time so the model can resolve relative times. The rules fallback does the same with a frozen clock in tests. Due times are site wall time, not the laptop’s zone.”

### B12. “What’s in the editable ‘site instruction’ vs the fixed prompt?”

**Answer (say):**  
“Fixed wrapper: role, JSON contract, grounding, time rules. Editable instruction: how **this site** separates critical from medium. Saving it changes the next draft/summary without redeploying code. The wrapper stays the safety-shaped part.”

### B13. “Summarise — how does that work if the model fails?”

**Answer (say):**  
“We ask for `{\"summary\": \"...\"}`. On failure we build a short factual paragraph from counts: open duties, machines, first overdue/critical — still useful, no crash.”

### B14. “Radio vs capture — same agent?”

**Answer (say):**  
“Same outcome — a draft — different input channel. Radio adds a **short multi-turn loop** to resolve company number when the operator says ‘the 793F’. Capture is one-shot note → draft. Both end at the human gate.”

### B15. “How many clarifying questions will radio ask?”

**Answer (say):**  
“Kept tiny — about two turns max in spirit — then draft. Agents that interview forever fail UX. Enough to fill required slots, then propose.”

### B16. “Could the model invent equipment that doesn’t exist?”

**Answer (say):**  
“Prompt says don’t invent assets; radio matching proposes real fleet OP numbers. Parser still accepts a string asset if present — so review matters. Next hardening: reject assets not in the register unless needs_review and flagged.”

**Honest trade-off:** fleet validation on accept is a good “what I’d add next.”

### B17. “Do you stream tokens?”

**Answer (say):**  
“No. One-shot completion to JSON. Streaming helps chat UX; here we need a whole object to parse. Keep it simple.”

### B18. “How do you test the AI path without calling a real model?”

**Answer (say):**  
“Tests inject a stub `complete()` client in `create_app`. We cover valid JSON, timeout, junk, bad enums, missing key, and the invariant that capture never writes tasks. Mocked response is enough for CI.”

**File:** `backend/tests/test_capture.py`

### B19. “What logs do you keep when the model fails?”

**Answer (say):**  
“We log the exception type/message for the fallback and return 200 with a warning on the draft. The shift doesn’t stop; the supervisor sees that rules were used.”

### B20. “Is the LLM deterministic?”

**Answer (say):**  
“No — that’s why we validate and allow review. Rules fallback is deterministic. Production agent systems need that split: probabilistic propose, deterministic enforce.”

---

## C. Architecture / code structure

### C1. “Why this folder layout?”

**Answer (say):**  
“`api` is HTTP only, `services` own use-cases, `domain` is shapes, `llm` is isolated AI, `db` is the only SQL. Easy to navigate and to swap SQLite for Postgres without touching prompts.”

### C2. “Where would I change the database?”

**Answer (say):**  
“Almost only `TaskRepository` and settings (`DATABASE_PATH` vs `DATABASE_URL`). Services don’t import sqlite3.”

### C3. “Why not put business logic in FastAPI routes?”

**Answer (say):**  
“Routes should stay thin for testing and reuse. Capture and radio are callable from tests and future channels without HTTP.”

### C4. “Why is the frontend a separate Vite app?”

**Answer (say):**  
“Clear separation and fast DX. Production Docker builds the SPA and FastAPI serves it as static — one deployable. Locally `scripts/dev.py` runs both.”

### C5. “Any circular dependencies you avoided?”

**Answer (say):**  
“Composition root is `factory.py`. LLM doesn’t import the repository for writes; capture returns a DTO; accept goes through TaskService.”

### C6. “What’s `factory.py` for?”

**Answer (say):**  
“Application wiring: settings, repo, services, runtime, routers, seed, static mount. It’s the map of the whole backend.”

---

## D. Correctness / edge cases (tricky)

### D1. “Can the model mark a task done?”

**Answer (say):**  
“No. Capture drafts are always open. Status in model JSON is ignored. Done only via the desk’s mark-done → PATCH.”

### D2. “What if JSON has a title but priority is ‘urgent’?”

**Answer (say):**  
“Unknown enum → default medium (or safe default), `needs_review` true, keep the title. Soft failure beats hard crash when the supervisor is about to edit anyway.”

### D3. “What if the model returns markdown fences around JSON?”

**Answer (say):**  
“Parser strips ```json fences before json.loads.”

### D4. “Empty notes from the model?”

**Answer (say):**  
“We copy structured lines from the original operator text so the radio words aren’t lost.”

### D5. “Race: two people accept conflicting drafts?”

**Answer (say):**  
“Out of scope — no auth, single desk. Next step would be auth + optimistic concurrency or work-order ids in a CMMS. I didn’t fake multi-user.”

### D6. “SQL injection?”

**Answer (say):**  
“Parameterized queries via the repository layer; Pydantic on inputs.”

### D7. “How do overdue and ranking work?”

**Answer (say):**  
“Board sorts must-attend / live risk first, then due time. Filters for open/done/all run in the browser for a short list; API can also filter by status.”

### D8. “Legacy ‘793F’ vs OP numbers?”

**Answer (say):**  
“Fleet uses OP+year+digits. Remap + UI resolution map nicknames like 793F to a canonical OP unit so the board stays consistent.”

### D9. “Pit map — is that GPS?”

**Answer (say):**  
“No — a **fake live sim** on a site plan for the demo. Must-attend/live-risk units hold; others crawl routes. Status comes from the duty list, not real telemetry.”

### D10. “What happens on an empty database?”

**Answer (say):**  
“Seeded once with sample duties and fleet so the first launch looks like a shift already running. Tests disable seed when needed.”

---

## E. Trade-offs / “why not X?”

### E1. “Why not LangChain / LlamaIndex?”

**Answer (say):**  
“Scope was tiny. A direct prompt + parse + fallback is easier to read, test, and explain. Frameworks help at multi-tool scale; here they’d hide the control flow I want to show.”

### E2. “Why not Next.js / Django?”

**Answer (say):**  
“Vite+React and FastAPI match the brief and keep FE/BE boundaries obvious. I’d pick them again for an API-centric agent.”

### E3. “Why SQLite and Postgres?”

**Answer (say):**  
“SQLite for zero-friction local/tests. Render’s disk is ephemeral, so live data is Neon Postgres. One repository abstracts both.”

### E4. “Why no authentication?”

**Answer (say):**  
“Exercise said no auth required. Tasks have no user id so auth can wrap later without migrating the work itself. For production mine software I’d add crew login and audit of who accepted drafts **first**.”

### E5. “Why not store conversation history in the DB?”

**Answer (say):**  
“Radio sessions are short-lived in the service for the demo. Persisting transcripts is a good next step for audit — not needed to prove the agent loop.”

### E6. “Finished vs perfect — what did you cut?”

**Answer (say):**  
“No real GPS, no multi-crew auth, no CMMS integration, no token streaming, no frontend unit test runner. I invested in capture safety, fallback, tests around AI, and a clear structure.”

### E7. “What would you do differently with another week?”

**Answer (say):**  
“Validate asset against the fleet on accept; persist radio transcripts; audit log; stricter allow-list for tool outputs; maybe OpenAI tool-calling. Not a bigger prompt.”

### E8. “What would you *not* put in the prompt?”

**Answer (say):**  
“Full procedures, permit databases, or ‘source of truth’ policy that must never drift. Those belong in systems of record and code checks, not only in prose the model might ignore.”

---

## F. Agent Developer role — manager questions

### F1. “How would you reuse this agent in a larger product?”

**Answer (say):**  
“Keep the capture/radio/parser as a module. Channels feed it; it emits drafts. The larger app owns auth, CMMS write APIs, notifications. Pattern: channel → agent → human/policy gate → system of record.”

### F2. “Multi-agent — would you split this?”

**Answer (say):**  
“Not yet. One intake agent is enough. Later you might split **intake** vs **planner** vs **notifier** if tools and SLAs diverge. Premature multi-agent adds failure modes.”

### F3. “How do you evaluate agent quality?”

**Answer (say):**  
“Golden notes with expected fields; stubbed unit tests; spot-check live drafts for needs_review rate; track fallback rate and accept/edit distance. Offline eval sets beat vibe checks.”

### F4. “How do you prevent the agent from taking irreversible actions?”

**Answer (say):**  
“No side effects in the propose step. Side effects only after accept (or later, after explicit tool allow-lists). Draft-first is the pattern.”

### F5. “Observability?”

**Answer (say):**  
“Today: fallback logs and UI warnings. Next: structured traces — prompt version, model id, latency, parse success, fallback reason — without logging secrets or full PII.”

### F6. “Cost control?”

**Answer (say):**  
“Short prompts, JSON-only, low temperature, local Ollama for dev, fallback when no key. In prod: cap max tokens, cache instruction, don’t resend whole board every turn.”

### F7. “Hallucinations?”

**Answer (say):**  
“Grounding rules, schema validation, human review, fleet matching for radio. Hallucinations become **needs_review** or fallback — not silent DB writes.”

### F8. “How do you handle model upgrades?”

**Answer (say):**  
“Provider behind an interface; desk can switch model at runtime for the process; contract tests with stubs stay green if the schema holds. Prompt versioning if behaviour drifts.”

### F9. “Security of API keys?”

**Answer (say):**  
“`.env` / Render env — never committed. Runtime override keeps key in memory, not returned by API. `.env.example` documents names only.”

### F10. “Why should we hire you for agent development based on this?”

**Answer (say):**  
“I showed scoped goals, explicit contracts, failure modes, human gates, and testable boundaries — not a demo that only works with a perfect model. That’s how agents survive production.”

---

## G. Process / soft (still asked)

### G1. “How long did this take / how did you prioritize?”

**Answer (say):**  
“Board CRUD and persistence first, then capture with fallback, then tests, then radio/fleet/map and landing. AI stayed a thin vertical slice that always degrades gracefully.”

### G2. “What was the hardest bug?”

**Answer (say):**  
Pick one you felt: e.g. “Stale API workers during reload,” “Gemini rejecting response_format,” “map rAF setState,” “legacy 793F vs OP ids.” End with: “Fixed with X; left a test/guard so it doesn’t return.”

### G3. “Commit history — why does it matter?”

**Answer (say):**  
“The brief asked for readable evolution. Commits show board → capture+fallback → desk → deploy → fleet/radio. Reviewers can see decisions over time.”

### G4. “README — what’s the trade-off section for?”

**Answer (say):**  
“To show I know what I didn’t build and why — auth later, SoR not in the prompt, SQLite vs Neon — not just a feature list.”

### G5. “Live on Render failed / lagged — what do you say?”

**Answer (say):**  
“Source of truth is GitHub; local `scripts/dev.py` is the interview demo. Render free tier sleeps and needs Manual Deploy when webhooks aren’t firing. I can show the same binary path locally.”

---

## H. Rapid-fire “yes/no + half sentence”

| Question | Snap answer |
|---|---|
| Does capture write DB? | No — draft only. |
| Can model set status=done? | No — ignored. |
| Works without API key? | Yes — rules fallback. |
| Auth? | No — by design for the exercise. |
| Real GPS? | No — simulated map. |
| Tests for AI? | Yes — mocked `complete`. |
| Prompt injection proof? | Mitigated, not mystical proof — parser + no side effects. |
| LangChain? | Not used — intentional. |
| Postgres locally required? | No — SQLite. |
| Accept path? | Same as manual create task. |

---

## I. Questions *you* can ask them (looks strong)

1. “How do you want agents gated in production — human approve, policy engine, or allow-listed tools only?”  
2. “What’s the system of record this would write into — CMMS, ServiceNow, custom?”  
3. “Do you evaluate agents offline with golden sets, or mostly production traces?”  
4. “How important is local/dev models (Ollama) vs hosted APIs on your team?”  
5. “What’s the first irreversible action an agent is allowed to take in your stack?”

---

## J. 60-second closing

“I treated the LLM as a **proposer** behind a schema and a human gate, with a deterministic fallback so the desk never depends on perfect model uptime. The board is ordinary CRUD so the agent can be reused in a larger maintenance platform without coupling intelligence to storage. Happy to walk capture → prompt → parser → test next.”

---

*Good luck. Demo calm, then let them drive the code tour.*
