# Mandatory requirement → implementation → evidence

| # | Requirement | Implementation | Committed evidence |
|---|---|---|---|
| 1 | Intake interviewer, ≤5 questions | `forgeai/intake.py`, `prompts/intake_*.txt`; `Settings.forgeai_max_questions` capped at 5 | `input/requirements.json` (`clarification_questions`, `assumptions`, `gaps`) |
| 2 | Groundability guard | `forgeai/groundability.py` — TF-IDF evidence matrix + model only for borderline topics; unsupported topics become refusal boundaries | `groundability.json`, `input/requirements.json` |
| 3 | Agent generator | `forgeai/generator.py`, `prompts/agent_*.txt` — declarative `AgentDefinition`, retrieval config, tool allowlist, output contract | `agent_definition.json`, `tool_registry.json` |
| 4 | Auto eval generator, ≥20 cases | `forgeai/evalgen.py`, `prompts/evalgen_*.txt` — quotas + schema validation + corpus-checked repair/fallback | `generated_evals.json` (`generation_summary`) |
| 5 | Bias-defended judge | `forgeai/judge.py`, `prompts/judge_*.txt` — 65% deterministic / 35% LLM, reversed criteria order, no agent identity, length not rewarded, separate scores | `initial_scorecard.json`, `final_scorecard.json`, `final_report.md` §6 |
| 6 | Critic-optimizer ≤3 iterations | `forgeai/critic.py`, `prompts/critic_*.txt` — deterministic-first classification, case-targeted patches, snapshot/revert, hard cap 3 | `iteration_logs/iteration_N.json`, `final_report.md` §8 |
| 7 | Honest reporting | `forgeai/report.py` — remaining failures table, provider stats, deployment-readiness verdict, residual self-preference caveat | `final_report.md` §9–10 |
| 8 | Generic chat runner | `forgeai/runner.py` + `forgeai/cli.py chat` — loads any `agent_definition.json`; no domain regex/persona in code | `tests/test_core.py::test_runner_uses_generated_prompt_only`, CLI |
| 9 | Two complete demos | `demos/hr_policy/`, `demos/ship_spares/` | briefs, synthetic source docs, synthesis prompts, full `run/` artifacts, console logs |
| — | Tool registry of 3–4 tools | `forgeai/tools.py` — `csv_lookup`, `calculator`, `current_date`, `http_get`; explicit brief signals required; AST-safe arithmetic, mapped CSV paths, fixed weather URL | `tool_registry.json`, `tests/test_core.py::test_tool_selection_only_when_needed` |
| — | Local-only Ollama | `forgeai/llm.py` — single endpoint, `think: false`, JSON-schema mode, retries, token/latency log | `manifest.json`, `llm_calls.jsonl`, `README.md` |

Run `python scripts/verify_artifacts.py` to check the two demo runs mechanically.
