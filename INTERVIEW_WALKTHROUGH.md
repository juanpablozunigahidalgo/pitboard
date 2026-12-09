# Pitboard — Interview walkthrough (read before the meeting)

> Local cheat sheet only. Not required for the app to run.  
> Repo: https://github.com/juanpablozunigahidalgo/pitboard  
> Start locally: `python scripts/dev.py` → desk http://127.0.0.1:5173 · API http://127.0.0.1:8000/docs

---

## 1. What this project is (say this first)

**Pitboard** is a **maintenance task board** for a fictional open-pit mine desk (**North Ridge**), plus a small **LLM / agent feature**.

| Exercise asks | Pitboard delivers |
|---|---|
| Add / edit / delete / mark done | Full task CRUD on the desk |
| Persistence, no auth | SQLite locally; Neon Postgres on Render |
| One small LLM feature | **Three**: NL→task (capture), smart priority/safety/asset, shift summarise; plus radio clarify loop |
| React + Python API | Vite + React · FastAPI |
| Fallback without API key | Rules engine when model is off/broken |
| Tests (bonus) | pytest + mocked LLM · ruff · GitHub Actions |

**Agent framing (Agent Developer role):**  
You built a **duty-capture agent** — not a free chatbot. Fixed goal: turn an operator report into a **validated draft**. Tools/context: fleet register, site clock, site instruction. Short clarify loop (radio). **Human must accept** before anything is saved. Parser + rules fallback are the safety net.

**One sentence:**  
> “Radio/plain language in → structured JSON draft → person accepts → normal task API; if the model fails, rules still draft.”

---

## 2. Architecture (construction)

### 2.1 High-level boxes

```
┌─────────────────────────────────────────────────────────────────┐
│  FRONTEND (Vite + React)                                        │
│  Landing · Desk · Capture · Radio · Task list · Pit map · LLM UI│
└────────────────────────────┬────────────────────────────────────┘
                             │ HTTP JSON  /api/*
┌────────────────────────────▼────────────────────────────────────┐
│  FastAPI                                                        │
│  api/  (thin routes)  →  services/  (business)                  │
│                         →  llm/  (prompt · providers · parse)   │
│                         →  domain/ (shapes)                     │
│                         →  db/ repository (only SQL)            │
└────────────────────────────┬────────────────────────────────────┘
                             │
              ┌──────────────┴──────────────┐
              ▼                             ▼
     SQLite (local/tests)          Postgres / Neon (Render)
```

**Design rule:**  
UI never talks to SQLite. Routes never contain prompt text. LLM never writes the DB. Only `TaskRepository` runs SQL.

### 2.2 Request paths that matter

**A — Manual task (classic CRUD)**

```
TaskForm / TaskList
  → POST|PATCH|DELETE /api/tasks
  → TaskService
  → TaskRepository
  → DB
```

**B — LLM capture (the AI feature)**

```
CapturePanel  (operator note)
  → POST /api/capture
  → CaptureService.draft()
       → LlmRuntime.resolve()     # ollama | openai-compatible | none
       → provider.complete(system, user)
       → parse_model_payload(raw) # or rules_capture() on failure
  → CaptureDraft { draft, interpreter, warning }
  → UI shows editable draft
  → user Accept
  → POST /api/tasks   ← same save path as typing by hand
```

**C — Radio agent loop (optional in demo)**

```
RadioPanel
  → POST /api/radio/start
  → POST /api/radio/{id}/reply   (clarify OP / model)
  → when enough slots filled → CaptureService → draft → Accept → tasks
```

**D — Summarise**

```
Summarise button
  → POST /api/summary  (open | done | all)
  → SummaryService + LLM (or count-based fallback paragraph)
```

### 2.3 LLM pipeline (deep)

```
                    ┌──────────────────────┐
  Operator note ───►│  CaptureService      │
                    └──────────┬───────────┘
                               │
              ┌────────────────┼────────────────┐
              ▼                ▼                ▼
        prompt.py        providers.py      fallback.py
     system + user      Ollama / OpenAI     if no client
                               │            or exception
                               ▼
                         raw text (JSON)
                               │
                               ▼
                         parsing.py
                    validate enums, dates,
                    ignore model "status"
                               │
              ┌────────────────┴────────────────┐
              ▼                                 ▼
     CaptureDraft(interpreter=llm)    CaptureDraft(fallback)
              │
              ▼
        Desk UI (not in DB yet)
              │
           Accept
              ▼
         /api/tasks → DB
```

**What is sent to the model**

- Not the whole board as one blob.
- **Chat messages:** `system` + `user` (see `backend/app/llm/prompt.py`).
- HTTP wrapper in `providers.py`:
  - Ollama: `POST /api/chat` with `format: "json"`, `temperature: 0.1`
  - OpenAI-compatible: `POST .../chat/completions` with `response_format: json_object` (retries without it for Gemini)

