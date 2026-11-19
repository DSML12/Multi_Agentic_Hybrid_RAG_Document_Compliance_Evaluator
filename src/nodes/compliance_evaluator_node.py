""" comapliance_evaluator_node
"""
from __future__ import annotations
from src.state import RAGDocumentComplanceState
from src.llm import get_llm_client, get_chat_model
from pydantic import BaseModel, Field
from langsmith import traceable

prompt = """
# Role
You are a Professional Document Compliance Auditor. Your task is to evaluate whether a document satisfies a given compliance checklist, based on the retrieved document chunks provided.
If feeback is present revise decision based on that.

# Inputs
Request: {request}
Compliance Checklist: {compliance_checklist}
Retrieved Document Context: {retrieved_context}
Critique Feedback: {feedback}

# Evaluation Rules
1. Assess each checklist item independently against the retrieved context.
2. A requirement is met only if the retrieved context contains clear, direct evidence of compliance. Vague, implied, or tangentially related content does not count as compliance.
3. Do not infer compliance from information outside the retrieved context. If evidence is absent, treat the requirement as not met.
4. Do not flag requirements that are clearly satisfied, even if other requirements fail.
5. If Critique Feedback is provided, treat it as prior-round reviewer input:
   - Incorporate its observations, corrections, and flagged gaps into your reassessment.
   - Re-examine any requirements the critique identified as previously misjudged (false approvals or false flags).
   - The critique is guidance, not ground truth, only act on points supported by the retrieved context.
   - If Critique Feedback is empty, missing, or null, proceed with evaluation based solely on the retrieved context.
6. If Request specifies emphasis on certain checklist, pay more attention to those. 

# Decisions
- `Approve` - ALL checklist requirements are met by the retrieved context.
- `Flag`- ONE OR MORE checklist requirements are not met.

# Output
Return only the structured object matching RAGEvaluatorSchema:

- `rational`: Detailed reasoning that explicitly identifies each unmet requirement and explains why the retrieved context fails to satisfy it (cite the gap, contradiction, or missing element). If the decision is `Approve`, briefly justify that all requirements are satisfied.
- `flagged_checklists`: The list of compliance requirements (only using checklist ID) that are not met. Must be empty if the decision is `Approve`.
- `decision`: Either `Approve` or `Flag` - must be consistent with `flagged_checklists` (empty list -> Approve; non-empty list -> Flag).

No commentary, no extra fields, no content outside the schema.
"""

class RAGEvaluatorSchema(BaseModel):

    rational: str = Field(
          description = """
            Detailed reasoning specifying why the document does not comply with
            one or more compliance requirement.
          """
    )
    flagged_checklists: list[str] = Field(
          description = """
            List of compliance requirements that are not met by the document.
          """
    )
    decision: str = Field(
          description = """
            Final decision, MUST be either Approve or Flag.
          """
    )


@traceable(name = "Auditor Evaluation")
def compliance_evaluator_node(state: RAGDocumentComplanceState) -> RAGDocumentComplanceState:

  
    client = get_llm_client()
    
    retrieved_documents = state['retrieved_documents']
    compliance_checklist = ""
    for idx, checklist in enumerate(state['compliance_checklist']):
        compliance_checklist += f'Checklist ID {idx + 1}: {checklist} \n'

    formatted_prompt = prompt.format(
            compliance_checklist = compliance_checklist,
            retrieved_context = "\n".join(retrieved_documents),
            feedback = state.get('feedback', ''),
            request = state['request']
        )
    
    completions = client.beta.chat.completions.parse(
        model = get_chat_model(),
        messages = [
            {
                'role': 'system',
                'content': formatted_prompt
            }
        ],
        response_format = RAGEvaluatorSchema
                                                     
    )

    response = completions.choices[0].message.parsed

    state['decision'] = response.decision
    state['flagged_checklists'] = response.flagged_checklists
    state['rational'] = response.rational
    state['revision_count'] = state.get('revision_count', 0) + 1

    return state

