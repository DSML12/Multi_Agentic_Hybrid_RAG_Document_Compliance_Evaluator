""" hybrid_search.py
"""

from dotenv import load_dotenv
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizedQuery, QueryType
from src.llm import get_embeddings
import os

load_dotenv()
search_endpoint = os.getenv('AZURE_SEARCH_ENDPOINT')
search_key = os.getenv('AZURE_SEARCH_KEY')
cred = AzureKeyCredential(search_key)


def hybrid_search(query: str,
                  index_name: str = 'ragidx',
                  k=5,
                  filter_expr=None,
                  use_semantic=False) -> list[dict]:
    """ Azure AI Search hybrid search and optional semantic ranking
    """

    # get client and embed query
    client = SearchClient(search_endpoint, index_name, cred)
    embeddings = get_embeddings()
    query_vec = embeddings.embed_query(query)

    # get hybrid search
    vec_query = VectorizedQuery(vector=query_vec,
                                k_nearest_neighbors=50,
                                fields="content_vector")
    kwargs = dict(
        search_text=query,
        vector_queries=[vec_query],
        filter=filter_expr,
        select=["id", "content"],
        top=k
    )

    # optional semantic ranker
    if use_semantic:
        kwargs.update(query_type=QueryType.SEMANTIC,
                      semantic_configuration_name="sem-config")

    retrieved_doc = [{'id': r['id'], 'content': r['content']} for r in client.search(**kwargs)]
    return retrieved_doc
