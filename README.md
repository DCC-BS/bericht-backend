# Bericht Generator (Backend)

Bericht Generator Backend is the FastAPI service behind the report generator. It transcribes recorded complaints (Whisper), generates concise complaint titles (LLM) and emails the exported Word report. The frontend is available at [DCC-BS/bericht-frontend](https://github.com/DCC-BS/bericht-frontend).

[![Build status](https://img.shields.io/github/actions/workflow/status/DCC-BS/bericht-backend/main.yml?branch=main)](https://github.com/DCC-BS/bericht-backend/actions/workflows/main.yml?query=branch%3Amain)
[![Python 3.15](https://img.shields.io/badge/python-3.15-blue.svg)](https://www.python.org/downloads/)
[![Ruff](https://img.shields.io/endpoint?url=https://raw.githubusercontent.com/astral-sh/ruff/main/assets/badge/v2.json)](https://github.com/astral-sh/ruff)

---

<p align="center">
  <a href="https://dcc-bs.github.io/documentation/">DCC Documentation & Guidelines</a> | <a href="https://www.bs.ch/daten/databs/dcc">DCC Website</a>
</p>

---

## Features

- **Speech-to-Text**: Transcribes complaint recordings with a Whisper API
- **Title Generation**: Generates a concise title in the language of the complaint (pydantic-ai agent)
- **Email Export**: Sends the exported Word report via SMTP
- **Health Probes**: `/health/liveness`, `/health/readiness` (checks LLM and Whisper) and `/health/startup`
- **Structured Logging & Usage Tracking**: via [dcc-backend-common](https://github.com/DCC-BS/dcc-backend-common)

## Technology Stack

- **Framework**: [FastAPI](https://fastapi.tiangolo.com/)
- **LLM**: [pydantic-ai](https://ai.pydantic.dev/) agents via `dcc-backend-common` (OpenAI-compatible vLLM)
- **Dependency Injection**: [dependency-injector](https://python-dependency-injector.ets-labs.org/)
- **Toolchain**: [mise](https://mise.jdx.dev/) · [uv](https://docs.astral.sh/uv/) · [varlock](https://varlock.dev/) (env validation & secrets)
- **Code Quality**: [Ruff](https://docs.astral.sh/ruff/), [ty](https://github.com/astral-sh/ty), pre-commit, pytest

## API Endpoints

| Method | Path     | Description                                      |
| ------ | -------- | ------------------------------------------------ |
| POST   | `/stt`   | Transcribe an audio file (`audio_file`)          |
| POST   | `/title` | Generate a title for `{ "text": "..." }`         |
| POST   | `/send`  | Email a Word report (`to_email`, `subject`, `email_body`, `file`, `file_name`) |
| GET    | `/docs`  | Interactive API documentation (Swagger UI)       |

Requests may carry an `X-Client-Id` header; it is pseudonymized (HMAC) in the usage logs.

## Setup

### Prerequisites

- [mise](https://mise.jdx.dev/getting-started.html)
- Access to the `DCC-KI` vault in [Proton Pass](https://proton.me/pass) for dev secrets (`mise run pass-login`)

### Installation

```bash
mise trust && mise install
```

`mise install` installs the pinned toolchain (uv, varlock, pass-cli), creates the virtual environment (Python version from `requires-python`) and installs the pre-commit hooks.

### Environment Configuration

Environment variables are declared and validated with varlock in [`.env.schema`](.env.schema). Every variable has a sensible default for local development (`APP_MODE=dev`); dev secrets are pulled from Proton Pass ([`.env.dev.schema`](.env.dev.schema)). To override a value locally, create a `.env` file (git-ignored).

| Variable | Description |
| -------- | ----------- |
| `APP_MODE` | `dev`, `ci`, `build` or `prod` – controls validation and defaults |
| `CLIENT_URL` | Frontend URL (CORS origin) |
| `LLM_URL`, `LLM_HEALTH_CHECK_URL`, `LLM_MODEL`, `LLM_API_KEY` | OpenAI-compatible LLM API |
| `WHISPER_URL`, `WHISPER_HEALTH_CHECK_URL` | Whisper API |
| `SMTP_HOST`, `SMTP_PORT`, `MAIL_FROM` | Mail delivery |
| `HMAC_SECRET` | Pseudonymizes client ids in usage logs (`openssl rand 32 \| base64`) |
| `MAX_UPLOAD_SIZE_MB` | Upload limit for audio and attachments |

Check the current configuration with `mise run env-check`.

## Development

```bash
mise run docker:up   # start vLLM and faster-whisper (needs NVIDIA GPUs)
mise run dev         # FastAPI dev server with auto-reload on http://localhost:8000
```

The interactive documentation is available at `http://localhost:8000/docs`.

### Tasks

| Task | Description |
| ---- | ----------- |
| `mise run dev` | Dev server with auto-reload |
| `mise run run` | Production server (uvicorn) |
| `mise run check` | Lockfile check, format, lint (fix), type-check, `varlock scan` |
| `mise run test:unit` | Unit tests |
| `mise run ci` | All CI checks without modifying files |
| `mise run docker:up` / `docker:down` / `docker:logs` | Manage the LLM and Whisper containers |

Run `mise tasks` for the full list.

## Docker Deployment

The Dockerfile builds on the shared [`dcc-docker-images/mise`](https://github.com/DCC-BS/dcc-docker-images) base image and ships a minimal runtime (Python + varlock) as a non-root user. varlock validates the environment on start-up (`APP_MODE=prod`).

```bash
docker build -t bericht-backend .
docker run -p 8000:8000 \
  -e PORT=8000 \
  -e CLIENT_URL=https://bericht.example.ch \
  -e LLM_URL=http://llm:8000/v1 -e LLM_HEALTH_CHECK_URL=http://llm:8000/health \
  -e LLM_MODEL=Gemma/Gemma-4-31B -e LLM_API_KEY=... \
  -e WHISPER_URL=http://whisper:50001/v1 -e WHISPER_HEALTH_CHECK_URL=http://whisper:50001/readyz \
  -e HMAC_SECRET=... \
  bericht-backend
```

Images are published to GHCR via the `Build and Publish Docker Image` workflow.

## Project Architecture

```
src/bericht_backend/
├── app.py            # FastAPI application factory
├── container.py      # Dependency injection container
├── agents/           # pydantic-ai agents (title generation)
├── models/           # Pydantic request/response models
├── routes/           # API routers (stt, title, send)
├── services/         # Whisper client, mail delivery
└── utils/            # App configuration
tests/                # pytest unit tests
```

## License

[MIT](LICENSE) © Data Competence Center Basel-Stadt

---

<a href="https://www.bs.ch/schwerpunkte/daten/databs/schwerpunkte/datenwissenschaften-und-ki"><img src="https://github.com/DCC-BS/.github/blob/main/_imgs/databs_log.png?raw=true" alt="DCC Logo" width="200" /></a>

**Datenwissenschaften und KI**
Developed with ❤️ by DCC - Data Competence Center
