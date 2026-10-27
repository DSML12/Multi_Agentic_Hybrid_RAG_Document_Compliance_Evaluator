""" Graph.py
"""

from typing import TypedDict, List
from langchain_openai import AzureOpenAIEmbeddings
from openai import OpenAI
from langchain_core.documents import Document
from langchain_community.vectorstores import FAISS
from langgraph.graph import START, END, StateGraph
from pydantic import BaseModel
from src.nodes.rag_query_generator_node import rag_query_generator_node
from src.nodes.chunking_and_retrieval_node import chunking_and_retrieval_node
from src.nodes.compliance_evaluator_node import compliance_evaluator_node
from src.nodes.critique_node import critique_node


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

def should_revise(state: RAGDocumentComplanceState) -> RAGDocumentComplanceState:
    """ Determines whether to revise the decision, with a maximum of 2 revisions.
    """
    decision = state['decision']
    revision_count = state['revision_count']

    if decision == 'Flag' and revision_count < 3:
        return 'Revise'

    return "Escalate"

def escalate_node(state: RAGDocumentComplanceState) -> RAGDocumentComplanceState:
    """ Appends critique feedback to the evaluators rational
    """

    rational = state['rational']
    feedback = state['feedback']

    rational += "Critique Feedback \n"
    rational += feedback

    return state


def get_graph():

    """ Returns compiled Graph object
    """

    graph = StateGraph(RAGDocumentComplanceState)

    # graph nodes
    graph.add_node("rag_query_generator_node", rag_query_generator_node)
    graph.add_node("chunking_and_retrieval_node", chunking_and_retrieval_node)
    graph.add_node("compliance_evaluator_node", compliance_evaluator_node)
    graph.add_node("critique_node", critique_node)
    graph.add_node('escalate_node', escalate_node)

    # graph edges
    graph.add_edge(START, "rag_query_generator_node")
    graph.add_edge("rag_query_generator_node", "chunking_and_retrieval_node")
    graph.add_edge("chunking_and_retrieval_node", "compliance_evaluator_node")
    graph.add_edge("compliance_evaluator_node", "critique_node")
    graph.add_conditional_edges(
        "critique_node",
        should_revise,
        {
            'Revise': "rag_query_generator_node",
            'Escalate': "escalate_node"
        }
    )
    graph.add_edge("escalate_node", END)
    rag_document_compliance_graph = graph.compie()

    return rag_document_compliance_graph