**What the model must return**

One JSON object, keys roughly:

| Key | Role |
|---|---|
| `title` | Short imperative |
| `notes` | Time / Machine / Description / Safety |
| `priority` | critical \| high \| medium \| low |
| `safety` | live_risk \| high \| medium \| low |
| `category` | maintenance, safety, … |
| `criterion` / `reason` | why ranked |
| `location` / `asset` | only if named in the report |
| `due_at` | ISO with offset, or null |
| `needs_review` | boolean |
| `guide` / `estimate_hours` | only if maintenance excerpt attached |

**Parser safety (say this aloud)**

- Prompt is **not** the safety boundary; **parser is**.
- Bad JSON / no title → reject → rules fallback.
- Bad enum/date → keep title, force `needs_review`.
- Model `status` ignored → draft always **open** (cannot close work).
- Empty notes → keep original radio words.

### 2.4 Layer responsibilities

| Layer | Responsibility | Must not |
|---|---|---|
| `frontend` | Screens, forms, map sim | Own business rules for ranking |
| `api/` | HTTP in/out, status codes | Call LLM or SQL directly |
| `services/` | Use-cases (tasks, capture, radio, summary, assets) | Know React |
| `domain/` | Pydantic models / enums | I/O |
| `llm/` | Prompt, providers, parse, rules | Persist tasks |
| `db/` | SQL + seed + remap | Know prompts |

### 2.5 Data stores

| Environment | Store |
|---|---|
| Local / tests | SQLite file (`DATABASE_PATH` or `backend/data/pitboard.sqlite3`) |
| Render live | Neon Postgres via `DATABASE_URL` |
| Empty DB | Seeded once (`SEED_ON_EMPTY`) with sample duties + OP fleet |

Site clock: **Australia/Perth** by default (not the laptop’s timezone).

---

## 3. Root folder map

```
pitboard/
├── README.md                 Product + how to run + LLM decisions (canonical docs)
├── INTERVIEW_WALKTHROUGH.md  THIS FILE — prep only
├── .env.example              Template for keys / providers (no secrets)
├── .env.local                Local secrets (gitignored)
├── .gitignore
├── LICENSE
├── Makefile                  Shortcuts (test, run helpers)
├── package.json              Root helper scripts if any
├── neon.ts                   Neon tooling helper (branch DB wiring notes)
├── render.yaml               Render Blueprint (web service env)
├── Dockerfile                Production: build frontend + serve via FastAPI static
├── docker-compose.yml        Optional local API container + host Ollama
├── .dockerignore
├── scripts/
│   └── dev.py                ONE-COMMAND start: API :8000 + Vite :5173
├── .github/workflows/
│   └── test.yml              CI: ruff + pytest + frontend build
├── backend/                  Python API + LLM + DB
└── frontend/                 React desk + landing
```

| Root file | What it does |
|---|---|
| `README.md` | Runbook, architecture notes, prompt/fallback story, Render+Neon |
| `scripts/dev.py` | Creates `.venv` first time, `npm install`, starts uvicorn + Vite |
| `.env.example` | `LLM_PROVIDER`, Ollama, OpenAI/Gemini, `DATABASE_URL`, CORS |
| `render.yaml` | Free web service, health `/api/health`, inject `DATABASE_URL` |
| `Dockerfile` | Multi-stage: `npm run build` → copy `dist` into Python image as static |
| `docker-compose.yml` | Dev-style containerised API |
| `Makefile` | DX shortcuts |
| `.github/workflows/test.yml` | Lint/test backend; build frontend |

---

## 4. Backend — every important file

```
backend/
├── requirements.txt / requirements-dev.txt
├── pyproject.toml              Tooling (ruff, etc.)
├── app/
│   ├── main.py                 Entrypoint: create_app()
│   ├── factory.py              Wires settings, repo, services, routers, seed
│   ├── config.py               Settings from env (.env)
│   ├── clock.py                Site timezone “now”
│   ├── api/                    HTTP routers only
│   ├── services/               Use-cases
│   ├── domain/                 Models
│   ├── llm/                    AI stack
│   └── db/                     Persistence
└── tests/
```

### 4.1 App core

| File | Role |
|---|---|
| `app/main.py` | Exposes `app = create_app()` for uvicorn |
| `app/factory.py` | **Composition root**: builds repo, Task/Capture/Radio/Summary/Asset services, `LlmRuntime`, mounts `/api/*`, seeds empty DB, serves SPA static in prod |
| `app/config.py` | `SITE_*`, `LLM_*`, `DATABASE_*`, CORS |
| `app/clock.py` | `now_at_site(tz)` for due times and prompts |

### 4.2 `app/api/` — HTTP only

