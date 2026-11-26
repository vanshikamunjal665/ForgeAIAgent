# ForgeAI — Live Demo Script (3½ minutes)

Use this for the **local full app**. If you are presenting the public Hugging Face Space, read the short note at the bottom.

## Before you start

1. Start the app and open `http://localhost:7860`.
2. Keep these pages ready in order: **Overview → Demos → Evaluation → Runs → Artifacts → Playground → Configuration**.
3. A full factory run takes longer than four minutes, so we walk through a real saved run and then ask one live question in the playground.
4. Say this once at the start: *Every number and file I show comes from a saved run. Nothing is invented.*

## Script

| Time | Show / do | Say |
| --- | --- | --- |
| **0:00–0:25** | Landing page, then click **Launch Factory**. | "ForgeAI takes one short brief and a folder of documents, then builds a tested AI agent. It runs on a local Ollama model, `qwen3.5:4b`. There are no API keys and no cloud fallback." |
| **0:25–0:55** | **Overview** page. Point at the run list and the score cards. | "This is the workspace. It reads its numbers from saved runs, not from sample data. I will use the HR policy demo, and I will also show the ship spares demo so you can see it is not tied to one topic." |
| **0:55–1:35** | **Guided demo** → choose **HR Policy Assistant**. Walk the six steps: Brief, Evidence, Agent, Evaluation, Optimization, Playground. | "Here is the whole pipeline in one view. The brief is plain English. Intake pulls out what the agent must answer and what it must refuse. The evidence check marks each topic as supported or unsupported. The agent definition holds the prompt, retrieval settings and only the tools it needs." |
| **1:35–2:10** | **Evaluation** page. Select the HR run. Show final score **0.862**, **18 / 20** passed cases, and the deterministic vs LLM score. Expand one failed case. | "Evaluation uses 20 real cases. The score is split: deterministic checks carry most of it, and a local judge carries the rest. We keep both numbers visible. Failed cases stay here too, and the report says what still fails — no fake 100 percent." |
| **2:10–2:40** | **Run history**, then **Artifact explorer**. Open `agent_definition.json` or `final_report.md`. | "Every stage writes a file. That means I can open the exact prompt, the source chunks, each iteration log and the final report. The chat runner loads this saved definition. There is no hard-coded HR or procurement logic." |
| **2:40–3:10** | **Playground**. Select the HR run. Ask: *"What is the probation period for new shore staff?"* Wait for the real answer. | "This is the live runner. It retrieves cited chunks and answers only from them. The refusal boundaries are listed on the page, so requests like personal payroll calculations are declined instead of guessed." |
| **3:10–3:30** | **Configuration** page, then return to Overview to finish. | "Configuration is explicit: local Ollama, the target model, score target and iteration limits. So the short version is: a brief goes in, evidence is checked, a tested agent comes out, and every claim can be traced back to a file. That is ForgeAI." |

## If you present the public Space

Open `https://vanshikamunjal2005-forgeai.static.hf.space/index.html#/app`.

Use the same order, but **skip the live chat question**. Replace that line with:

> "This host is static, so the factory and chat buttons are disabled on purpose. The scores and files are still real, committed artifacts from the two demo runs."

## Remember

- Do not call it a 100 percent system; the reports show remaining failures.
- Do not say it uses a cloud model; it is local Ollama only.
- If a live answer is slow, wait for it. Never read out an invented response.
