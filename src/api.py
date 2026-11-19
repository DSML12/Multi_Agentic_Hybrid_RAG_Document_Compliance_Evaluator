"""api.py
"""

from __future__ import annotations
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from src.graph import get_graph
from functools import lru_cache
from src.postgre import db
from dotenv import load_dotenv
from pydantic import BaseModel
import io
from pypdf import PdfReader
import psycopg2


# get app
app = FastAPI(title = 'RAG_Document_Compliance')

@lru_cache
def graph_ched():
    return get_graph()


# Define incoming chat request
class ChatRequest(BaseModel):
    session_id: str
    request: str

# checklist and document readers
def reader(content: dict) -> str:
    data = bytes(content['data'])
    # for pdf
    if content['content_type'] == 'application/pdf':
        reader = PdfReader(io.BytesIO(data))
        return '\n'.join(page.extract_text() or '' for page in reader.pages)

    # for txt / md
    try:
        return data.decode('utf-8')
    except UnicodeDecodeError:
        return data.decode('latin-1')


def checklist_reader(content: dict) -> list[str]:
    text = reader(content)
    return [l.lstrip('-*0123456789. ').strip() for l in text.splitlines() if l.strip()]

# end points
@app.post('/chat')
def chat(req: ChatRequest):
    # add the user message
    db.add_message(req.session_id,
                   'user',
                   req.request
                   )

    # get last 10 history messages
    history = db.get_message_history(req.session_id,
                                    limit = 10
                                    )
    
    # get checklist and document
    compliance_checklist_dict = db.get_latest_upload(req.session_id,
                                                'checklist'
                                                )
    document_dict = db.get_latest_upload(req.session_id,
                                    'document'
                                    )
    if not compliance_checklist_dict or not document_dict:
        raise HTTPException(status_code = 400, detail = 'Upload a checklist and a document first')

    compliance_checklist = checklist_reader(compliance_checklist_dict)
    document = reader(document_dict)

    response = graph_ched().invoke(
        {
            'request': req.request,
            'history': history,
            'compliance_checklist': compliance_checklist,
            'document': document,
            'revision_count': 0
        }
    )

    # add the message
    db.add_message(req.session_id,
                   'assistant',
                   response['rational'] + '\n' + 'decision: ' + response['decision']
                  )
    
    return {
        'decision': response['decision'],
        'rational': response['rational']
    }


@app.post('/upload')
async def upload(
    session_id: str = Form(...),
    kind: str = Form(...),
    file: UploadFile = File(...)
) -> int:

    if kind not in ('checklist', 'document'):
        raise HTTPException(status_code = 400, detail = 'Unsuported file type')

    raw = await file.read()

    try:
        id = db.save_upload( session_id,
                            file.filename,
                            kind,
                            file.content_type or 'application/octet-stream',
                            psycopg2.Binary(raw)
                            )
    except psycopg2.Error as e:
        raise HTTPException(status_code = 503, detail = f'Database error: {e}')
    return id


@app.get('/history/{session_id}')
def history(session_id: str, limit: int = 10):
    return {'messages': db.get_message_history(session_id, limit)}