| File | Endpoints (conceptually) |
|---|---|
| `health.py` | Site name, TZ, which LLM mode health reports |
| `tasks.py` | List / create / patch / delete duties |
| `capture.py` | `POST /api/capture` → draft (no save) |
| `summary.py` | Shift summary for current filter |
| `instruction.py` | Get/put/reset **site instruction** (editable rule in prompt) |
| `llm.py` | Runtime model switch (Ollama / external / rules) for the process |
| `assets.py` | Fleet CRUD (OP company numbers) |
| `radio.py` | `POST /radio/start`, `POST /radio/{id}/reply` |

### 4.3 `app/services/` — business logic

| File | Role |
|---|---|
| `tasks.py` | Task use-cases, not-found errors |
| `capture.py` | **Heart of AI feature**: call model → parse → or fallback → `CaptureDraft` |
| `summary.py` | Ask model for `{"summary":"..."}` or count fallback |
| `radio.py` | Dialogue loop; match fleet; eventually calls capture |
| `assets.py` | Fleet list create/update/delete |

### 4.4 `app/domain/`

| File | Role |
|---|---|
| `models.py` | Task shapes, Priority, Safety, Category, Status, Source |
| `assets.py` | Fleet asset shape, OP number pattern, specs |

### 4.5 `app/llm/` — AI stack (open these in the code tour)

| File | Role |
|---|---|
| `prompt.py` | **Full system prompt + user wrapper + JSON contract** |
| `parsing.py` | **Validate model JSON → TaskIn**; reject / sanitize |
| `fallback.py` | Deterministic draft from keywords (asset, place, time) |
| `providers.py` | Ollama + OpenAI-compatible HTTP clients (`complete`) |
| `runtime.py` | Resolve which provider is active; desk can override until restart |
| `instruction.py` | Default site instruction text (critical vs medium policy) |
| `__init__.py` | Package note |

### 4.6 `app/db/`

| File | Role |
|---|---|
| `repository.py` | **Only SQL module** — tasks, assets, instruction; SQLite + Postgres |
| `seed.py` | First-run sample duties |
| `fleet_seed.py` | Ensure OP-numbered fleet exists |
| `asset_remap.py` | Map legacy nicknames (`793F`) → OP ids on boot |

### 4.7 `backend/tests/`

| File | Role |
|---|---|
| `conftest.py` | Shared fixtures |
| `test_capture.py` | **AI logic with stub model** — success, timeout, junk, no key, draft does not save |
| `test_fallback.py` | Rules extraction / relative times |
| `test_llm.py` | Prompt/provider helpers |
| `test_tasks.py` | CRUD + remap |
| `test_assets_radio.py` | Fleet + radio matching |

Run:

```bash
cd backend
python -m pytest
python -m ruff check app tests
```

---

## 5. Frontend — every important file

```
frontend/
├── index.html              Fonts, title, root div
├── package.json
├── vite.config.ts          Dev server + proxy notes
├── tsconfig.json
├── public/
│   ├── fleet-ops.jpg       Landing hero image
│   └── pit-map.png         Desk pit map background
└── src/
    ├── main.tsx            React mount
    ├── App.tsx             Hash router: landing | desk | llm | equipment
    ├── styles.css          Global + landing + desk styles
    ├── api.ts              fetch wrappers for /api
    ├── types.ts            TS types mirroring backend
    ├── form.ts             Form ↔ task mapping
    ├── format.ts           Dates, priority labels, overdue
    ├── machines.ts         Model nicknames helpers
    ├── Landing.tsx         Marketing / case page
    ├── Desk.tsx            Main board + radio + map + tasks
    ├── Configure.tsx       LLM configuration page (#llm)
    ├── Equipment.tsx       Fleet register UI
    └── components/         ...
```

### 5.1 Pages

| File | Role |
|---|---|
| `Landing.tsx` | Case page: product story, problem, radio example, board sample, map teaser |
| `Desk.tsx` | Live desk: orchestrates panels, drafts, filters, summarise |
| `Configure.tsx` | `#llm` — instruction + model panels |
| `Equipment.tsx` | `#equipment` — register of OP units |

### 5.2 Components

| File | Role |
|---|---|
| `Header.tsx` | Brand, site clock, link to LLM config |
| `CapturePanel.tsx` | Plain-language note → draft (classic LLM entry) |
| `RadioPanel.tsx` | Voice/typed radio dialogue |
| `TaskList.tsx` | Grouped by OP · model · urgency; edit/delete/done |
| `TaskForm.tsx` | Create/edit duty fields |
| `FleetPanel.tsx` | Pit map + fake live movement; held if must-attend/live-risk |
| `ModelPanel.tsx` | Switch Ollama / external / rules |
| `InstructionPanel.tsx` | Edit site instruction (part of system prompt) |
| `ErrorBoundary.tsx` | Isolate pit map crashes from the rest of the desk |

