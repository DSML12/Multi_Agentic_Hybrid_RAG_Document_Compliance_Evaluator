"""test_graph_unit_and_integration.py
"""

import pytest
from src.state import RAGDocumentComplanceState
from src.state import RAGDocumentComplanceState
from src.nodes.rag_query_generator import rag_query_generator_node
from src.nodes.chunking_and_retrieval_node import chunking_and_retrieval_node
from src.nodes.compliance_evaluator_node import compliance_evaluator_node
from src.nodes.critique_node import critique_node
from src.graph import get_graph


def test_rag_query_generator_node():

    state = RAGDocumentComplanceState(
        compliance_checklist = ['A claim must be filed within 10 days of the accident.',
                                'The document must identify the at-fault party.']
    )
    state = rag_query_generator_node(state)

    assert state['queries'] != None
    assert len(state['queries']) == 2

def test_chunking_and_retrieval_node():

    state = RAGDocumentComplanceState(
        compliance_checklist = ['A claim must be filed within 10 days of the accident.',
                                'The document must identify the at-fault party.'],
        document = 'The driver is the at-fault party. The claim has been filed after 10 days since the accident'
        )
    
    state = rag_query_generator_node(state)
    state = chunking_and_retrieval_node(state)

    assert state['retrieved_documents'] != None

def test_compliance_evaluator_node():

    state = RAGDocumentComplanceState(
        request = 'Evaluate',
        compliance_checklist = ['A claim must be filed within 10 days of the accident.',
                                'The document must identify the at-fault party.'],
        document = 'The driver is the at-fault party. The claim has been filed after 2 days since the accident.'
    )

    state = rag_query_generator_node(state)
    state = chunking_and_retrieval_node(state)
    state = compliance_evaluator_node(state)

    assert state['revision_count'] == 1
    assert state['decision'] != None
    assert state['rational'] != None
    assert state['flagged_checklists'] != None

def test_critique_node():

    state = RAGDocumentComplanceState(
        request = 'Evaluate',
        compliance_checklist = ['A claim must be filed within 10 days of the accident.',
                                'The document must identify the at-fault party.'],
        document = 'The driver is the at-fault party. The claim has been filed after 2 days since the accident.'
        )
        
    state = rag_query_generator_node(state)
    state = chunking_and_retrieval_node(state)
    state = compliance_evaluator_node(state)
    state = critique_node(state)

    assert state['feedback'] != None

def test_graph_integration():

    state = {
        'request' : 'Evaluate',
        'compliance_checklist' : ['A claim must be filed within 10 days of the accident.',
                                'The document must identify the at-fault party.'],
        'document' : 'The driver is the at-fault party. The claim has been filed after 2 days since the accident.'
    }
    
    response = get_graph().invoke(
        state 
    )

    assert response != None
    assert response['decision'] != None
    assert response['rational'] != None
