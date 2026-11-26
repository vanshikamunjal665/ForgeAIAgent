---
title: ForgeAI Agent Factory
emoji: 🛠️
colorFrom: indigo
colorTo: blue
sdk: static
app_file: index.html
short_description: Explore grounded agent factory artifacts from real demo runs
---

# ForgeAI — the agent that builds agents (Ollama-only, v2)

ForgeAI takes a one-paragraph brief plus a folder of documents and produces a **working, tested agent** with evidence:

1. intake interviewer (≤5 questions, unattended or interactive),
2. groundability guard (unsupported asks become explicit refusals),
3. declarative agent definition (system prompt, retrieval config, tool allowlist, output contract),
4. ≥20 generated, source-validated eval cases (answerable / refusal / ambiguity / cross-document),
5. deterministic checks + bias-mitigated local LLM-as-judge,
6. failure classifier and targeted patches (max 3 iterations, every change logged),
7. honest report with the cases that still fail,
8. generic chat runner that loads **any** generated definition,
9. two complete demos with committed run artifacts (`demos/`).

Everything runs on a local Ollama model. No API keys, no cloud fallback, no silent substitution.

## Requirements

- Python 3.10+ with `pydantic`, `pydantic-settings`, `requests`, `scikit-learn`, `numpy`, `pypdf`, `python-docx`, `pandas`, `pytest` (see `requirements.txt`).
- Ollama running locally with `qwen3.5:4b`:

```powershell
ollama pull qwen3.5:4b
python -m forgeai.cli check
```

Override the model or endpoint with environment variables (`FORGEAI_MODEL`, `FORGEAI_BASE_URL`) or a `.env` copied from `.env.example`.

## Web UI and hosting

Three interfaces share the same engine boundary in `api/services.py` when the API is running:

| Path | Interface |
| --- | --- |
| `/` | React marketing site and full application workspace |
| `/gradio` | Gradio factory + chat runner add-on |
| `/api/docs` | FastAPI contract reference |

The Hugging Face Space is **static** because free CPU-basic Docker/Gradio Spaces require a paid plan. Static Spaces with a build step also require credits, so the prebuilt frontend is committed at the repository root via `scripts/publish_static_space.py`. It bundles the two committed demo runs through `scripts/build_static_data.py`. Every score, case, citation and artifact shown there comes from real persisted runs. Factory and chat buttons are disabled; the banner in the UI states that Ollama is not hosted on the static Space.

Refresh the static Space files with:

```powershell
python scripts/build_static_data.py
cd frontend; npm run build:static; cd ..
python scripts/publish_static_space.py
```

For the full engine, run the app locally or self-host the included single-container image. The `Dockerfile` builds the React app, installs the Python dependencies and Gradio, starts Ollama, pulls `FORGEAI_MODEL`, and serves everything on port `7860`.

```powershell
docker build -t forgeai-space .
docker run --rm -p 7860:7860 -v forgeai_models:/app/.ollama/models forgeai-space
```

Open `http://localhost:7860`. The first boot pulls the 3.3 GB `qwen3.5:4b` model; attaching persistent storage at `/data` keeps both the model and generated run artifacts across restarts. No API keys are used.

## Quickstart

From this directory:

```powershell
# 1. Run the factory unattended on an unseen brief and folder
python -m forgeai.cli run `
  --brief "I need an assistant that answers HR policy questions for shore staff" `
  --documents (Get-ChildItem demos\hr_policy\docs\*.md).FullName

# 2. Inspect the evidence
python -m forgeai.cli show --run <run_id>
Get-Content runs\<run_id>\final_report.md

# 3. Chat with the generated agent (loads agent_definition.json, not hard-coded rules)
python -m forgeai.cli chat --run <run_id> --question "How much leave do shore staff accrue per month?"
python -m forgeai.cli chat --run <run_id>   # interactive

# 4. Clarifying questions interactively (max 5) and then generate
python -m forgeai.cli run --brief-file brief.txt --documents docs\* --interactive
```

