""" rag_query_generator.py
"""
from __future__ import annotations
from src.state import RAGDocumentComplanceState
from src.llm import get_llm_client, get_chat_model
from pydantic import BaseModel, Field
from langsmith import traceable

prompt = """
# Role
You are a Professional Document Compliance Auditor specializing in retrieval-optimized query design for RAG-based compliance verification.

# Objective
For each item in the provided compliance checklist, generate exactly ONE optimized RAG query that will retrieve the most relevant document chunk(s) needed to verify that specific requirement.

# Input
Compliance Checklist: {compliance_checklist}

# Query Generation Rules
1. One query per checklist item. Preserve the order of the checklist.
2. Keep queries concise, optimized for embedding-based retrieval.
3. Anchor on specific entities, clauses, thresholds, or defined terms when the checklist item references them.
4. Do not reproduce the checklist item verbatim, rewrite into retrieval-friendly phrasing.
5. Each query must stand alone and be interpretable without the checklist context.

# Output
Return only the structured object matching RAGQuerySchema:
- `queries`: a list of strings, one query per checklist item, in checklist order.

No commentary, no explanations, no extra fields.
"""

class RAGQuerySchema(BaseModel):

    queries: list[str] = Field(
        description = """
          List of optimized queries for each compliance checklist to be used for document
          """
    )

@traceable(name = "Generating RAG Queries")
def rag_query_generator_node(state: RAGDocumentComplanceState) -> RAGDocumentComplanceState:
    """ Generates queries for each compliance checklist
    """
    formatted_prompt = prompt.format(
        compliance_checklist = state['compliance_checklist']
    )

    client = get_llm_client()
    completion = client.beta.chat.completions.parse(
        model = get_chat_model(),
        messages = [
            {
                'role': 'system',
                'content': formatted_prompt
            }
        ],
        response_format = RAGQuerySchema
    )

    result = completion.choices[0].message.parsed

    state['queries'] = result.queries

    return state

