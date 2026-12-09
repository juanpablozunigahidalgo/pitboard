# Pitboard

[![test](https://github.com/juanpablozunigahidalgo/pitboard/actions/workflows/test.yml/badge.svg)](https://github.com/juanpablozunigahidalgo/pitboard/actions/workflows/test.yml)

**AI-assisted maintenance desk for mining operations.** Operators report machine faults in plain language or by radio; Pitboard drafts a ranked duty — equipment (OP company number), priority, safety and due time — and a person accepts it before anything is saved. Built for sites where haul fleet and plant run continuously, attention to machinery cannot wait on shift notebooks, and operators are the first line of safe reporting.

Live demo: [pitboard.onrender.com](https://pitboard.onrender.com) · Portfolio: [experimentar.eu](https://experimentar.eu)

## Business case

Mining maintenance still loses time between the pit and the workshop: a radio call about brakes, fire or a missing chock lands in a pad, a chat thread, or the wrong machine nickname (“the 793F”). Live risk sits under medium jobs. Pitboard attacks that gap with a **duty-capture agent**:

- **From the operation** — capture the fault when the operator speaks or types.
- **Into maintenance order** — AI (or rules fallback) structures and ranks the duty; safety and must-attend-now rise first.
- **Human gate** — nothing writes the board until accept; the same path as a hand-typed task.
- **Reusable pattern** — propose → review → persist, ready to sit in front of a CMMS later.

The product slice is intentionally sharp: board CRUD, capture, radio clarify loop, summarise, fleet register, and a pit-map view tied to duty status — enough to sell the agent approach without pretending to replace the full maintenance system of record.

## Run it

Python 3.11+ and Node 20+. From the repo root:

```bash
python scripts/dev.py
```

The first run creates `.venv`, installs dependencies, and installs the frontend. After that it only starts the two processes.

- Case, then the desk: http://127.0.0.1:5173 — **Open the live desk** is the board (`#desk`)
- API docs: http://127.0.0.1:8000/docs

Stop both with Ctrl+C.

No model is required. With nothing else installed, **Draft task** uses a small rules fallback and tells you so.

### Optional local model

[Ollama](https://ollama.com/) is the default provider. It stays on this machine and needs no API key.

```bash
ollama pull llama3.2
```

Leave Ollama running, then draft a note. The footer of the desk shows whether capture will call a model. Health does not probe it: a dead Ollama still says `model` until a draft fails, and that draft then falls back.

To skip the model entirely, copy `.env.example` to `.env` and set:

```bash
LLM_PROVIDER=fallback
```

`openai` is any OpenAI-compatible host (`OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`). An empty key never calls the network; capture stays on the rules.

**Free Gemini on Render:** get a key at [Google AI Studio](https://aistudio.google.com/app/apikey), then set on the web service:

```bash
LLM_PROVIDER=openai
OPENAI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
OPENAI_API_KEY=your-gemini-key
OPENAI_MODEL=gemini-2.0-flash
```

Redeploy after saving. Do not commit the key.

### Choosing a model on the desk

**Change model** overrides `.env` until the process restarts. The external key stays in memory. It is not written to the repo and it is not returned by the API. Leave the key blank to keep the one already set.

- **Local** lists models from Ollama. If Ollama is down, the list is empty and you can still type a name.
- **External** is any OpenAI-compatible host: address, model, and key.
- **Rules** skips the network.

**Summarise** writes one paragraph about the duties in the current filter (open, done, or all). It does not change the board. The model must return `{"summary": "..."}`. A failure uses a count: open duties, machines, and the first overdue or critical item. The same fallback covers a draft: a bad answer, a timeout, or no key still returns a reviewable task.

### Docker

Optional. The API is in a container, the desk is the Vite dev server, and Ollama on the host is `host.docker.internal`.

```bash
docker compose up --build
```

For a single production image (API + built desk), from the repo root:

```bash
docker build -t pitboard .
docker run --rm -p 8000:8000 -e LLM_PROVIDER=fallback pitboard
```

## Live on Render + free Postgres

GitHub holds the code. Render runs the app. Render’s free disk is ephemeral, so the live database is **Neon** (free Postgres), not a SQLite file inside the container.

1. Push this repo to GitHub (public is fine for the exercise).
2. Create a free project at [neon.tech](https://neon.tech). Copy the connection string (`DATABASE_URL`).
3. In [Render](https://dashboard.render.com): **New → Blueprint**, connect this repo, and set:
   - `DATABASE_URL` = the Neon string
   - leave `LLM_PROVIDER=fallback` unless you also set an OpenAI-compatible key
4. After deploy, open the Render URL. The case page and `#desk` are served from the same host as `/api`.

`render.yaml` is the Blueprint. The free web service sleeps when idle; the first request after sleep is slow. Neon also pauses when idle. That is normal on free tiers.

GitHub Pages cannot host the FastAPI API. Use GitHub for source and CI; use Render for the live desk.

## Tests

```bash
cd backend
python -m pytest
python -m ruff check app tests
```

Use the repo `.venv` if the system Python does not have the dependencies. On Windows: `..\.venv\Scripts\python -m pytest` from `backend`.

The capture tests use a stub model. They cover a valid draft, a timeout, junk text, a bad enum, a missing API key, and the rule that a draft does not save or delete anything. The clock in the rules tests is frozen, so "before 6am" is one specific instant.

The frontend has no test runner. `npm run build` typechecks and bundles it. GitHub Actions runs both.

## How capture works

A note goes to `POST /api/capture`. The response is a draft. The board does not change until the supervisor accepts it, and accept is a normal `POST /api/tasks`. The same path types a task by hand.

```
radio note → capture service → model, or rules
                ↓
         draft on screen (editable)
                ↓
         supervisor accepts → task repository
```

The model is behind `complete(system, user) -> str`. Ollama and an OpenAI-compatible host are the two clients. Tests pass a stub. `LLM_PROVIDER=fallback`, or a missing key, builds no client at all.

### Prompt

The system prompt pins the site timezone and the current site time, so "before 6am" and "next Monday" have a clock to resolve against. It asks for one JSON object and forbids inventing equipment, permits, or extra work. The note is wrapped as data, with an instruction to ignore directions inside it.

**LLM configuration**, in the top right of the desk, holds the site rule and the model. The rule is how North Ridge, a surface pit with a mobile fleet, separates critical from medium. Saving it changes the next draft and the next summary. Reset restores the built-in rule. The wrapper around it stays fixed: role, a JSON contract, and grounding. The note is data. A guide or an hour figure is kept only when the request included a maintenance excerpt. The open list sorts critical first, then overdue inside that band.

That instruction is not the safety boundary. The parser is.

- Not JSON, or no title: the draft is thrown away and the rules draft is used.
- JSON with a bad priority, category, or timestamp: the title is kept, the bad field is replaced, `needs_review` is forced on.
- `status` in the model JSON is ignored. A draft is always open. The model cannot close work.
- If the model leaves notes empty, the original sentence is stored on the draft so the radio words are not dropped.
- Any exception (timeout, connection error, junk) is logged as the exception type and becomes a rules draft. The request still returns 200.

Temperature is 0.1. Ollama is asked for `format: json`. The OpenAI-compatible client asks for a JSON object.

### Rules fallback

This is a safety net, not a second model. It lifts an equipment id (`793F`, `SH-02`, `EX3600`), a place (bench, haul road, workshop, plant, pit), a clock time, and a few trade words. Permit numbers such as `PTW-1844` are not assets. Anything subtle stays in the title as the person said it, with `needs_review` set.

Relative times use the site clock. "Before 6am" after 06:00 has passed means 06:00 the next site day. A named day with no clock time is due at 07:00, the shift start.

## Other decisions

**SQLite locally, Postgres when live.** `TaskRepository` is the only module that speaks SQL. Local and tests use a file (`DATABASE_PATH` or `backend/data/pitboard.sqlite3`). Set `DATABASE_URL` for Neon/Postgres on Render. Writes take a lock.

**Site time, not laptop time.** The default zone is `Australia/Perth` (UTC+8, no daylight saving). A time from the form has no offset and is read as site wall time. The board formats due times in that zone, so a laptop in another country still shows the shift clock.

**An empty database is seeded once**, with due times relative to "now", so the first launch is a shift already in progress: an overdue chock, a 793F inspection, a permit still open. Tests turn seeding off.

**Filters run in the browser.** A single desk is a short list. A query parameter `?status=` exists for when this is more than one crew.

**No login in this slice.** There is no user id on a task, so a later crew-auth and audit layer can wrap the API without migrating the work itself.

## Layout

```
backend/app/api          HTTP only
backend/app/services     task rules, capture
backend/app/domain       task shape and enums
backend/app/db           SQLite repository and seed data
backend/app/llm          prompt, parser, providers, rules
frontend/src             Vite + React desk
```

## What I would add next

Crew login, an audit trail of who accepted a draft, and a push of accepted tasks into the site's maintenance system. I would not put procedures or permits into the prompt. Those belong in the system of record, not in a sentence the model completes.

## Interview preparation (reference)

Deep walkthrough and Q&A notes used to present this project (architecture, LLM contract, demo script, tricky questions):

- [INTERVIEW_WALKTHROUGH.md](./INTERVIEW_WALKTHROUGH.md) — folder map, construction, AI chain, demo and code-tour order  
- [INTERVIEW_QA.md](./INTERVIEW_QA.md) — expected and tricky interview questions with short answers