## Stage flow and artifacts

```
run/
  manifest.json                 model, status, token/usage stats, honesty notes
  input/brief.json              brief + clarification answers
  input/requirements.json       scope/audience/tone/must-answer/must-refuse/gaps
  groundability.json            evidence matrix + unsupported topics
  agent_definition.json         system prompt, retrieval config, tools, output contract
  tool_registry.json            selected tools and justification
  generated_evals.json          >=20 cases + generation summary
  extraction/documents.json     document inventory with hashes
  extraction/chunks.json        provenance-preserving chunks
  extraction/document_paths.json
  initial_scorecard.json        per-case scores before repair
  iteration_logs/iteration_N.json  classified failures, targeted changes, before/after
  final_scorecard.json
  scorecards/all.json
  final_report.md               including "What still fails"
  llm_calls.jsonl               every local model call with tokens/latency
```

Generation/judge/critic prompts are committed under `forgeai/prompts/` and are loaded with strict placeholder substitution (a missing template fails loudly).

## Design decisions that matter

- **One model, no fallback.** `qwen3.5:4b` is a thinking model; every call sets `think: false` so short JSON replies are not consumed by internal reasoning. Structured output uses Ollama JSON-schema mode and is validated with Pydantic with retries. `qwen3.8:27b` was tested on this machine and timed out even on a 20-token call, so it is deliberately not used; there is no cloud fallback.
- **Domain-neutral runtime.** The chat runner uses only `definition.system_prompt` and `definition.retrieval_config`. There are no hard-coded HR/procurement rules and no regex personas.
- **Groundability gates truth, not execution.** Unsupported topics are recorded in requirements and converted to must-refuse boundaries. The generated system prompt tells the agent to use the exact refusal phrase instead of guessing.
- **Only needed tools.** The registry contains `csv_lookup`, `calculator`, `current_date` and `http_get` (open-meteo). Selection requires explicit brief signals and a CSV document for `csv_lookup`; the generator may drop tools but can never add unauthorised ones.
- **Bias controls.** Deterministic checks (refusal boundary, citation validity, short-fact coverage, word budget) carry 65% of the score; the LLM judge carries 35%. The judge never sees agent/model/iteration, scores criteria in two reversed orders, is told explicitly not to reward length, and reports deterministic and LLM scores separately. The report states the residual self-preference caveat.
- **Targeted repair, not regeneration.** Cases that fail *or* remain below the 0.85 quality target are classified deterministic-first (`RETRIEVAL_MISS`, `PROMPT_DEFECT`, `HALLUCINATION`, `WRONG_REFUSAL`, `CONTRACT_VIOLATION`, `UNKNOWN`). Patches adjust `top_k`/threshold or append narrow prompt rules tied to specific case ids; each iteration is snapshotted and reverted if the score does not improve. Hard cap: 3 iterations. A run with no such cases legitimately records zero iterations.

## Demos

| Demo | Brief | Documents | Run artifact |
|---|---|---|---|
| HR policy | Shore-staff HR policy assistant | 3 synthetic policy markdown files | `demos/hr_policy/run/` |
| Ship spares | Procurement assistant with catalogue CSV + supplier docs | 1 CSV + 2 synthetic markdown files | `demos/ship_spares/run/` |

Synthetic document generation prompts are committed as `demos/*/synthesis_prompt.md`. Full scores and remaining failures are in each run's `final_report.md`; no demo claims a fabricated 100%.

## Tests and artifact verification

```powershell
python -m pytest
python scripts/verify_artifacts.py
```

Tests are fully offline (stub LLM) and cover ingestion/retrieval, tool selection and execution, eval validation and repair, deterministic judging, failure classification, full-pipeline wiring, all prompt templates and honest reporting. `verify_artifacts.py` checks the committed demo runs for required files, ≥20 grounded eval cases, bounded iteration logs and the honesty sections of the report.
