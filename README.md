# Pitboard

[![test](https://github.com/juanpablozunigahidalgo/pitboard/actions/workflows/test.yml/badge.svg)](https://github.com/juanpablozunigahidalgo/pitboard/actions/workflows/test.yml)

Shift task board for a fictional open-pit iron ore desk, **North Ridge**, in the Pilbara. Supervisors lose work between day shift and night shift because it lives in radio calls and scraps of paper. Pitboard is one desk: add, edit, close, and delete tasks, and turn a plain-language note into a task the supervisor has to accept before it is saved.

North Ridge is not a real operation. The slice is small on purpose. The boundaries are the part that could grow.

## Run it

Python 3.11+ and Node 20+. From the repo root:

```bash
python scripts/dev.py
```

The first run creates `.venv`, installs dependencies, and installs the frontend. After that it only starts the two processes.

- Desk: http://127.0.0.1:5173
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

### Docker

Optional. The API is in a container, the desk is the Vite dev server, and Ollama on the host is `host.docker.internal`.

```bash
docker compose up --build
```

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

**SQLite, behind a repository.** One desk does not need a server. `TaskRepository` is the only module that speaks SQL. A Postgres implementation can offer the same methods without the routes changing. Writes take a lock. The file lives at `backend/data/pitboard.sqlite3` unless `DATABASE_PATH` is set.

**Site time, not laptop time.** The default zone is `Australia/Perth` (UTC+8, no daylight saving). A time from the form has no offset and is read as site wall time. The board formats due times in that zone, so a laptop in another country still shows the shift clock.

**An empty database is seeded once**, with due times relative to "now", so the first launch is a shift already in progress: an overdue chock, a 793F inspection, a permit still open. Tests turn seeding off.

**Filters run in the browser.** A single desk is a short list. A query parameter `?status=` exists for when this is more than one crew.

**No login.** The exercise does not need it. There is no user id on a task, so a later auth layer can wrap the API without a migration of the work itself.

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

Crew login, an audit trail of who accepted a draft, Postgres, and a push of accepted tasks into the site's maintenance system. I would not put procedures or permits into the prompt. Those belong in the system of record, not in a sentence the model completes.
