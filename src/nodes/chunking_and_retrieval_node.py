"""chunking_and_retrieval_node
"""
from __future__ import annotations
from src.graph import RAGDocumentComplanceState
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from src.llm import get_embeddings
from langsmith import traceable

@traceable(name = "Chunking and Retrieving")
def chunking_and_retrieval_node(state: RAGDocumentComplanceState) -> RAGDocumentComplanceState:

    queries = state['queries']
    document = state['document']
    compliance_checklist = state['compliance_checklist']

    # chunk document
    text_splitter = RecursiveCharacterTextSplitter(
        chunk_size = 500,
        chunk_overlap = 50,
        separators = ['\n## ', '\n### ', '\n', '']
    )

    docs = text_splitter.create_documents([document])

    # embed and ingest to FAISS
    embeddings = get_embeddings()
    vectorstore = FAISS.from_documents(
          documents = docs,
          embedding = embeddings
    )
    retriever = vectorstore.as_retriever(
        search_kwargs = {
            'k': 3
        }
    )

    retrieved_documents = []
    for idx, query in enumerate(queries):
        retrieved_doc = retriever.invoke(query)
        retrieved_document = ""
        retrieved_documents += f"Retrieved for Complance Number {idx + 1} \n"
        retrieved_documents += "\n".join(
              [doc.page_content for doc in retrieved_doc]
        )
        retrieved_documents.append(retrieved_document)
    state['retrieved_documents'] = retrieved_documents

    return state