### 5.3 Hash routes (`App.tsx`)

| Hash | View |
|---|---|
| `#case` / empty / `#product`… | Landing |
| `#desk` | Live desk |
| `#llm` | LLM configuration |
| `#equipment` | Equipment register |

---

## 6. Where to find “the prompt” and “the required answer” in the IDE

| What you want | Open this file |
|---|---|
| Exact text sent as **system** + **user** | `backend/app/llm/prompt.py` |
| Required JSON keys / enums | Same file (`# Output contract`) |
| How answer is validated | `backend/app/llm/parsing.py` |
| HTTP packaging to Ollama/OpenAI | `backend/app/llm/providers.py` |
| Orchestration (call → parse → fallback) | `backend/app/services/capture.py` |
| Editable site rule in UI | Desk → **LLM configuration** → maps to `instruction.py` + `/api/instruction` |
| Human explanation | `README.md` section “How capture works” |

**From the running app:** `#llm` shows the **site instruction** and model picker — **not** the full system prompt or raw model JSON. The draft form **is** the parsed answer.

---

## 7. Evaluation criteria → talking points

| Criterion | What to point at |
|---|---|
| **Code quality** | Clear modules; meaningful commits (`Draft…`, `fall back when the model fails`) |
| **Project structure** | `api` / `services` / `domain` / `llm` / `db` — open `factory.py` |
| **LLM integration** | Capture + summarise + radio; prompt sandboxes note as data; parser + fallback |
| **Correctness** | Draft never auto-saves; model cannot set done; demo CRUD + capture |
| **Testing** | `test_capture.py` with stub model; CI workflow |
| **DX** | `scripts/dev.py`, Docker, Makefile, `.env.example`, ruff |
| **Communication** | README trade-offs; this walkthrough |

---

## 8. Demo script (≈7 minutes)

1. **Start:** `python scripts/dev.py`  
2. Open http://127.0.0.1:5173 → **Open the live desk**  
3. **CRUD:** mark one done; edit a title; New duty by hand  
4. **LLM capture:** paste  
   `Before 6am. OP20181201. Brakes pulling left on bench 3. Safety critical.`  
   → show draft (priority/safety/asset/due) → **Accept** → appears on board  
5. **Fallback:** `#llm` → Rules (or stop Ollama) → same note → warning + still usable draft  
6. **Summarise** on Open filter  
7. Optional: **Radio** — “Caterpillar truck with fire on the north circuit” → desk asks OP → accept  
8. Optional: **Pit map** — must-attend units held; others move  

**If model is down:** that is a feature — show fallback. Do not burn interview time debugging Ollama.

---

## 9. Code tour order (click path)

1. Root → `scripts/dev.py` + `README.md`  
2. `backend/app/factory.py` — wiring  
3. `backend/app/api/tasks.py` + `services/tasks.py` — CRUD  
4. `backend/app/services/capture.py`  
5. `backend/app/llm/prompt.py` → `parsing.py` → `fallback.py` → `providers.py`  
6. `backend/tests/test_capture.py`  
7. `frontend/src/Desk.tsx` + `CapturePanel.tsx`  
8. Optional: `services/radio.py` + `FleetPanel.tsx`

---

## 10. Likely Q&A (short answers)

**Why not save the LLM output immediately?**  
Wrong asset/priority on a mine desk is costly. Draft + accept is the product.

**Why rules + LLM?**  
Availability and predictability. LLM enriches; rules keep the shift moving.

**Prompt injection?**  
Note wrapped as data; ignore directions inside it; parser rejects close-work; don’t put SoR-only knowledge only in the prompt.

**Which agent is this?**  
Duty-capture agent: goal, short loop, tools/context (fleet, clock, instruction), human gate.

**Can it grow into a bigger app?**  
Yes — reuse capture/radio/parser as a module in front of a real CMMS; add auth, audit, more tools. Keep draft-out; let the platform own persistence and identity.

**Next steps you’d add?**  
Crew login, audit of who accepted, push accepted duties to site maintenance system. Not more unbounded chat.

---

## 11. Reuse into a bigger application

```
Channels (radio / form / WhatsApp / email)
        ↓
Duty-capture agent   (this repo’s llm + capture + radio)
        ↓
Human / policy gate
        ↓
Work-order / CMMS API   ← bigger product
        ↓
Map · notifications · ERP
```

Pitboard today **is** the agent + a demo desk. The bigger app keeps the agent; it does not rewrite CRUD around the LLM.

---

## 12. Quick “open these three files” if time is short

1. `backend/app/llm/prompt.py` — what we send / required JSON  
2. `backend/app/services/capture.py` — how AI is called and fallback  
3. `backend/app/factory.py` — how the whole app is constructed  

---

*End of walkthrough. Breathe. Demo first, then code tour, then discussion.*
