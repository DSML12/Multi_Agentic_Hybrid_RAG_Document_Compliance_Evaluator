# app.py
import mimetypes
import os
from datetime import datetime

import gradio as gr
import requests

API_URL = os.getenv("API_URL", "http://localhost:8000")

DECISION_ICONS = {"approve": "🟢", "flag": "🔴"}

CSS = """
.gradio-container { max-width: 1100px !important; margin: 0 auto; }
#header h1 { margin-bottom: 0; }
#header p { color: var(--body-text-color-subdued); margin-top: .25rem; }
"""


def new_session_id() -> str:
    return f"session-{datetime.now().strftime('%Y%m%d-%H%M%S')}"


def upload(kind: str, path: str | None, session_id: str, uploaded: dict):
    if not path:
        uploaded = {**uploaded, kind: None}
        return uploaded, status_md(uploaded)

    filename = os.path.basename(path)
    content_type = mimetypes.guess_type(filename)[0] or "application/octet-stream"
    try:
        with open(path, "rb") as f:
            r = requests.post(
                f"{API_URL}/upload",
                data={"session_id": session_id, "kind": kind},
                files={"file": (filename, f, content_type)},
                timeout=60,
            )
    except requests.RequestException as e:
        raise gr.Error(f"API unreachable: {e}")
    if not r.ok:
        raise gr.Error(f"Upload failed: {r.status_code} {r.text}")

    gr.Info(f"Uploaded {filename}")
    uploaded = {**uploaded, kind: filename}
    return uploaded, status_md(uploaded)


def status_md(uploaded: dict) -> str:
    lines = []
    for kind in ("checklist", "document"):
        name = uploaded.get(kind)
        mark = f"✓ `{name}`" if name else "*Not uploaded*"
        lines.append(f"**{kind.title()}:** {mark}")
    return "  \n".join(lines)


def evaluate(message: str, history: list, session_id: str, uploaded: dict):
    message = message.strip()
    if not message:
        return "", history
    if not (uploaded.get("checklist") and uploaded.get("document")):
        raise gr.Error("Upload both a checklist and a document first.")

    try:
        r = requests.post(
            f"{API_URL}/chat",
            json={"session_id": session_id, "request": message},
            timeout=300,
        )
    except requests.RequestException as e:
        raise gr.Error(f"API unreachable: {e}")
    if not r.ok:
        raise gr.Error(f"Request failed: {r.status_code} {r.text}")

    data = r.json()
    decision = data.get("decision", "") or "—"
    icon = DECISION_ICONS.get(decision.lower(), "⚪")
    reply = f"### {icon} {decision.upper()}\n\n{data.get('rational', '')}"

    history = history + [
        {"role": "user", "content": message},
        {"role": "assistant", "content": reply},
    ]
    return "", history


def reset_session():
    uploaded = {"checklist": None, "document": None}
    return new_session_id(), None, None, uploaded, status_md(uploaded), []


THEME = gr.themes.Soft(primary_hue="slate", font=gr.themes.GoogleFont("Inter"))

with gr.Blocks(title="Document Compliance Evaluator") as demo:
    uploaded = gr.State({"checklist": None, "document": None})

    gr.Markdown(
        "# Document Compliance Evaluator\n"
        "Upload a checklist and a document, then request an evaluation.",
        elem_id="header",
    )

    with gr.Row(equal_height=False):
        with gr.Column(scale=1, min_width=280):
            session_id = gr.Textbox(
                label="Session ID",
                value=new_session_id,
                info="Scopes uploads and evaluations.",
            )
            checklist_file = gr.File(
                label="Checklist (.txt, .md) — one requirement per line",
                file_types=[".txt", ".md"],
                type="filepath",
            )
            document_file = gr.File(
                label="Document (.pdf, .txt, .md)",
                file_types=[".pdf", ".txt", ".md"],
                type="filepath",
            )
            status = gr.Markdown(status_md({}))
            new_session = gr.Button("New session", variant="secondary")

        with gr.Column(scale=2):
            chatbot = gr.Chatbot(
                label="Evaluation results",
                height=520,
                buttons=["copy"],
                placeholder="Evaluation results will appear here.",
            )
            with gr.Row():
                msg = gr.Textbox(
                    placeholder="Describe what to evaluate, or emphasise specific checklist items...",
                    show_label=False,
                    scale=5,
                    autofocus=True,
                )
                send = gr.Button("Evaluate", variant="primary", scale=1, min_width=120)

    checklist_file.change(
        lambda p, s, u: upload("checklist", p, s, u),
        [checklist_file, session_id, uploaded], [uploaded, status],
    )
    document_file.change(
        lambda p, s, u: upload("document", p, s, u),
        [document_file, session_id, uploaded], [uploaded, status],
    )

    for trigger in (msg.submit, send.click):
        trigger(evaluate, [msg, chatbot, session_id, uploaded], [msg, chatbot])

    new_session.click(
        reset_session, None,
        [session_id, checklist_file, document_file, uploaded, status, chatbot],
    )


if __name__ == "__main__":
    demo.launch(
        server_name=os.getenv("GRADIO_SERVER_NAME", "0.0.0.0"),
        server_port=int(os.getenv("GRADIO_SERVER_PORT", "8501")),
        theme=THEME,
        css=CSS,
    )
