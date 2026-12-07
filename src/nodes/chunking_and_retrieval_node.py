"""chunking_and_retrieval_node
"""
from __future__ import annotations
from src.state import RAGDocumentComplanceState
from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document
from langchain_text_splitters import RecursiveCharacterTextSplitter
from src.llm import get_embeddings
from langsmith import traceable
import os
from src.azure_ai_search.hybrid_search import hybrid_search
import uuid
from dotenv import load_dotenv
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient

load_dotenv()
search_endpoint = os.getenv('AZURE_SEARCH_ENDPOINT')
search_key = os.getenv('AZURE_SEARCH_KEY')
cred = AzureKeyCredential(search_key)


@traceable(name = "Chunking and Retrieving")
def chunking_and_retrieval_node(state: RAGDocumentComplanceState) -> RAGDocumentComplanceState:

    queries = state['queries']
    document = state['document']
    compliance_checklist = state['compliance_checklist']
    session_id = state['session_id']
    document_name = state['document_name']
    checklist_name = state['checklist_name']

    # determinitic source id for filtering
    source_id = str(uuid.uuid5(uuid.NAMESPACE_URL,
                               f"#sessionid-{session_id}#doc-{document_name}#chk-{checklist_name}"))

    # first check if document is already loaded to Azure AI Search
    retrieved_documents = []
    client = SearchClient(search_endpoint, 'ragidx', cred)
    check = client.search(search_text="*", filter=f"source_id eq '{source_id}'", top=0, include_total_count=True)
    if check.get_count() > 0:
      for idx, query in enumerate(queries):
          retrieved_doc = hybrid_search(
              query = query,
              filter_expr = f"source_id eq '{source_id}'",
          )
          retrieved_document = ""
          retrieved_document += f"Retrieved for Compliance Number {idx + 1} \n"
          retrieved_document += "\n".join(
                [doc['content'] for doc in retrieved_doc]
          )
          retrieved_documents.append(retrieved_document)
      
    else:

      # chunk document
      text_splitter = RecursiveCharacterTextSplitter(
          chunk_size = 500,
          chunk_overlap = 50,
          separators = ['\n## ', '\n### ', '\n', '']
      )

      docs = []
      embedding = get_embeddings()
      for idx, piece in enumerate(text_splitter.split_text(document)):
          doc = {
              'id': f"{source_id}-{idx}",
              'source_id': source_id,
              'content': piece,
              'content_vector': embedding.embed_query(piece)
          }
          docs.append(doc)
      len_docs = len(docs)

      # upload embeded docuemnt
      for i in range(0, len_docs, 10):
        client.upload_documents(docs[i: i+10])

      # retrieve
      for idx, query in enumerate(queries):
          retrieved_doc = hybrid_search(
              query = query,
              filter_expr = f"source_id eq '{source_id}'",
          )
          retrieved_document = ""
          retrieved_document += f"Retrieved for Compliance Number {idx + 1} \n"
          retrieved_document += "\n".join(
                [doc['content'] for doc in retrieved_doc]
          )
          retrieved_documents.append(retrieved_document)

    state['retrieved_documents'] = retrieved_documents

    return state
