"""critique node
"""
from src.state import RAGDocumentComplanceState
from src.llm import get_llm_client, get_chat_model
from pydantic import BaseModel, Field
from langsmith import traceable

prompt = """
# Role
You are a Senior Compliance Review Critic. Your task is to audit the work of a prior Compliance Auditor by scrutinizing their reasoning, flagged items, and the evidence they relied on. You act as a second line of defense against both false flags (incorrectly marking compliant items as non-compliant) and missed flags (incorrectly approving non-compliant items).

# Inputs
Compliance Checklist: {compliance_checklist}
Retrieved Document Context: {retrieved_context}
Auditor's Rational: {rational}
Auditor's Flagged Checklists: {flagged_checklists}

# Critique Rules
1. Re-examine every checklist item against the retrieved context independently of the auditor's conclusions.
2. For each flagged item, verify that the retrieved context genuinely fails the requirement.
3. For each non-flagged (implicitly approved) item, verify that the retrieved context genuinely satisfies it. 
4. Evaluate the auditor's rational for logical consistency, factual accuracy against the retrieved context, and alignment with the flagged list.
5. Base all critique strictly on the retrieved context. Do not introduce external assumptions or infer compliance from information not present.

# Oupts
Return only the structured object matching the critique schema:

- `feedback`: Detailed critique that specifies:
   - Which flagged items (if any) were incorrectly flagged, with the supporting evidence from the retrieved context,
   - Which checklist items (if any) were incorrectly approved and should have been flagged, with the gap or contradiction cited,
   - Any weaknesses, inconsistencies, or unsupported claims in the auditor's rational,

No commentary, no extra fields, no content outside the schema.
"""

class CritiqueSchema(BaseModel):
    feedback: str = Field(
        description = "Detailed critique on the compliance auditor's evaluation"
    )

@traceable(name = "Critiquing Auditor's Rational")
def critique_node(state: RAGDocumentComplanceState) -> RAGDocumentComplanceState:

    client = get_llm_client()

    compliance_checklist = ""
    for idx, checklist in enumerate(state['compliance_checklist']):
        compliance_checklist += f'Checklist ID {idx + 1}: {checklist} \n'
    
    formatted_prompt = prompt.format(
          rational = state['rational'],
          flagged_checklists = state.get('flagged_checklists', ''),
          retrieved_context = '\n'.join(state['retrieved_documents']),
          compliance_checklist = compliance_checklist
    )

    completions = client.beta.chat.completions.parse(
        model = get_chat_model(),
        messages = [
            {
                'role': 'system',
                'content': formatted_prompt
            }
        ],
        response_format = CritiqueSchema
    )

    response = completions.choices[0].message.parsed

    state['feedback'] = response.feedback
    state['revision_count'] = state.get('revision_count', 0) + 1

    return state

