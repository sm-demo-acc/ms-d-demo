# Inbox Copilot – E-Mail-Klassifizierung für Operations-Teams

A self-hosted Streamlit prototype that classifies customer-service emails, routes
them to team queues, and drafts responses for low-risk categories — with a human
reviewing everything before anything is sent.

**Fully self-hosted:** the LLM is a local **llama.cpp server** (e.g.
Qwen2.5-3B-Instruct, GGUF) on a headless device — reached via an SSH port-forward
in development and a **Tailscale** tailnet in production. No data leaves your
network, no API keys, no per-request costs. The app uses **synthetic data only** — no real mailbox,
no real PII. The UI is bilingual — German (Swiss spelling, default) and English,
switchable in the sidebar, with all UI strings centralized in [i18n.py](i18n.py);
code and docs are English.

## Architecture

```mermaid
flowchart LR
    A[Mailbox<br/>synthetic dataset] --> B[Fetch email]
    B --> C[PII masking<br/>regex: email, phone, IBAN, order no.]
    C --> D[llama.cpp server<br/>OpenAI-compatible API, JSON schema output]
    D --> E{Confidence ≥ threshold?}
    E -- yes --> F[Route to team queue]
    E -- no --> G[Unklassifiziert –<br/>manuelle Prüfung]
    F --> H{Category draft-allowed?}
    H -- Lieferstatus / Retoure --> I[Draft response<br/>in customer's language]
    H -- other --> J[No draft]
    I --> K[Human review<br/>nothing is auto-sent]
    G --> K
    J --> K
```

Key design decisions:

- **Structured output**: the llama.cpp server is called with the pydantic model's
  JSON schema as an OpenAI-style `response_format` (type `json_schema`), which it
  compiles into a GBNF grammar — generation is constrained to schema-valid JSON.
  Grammars enforce structure, not numeric ranges, so percent-style confidence
  values from small models are normalized in the pipeline. Invalid output is
  retried once with a repair instruction; a second failure falls back to
  `Sonstiges` with confidence 0 (i.e. manual review) and is logged.
- **Threshold gate**: predictions below the confidence threshold (default 0.75,
  adjustable in the sidebar) never reach a team queue and never get a draft.
- **Provider abstraction**: [llm.py](llm.py) hides the backend behind a tiny
  `LLMProvider` interface. Since llama.cpp speaks the OpenAI-compatible API, the
  same provider works against vLLM, LM Studio etc.; adding a hosted provider
  (Groq, Gemini, …) means implementing one method.
- **Deterministic language detection**: a small LLM primed with a German prompt
  misdetects the email language, so de/en/fr/it detection is done in code
  (stopword heuristic, 79/80 on the dataset) and injected into the prompt —
  which also guarantees drafts are written in the customer's language.
- **Two-layer PII masking**: regex for structured PII (email, phone, IBAN,
  order numbers) plus a best-effort LLM pass for names/addresses on the
  interactive classify page. Neither layer guarantees completeness — production
  would add dedicated NER (spaCy/Presidio).
- **AI drafting on demand**: topic + context in, short human-reviewed draft out —
  same disabled send button as everywhere else.
- **Graceful degradation**: if the LLM host is unreachable, the app falls back
  to a demo mode that replays pre-computed results, so the UI always works.

The UI is a home screen with four navigation cards (Classify, Inbox, Evaluation,
Capabilities & Limitations); each page has a back button. Access requires login.

## Deployment: one container, app + Tailscale together

The image runs **two processes in a single container**, supervised by
[start.sh](start.sh):

1. **`tailscaled` in userspace-networking mode** — joins the tailnet as device
   `inbox-copilot` without needing a TUN device or `NET_ADMIN` capability.
   Inbound tailnet connections to the app work natively; outbound connections to
   tailnet hosts go through the HTTP proxy tailscaled opens on `127.0.0.1:1055`,
   which also resolves MagicDNS names.
2. **Streamlit** on port 8501, with `HTTP_PROXY=http://127.0.0.1:1055` set so its
   LLM calls transparently traverse the tailnet.

