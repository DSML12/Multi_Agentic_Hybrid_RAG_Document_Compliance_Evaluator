""" state.py
"""

from typing import TypedDict, List


class RAGDocumentComplanceState(TypedDict):

    # from api
    request: str
    history: List[dict]
    compliance_checklist: List[str]
    document: str

    # from rag_query_generator_node
    queries: List[str]

    # from chunking_and_retrieval_node
    retrieved_documents: List[str]

    # from comapliance_evaluator_node
    decision: str
    rational: str
    flagged_checklists: List[str]

    # from critique_node
    feedback: str
    revision_count: int
