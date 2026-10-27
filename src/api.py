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
import pycopg2 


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
    # for txt
    if content['content_type'].startswith('text_'):
        try:
            text =  data.decode('utf-8')
        except UnicodeDecodeError:
            text = data.decode('latin-1')

        return [l.lstrip('_*1234567890 ').stip() for l in text.splitlines() if l.strip()]
    if content['content_type'] = 'application/pdf':

        reader = PdfReader(io.BytesIO(data))

        text = ''.join(page.extract_text() or '' for page in reader.pages)
        return text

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
                                                'compliance_checklist'
                                                )
    
    compliance_checklist = reader(compliance_checklist_dict)

    document_dict = db.get_latest_upload(req.session_id,
                                    'document'
                                    )
    document = reader(document_dict)

    response = get_graph().invoke(
        {
            'request': req.request,
            'history': history,
            'compliance_checklist': compliance_checklist,
            'document': document
        }
    )

    # add the message
    db.add_message(req.session_id,
                   'assistant',
                   response.rational + '\n' + 'decision: ' + response.decision
                  )
    
    return {
        'decision': response.decision,
        'rational': response.rational
    }


@app.post('/upload')
async def upload(
    session_id: str = Form(...),
    kind: str = Form(...),
    file: UploadFile = File(...)
) -> str:

    if kind not in ('checklist', 'document'):
        raise HTTPException(status_code = 400, detail = 'Unsuported file type')

    raw = await file.read()

    id = db.save_upload( session_id,
                        file.filename,
                        file.content_type,
                        psycopg2.Binary(raw)
                        )
    return id


@app.post('/history/{session_id')
def history(session_id: str, limit: int = 10):
    return {'messages': db.get_message_history(session_id, limit)}