```
┌────────────────── container ──────────────────┐        ┌── headless device ──┐
│  streamlit (app.py)                           │        │                     │
│      │  HTTP_PROXY                            │tailnet │  llama-server       │
│      ▼                                        │        │  (Qwen2.5 GGUF)     │
│  tailscaled ──── userspace proxy :1055 ───────┼────────┼─▶ :8080             │
│  (device: inbox-copilot)                      │        │                     │
└───────────────────────────────────────────────┘        └─────────────────────┘
```

> **Sidecar alternative:** the classic pattern is two containers — a `tailscale`
> sidecar owning the network namespace and the app container attached to it via
> `network_mode: service:tailscale`. That keeps the app image free of Tailscale
> binaries, at the cost of orchestrating two containers. This repo deliberately
> uses the single-container variant for operational simplicity.

### Setup

**On the LLM host** (once):

```bash
# llama.cpp server with an OpenAI-compatible API; bind beyond localhost so
# the tailnet can reach it:
llama-server -m Qwen2.5-3B-Instruct-Q4_K_M.gguf --host 0.0.0.0 --port 8080
```

**On the machine running the container:**

```bash
cp .env.example .env         # then fill in:
#   TS_AUTHKEY    — reusable auth key from the Tailscale admin console
#   LLM_BASE_URL  — e.g. http://my-headless-box:8080 (MagicDNS or 100.x.y.z)
#   LLM_MODEL     — e.g. Qwen2.5-3B-Instruct-Q4_K_M.gguf
docker compose up -d --build
```

The UI is then reachable from anywhere in the tailnet at
`http://inbox-copilot:8501` and from the Docker host at `http://localhost:8501`.
Tailscale state persists in a named volume, so the container keeps its tailnet
identity across restarts (after the first join, `TS_AUTHKEY` is no longer needed).

Environment variables:

| Variable | Default | Purpose |
|---|---|---|
| `TS_AUTHKEY` | – | Tailscale auth key (first start only) |
| `TS_HOSTNAME` | `inbox-copilot` | Device name on the tailnet |
| `LLM_BASE_URL` | `http://localhost:8080` | llama.cpp endpoint (OpenAI-compatible) |
| `LLM_MODEL` | `Qwen2.5-3B-Instruct-Q4_K_M.gguf` | Model name (informational for llama.cpp) |

Without `TS_AUTHKEY`, the container starts Streamlit anyway (useful for local
testing) — the LLM server must then be reachable directly at `LLM_BASE_URL`
(from inside a container, your machine's port-forward is
`http://host.docker.internal:8080`, not `localhost`).

## Local development (no Docker)

```bash
pip install -r requirements.txt
# e.g. with an SSH port-forward of the headless box:
#   ssh -N -L 8080:localhost:8080 user@headless-box
export LLM_BASE_URL=http://localhost:8080
streamlit run app.py
```

If the machine is itself on the tailnet, no proxy is involved — the app reaches
the LLM host directly. Without any reachable LLM server, the app runs in demo mode.

## Categories & routing

| Category | Meaning | Routed to | Draft? |
|---|---|---|---|
| Retoure | Returns / exchanges | Team Retouren & Umtausch | ✔ |
| Lieferstatus | Where is my order | Team Versand & Tracking | ✔ |
| Reklamation | Complaints (damaged/wrong item) | Team Kundenzufriedenheit | ✘ |
| Rechnungsfrage | Invoice / payment questions | Team Finanzen & Billing | ✘ |
| Produktanfrage | Pre-sales product questions | Team Sales Support | ✘ |
| Sonstiges | Spam, applications, misc. | Team Office Management | ✘ |
| *below threshold* | — | Unklassifiziert – manuelle Prüfung | ✘ |

Drafts are limited to the two high-volume, low-risk categories, written in the
customer's language, use masked placeholders (`[Bestellnummer]` / `[order number]`),
and always end with a human-review note. The send button in the UI is permanently
disabled by design.

## Dataset & evaluation

