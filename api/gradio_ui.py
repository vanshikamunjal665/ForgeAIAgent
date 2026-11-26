"""Optional Gradio add-on backed by the real ForgeAI service boundary.

The React app remains the primary UI. This module provides the lighter
Streamlit/Gradio-style factory + chat runner requested as a deployment add-on.
It never reimplements engine logic: every action delegates to ``api.services``.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import gradio as gr


def _pretty(payload: object) -> str:
    return json.dumps(payload, indent=2, ensure_ascii=False, default=str)


def _answers(raw: str | None) -> dict[str, str]:
    if not raw or not raw.strip():
        return {}
    payload: Any = json.loads(raw)
    if not isinstance(payload, dict):
        raise TypeError("Answers must be a JSON object")
    return {str(key): str(value) for key, value in payload.items()}


def _paths(files: list[str] | None) -> list[Path]:
    return [Path(name) for name in files or [] if name]


def analyse(brief: str, project_name: str, files: list[str] | None, answers_raw: str) -> tuple[str, dict[str, Any], str]:
    from . import services

    try:
        payload = services.create_preview(
            brief, _paths(files), _answers(answers_raw), project_name.strip() or None
        )
    except Exception as exc:  # noqa: BLE001 - preview failures are shown, never hidden
        return "", {"error": str(exc)}, f"Preview failed: {exc}"
    status = (
        f"Preview ready · {len(payload.get('questions') or [])} question(s) · "
        f"groundability {payload.get('groundability', {}).get('status', 'unknown')}"
    )
    return str(payload["preview_id"]), payload, status


def start_run(preview_id: str, answers_raw: str) -> tuple[str, str]:
    from . import services

    try:
        job_id = services.start_run(preview_id.strip(), _answers(answers_raw))
    except Exception as exc:  # noqa: BLE001 - run failures are shown in the UI
        return "", f"Run could not start: {exc}"
    return job_id, "Real factory job queued. Use Refresh job for engine events."


def refresh_job(job_id: str) -> dict[str, Any]:
    from . import services

    try:
        return services.job_status(job_id.strip())
    except Exception as exc:  # noqa: BLE001 - job lookup failures are shown in the UI
        return {"error": str(exc)}


def refresh_runs() -> Any:
    from . import services

    try:
        run_ids = [item["run_id"] for item in services.list_runs() if item.get("run_id")]
    except Exception:  # noqa: BLE001 - an empty run list is honest when lookup fails
        run_ids = []
    return gr.update(choices=run_ids, value=run_ids[0] if run_ids else None)


def ask(run_id: str, question: str) -> tuple[str, str, str, str, str]:
    from . import services

    try:
        payload = services.chat(run_id.strip(), question.strip())
    except Exception as exc:  # noqa: BLE001 - runner failures are shown in the UI
        return f"Runner unavailable: {exc}", "", "", "", "{}"
    citations = ", ".join(payload.get("citations") or [])
    return (
        str(payload.get("answer", "")),
        citations,
        str(payload.get("refused", False)),
        _pretty(payload.get("tool_results") or {}),
        _pretty(payload),
    )


def build_demo() -> gr.Blocks:
    """Build the two-tab Gradio application."""
    with gr.Blocks(title="ForgeAI Factory + Chat Runner") as demo:
        gr.Markdown(
            "# ForgeAI\n"
            "A thin UI over the same engine used by the React app. "
            "No scores, answers, citations or progress are simulated."
        )

        with gr.Tabs():
            with gr.Tab("Factory"):
                brief = gr.Textbox(label="Agent brief", lines=4)
                project_name = gr.Textbox(label="Project name (optional)")
                files = gr.File(label="Policy documents", file_count="multiple", file_types=[".pdf", ".docx", ".csv", ".txt", ".md"])
                answers = gr.Textbox(label="Answers (JSON object)", value="{}", lines=3)
                analyse_button = gr.Button("1. Analyse with real intake + groundability", variant="primary")
                preview_id = gr.Textbox(label="Preview ID")
                preview_json = gr.JSON(label="Real preview output")
                preview_status = gr.Textbox(label="Status", interactive=False)
                analyse_button.click(
                    analyse,
                    inputs=[brief, project_name, files, answers],
                    outputs=[preview_id, preview_json, preview_status],
                )

                run_answers = gr.Textbox(label="Answers for the run (JSON object)", value="{}", lines=3)
                run_button = gr.Button("2. Start the real factory run", variant="primary")
                job_id = gr.Textbox(label="Job ID")
                run_status = gr.Textbox(label="Status", interactive=False)
                run_button.click(start_run, inputs=[preview_id, run_answers], outputs=[job_id, run_status])

                refresh_button = gr.Button("3. Refresh job events")
                job_json = gr.JSON(label="Engine job state")
                refresh_button.click(refresh_job, inputs=[job_id], outputs=[job_json])

            with gr.Tab("Chat runner"):
                run_choice = gr.Dropdown(label="Persisted runs", choices=[], allow_custom_value=True)
                refresh_runs_button = gr.Button("Refresh runs")
                refresh_runs_button.click(refresh_runs, outputs=[run_choice])

                question = gr.Textbox(label="Question", lines=3)
                ask_button = gr.Button("Ask the generated agent", variant="primary")
                answer = gr.Textbox(label="Answer", lines=8, interactive=False)
                citations = gr.Textbox(label="Citations", interactive=False)
                refused = gr.Textbox(label="Refused", interactive=False)
                tool_results = gr.Textbox(label="Tool results", lines=4, interactive=False)
                raw_response = gr.Textbox(label="Full runner response", lines=10, interactive=False)
                ask_button.click(
                    ask,
                    inputs=[run_choice, question],
                    outputs=[answer, citations, refused, tool_results, raw_response],
                )

    return demo