[data/synthetic_emails.json](data/synthetic_emails.json) contains 80 synthetic,
ground-truth-labeled emails (~60% German, ~40% English, one French and one Italian),
with realistic fake PII and ~15% deliberately hard cases (mixed intents, vague
one-liners, angry tone, missing order numbers).

The evaluation tab computes — manually in [evaluation.py](evaluation.py), no sklearn —
overall accuracy, per-category precision/recall/F1, and a confusion matrix.
Predictions below the threshold count as «Unklassifiziert», so moving the slider
shows the coverage-vs-error-rate trade-off live. The metric functions are verified
against a small hand-computed example.

[data/cached_results.json](data/cached_results.json) holds pre-computed
classifications so demo mode and the evaluation tab work offline. Regenerate it
against your llama.cpp server with:

```bash
LLM_BASE_URL=http://localhost:8080 python generate_cache.py   # resumable
```

This matters after switching models: the evaluation tab then reflects what *your*
model actually does, not canned numbers.

## Known limitations

- **Regex PII masking only** — names are not masked; production would use NER
  (spaCy or Microsoft Presidio).
- **Confidence values are model self-reports**, not calibrated probabilities —
  and small local models (Qwen2.5 3B) self-report less reliably than larger ones
  (percent-style values are normalized, but calibration remains poor).
- **No learning loop** — agent corrections don't flow back into the system.
- **Synthetic data** — real-world accuracy must be established in shadow mode.
- Classification quality depends on the local model; check the evaluation tab and
  consider a larger GGUF (e.g. Qwen2.5-7B/14B-Instruct) if the host has the memory.

## Path to production

1. Mailbox integration via Microsoft Graph API or IMAP (read-only at first).
2. **Shadow mode for 1–2 weeks**: classify alongside the team without routing;
   compare suggestions against actual triage.
3. Named owner in the ops team + runbook (outage, misclassification, model drift).
4. IT/security sign-off: data flows stay on-tailnet, Swiss DSG / GDPR, ACLs for
   the tailnet (who may reach the app and the Ollama host).
5. Monitoring: volume, confidence distribution, weekly correction rate, drift alerts.
6. Gradual rollout of routing, category by category; drafts last.

## Security notes

- **Login gate**: the app requires a username/password before rendering anything.
  Credentials live in `.streamlit/secrets.toml` (local) or `.env` (Docker) as
  `APP_USERNAME` / `APP_PASSWORD_SALT` / `APP_PASSWORD_HASH` — only a salted
  PBKDF2-HMAC-SHA256 hash (600k iterations) is stored, never the password.
  Rotate with `python auth.py`. Failed attempts are delayed 1 s. This is a
  single-user prototype gate; production would use the company IdP (SSO/OIDC).
- No LLM API keys exist in this setup; the other secret is `TS_AUTHKEY`, read from
  `.env` (gitignored, dockerignored) and only needed for the first tailnet join.
- Use Tailscale ACLs to restrict which tailnet devices may reach the app (:8501)
  and the llama.cpp host (:8080).
- Emails are PII-masked before leaving the app process — even though the LLM is
  self-hosted, this keeps the trust boundary explicit.

## Project structure

```
├── app.py                  # Streamlit UI (login gate, 4 tabs + sidebar)
├── auth.py                 # PBKDF2 login check + CLI to generate credentials
├── i18n.py                 # UI translations (German default / English)
├── classifier.py           # prompt building, LLM call, validation, retry, threshold gate
├── llm.py                  # provider abstraction (llama.cpp / OpenAI-compatible)
├── pii.py                  # regex-based PII masking
├── evaluation.py           # accuracy / precision / recall / F1 / confusion matrix
├── config.py               # categories, routing table, thresholds, LLM config
├── generate_cache.py       # CLI to (re)build cached_results.json via the LLM server
├── start.sh                # container entrypoint: tailscaled + streamlit
├── Dockerfile              # single image: app + Tailscale (userspace mode)
├── docker-compose.yml      # one service, tailnet state in a volume
├── .env.example            # TS_AUTHKEY / LLM_BASE_URL / LLM_MODEL
├── data/
│   ├── synthetic_emails.json
│   └── cached_results.json
└── requirements.txt
```
