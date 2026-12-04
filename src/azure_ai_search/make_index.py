""" make_index.py
"""

from dotenv import load_dotenv
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import (
    SearchIndex, SearchField, SearchFieldDataType, SimpleField, SearchableField,
    VectorSearch, HnswAlgorithmConfiguration, HnswParameters, VectorSearchProfile,
    SemanticSearch, SemanticConfiguration, SemanticPrioritizedFields, SemanticField
)
from azure.search.documents.models import VectorizedQuery, QueryType
import os

load_dotenv()
search_endpoint = os.getenv('AZURE_SEARCH_ENDPOINT')
search_key = os.getenv('AZURE_SEARCH_KEY')
cred = AzureKeyCredential(search_key)


def make_index(index_name: str):
    """Azure AI Search index with
          - full text search
          - HNSW vector search and
          - semantic ranking

    """
    embed_dim = 1536

    # build retrieval fields
    fields = [
        SimpleField(name="id", type=SearchFieldDataType.String, key=True, filterable=True),
        SimpleField(name="source_id", type=SearchFieldDataType.String, filterable=True),
        SearchableField(name="content", type=SearchFieldDataType.String, analyzer_name="en.microsoft"),
        SearchField(
            name="content_vector",
            type=SearchFieldDataType.Collection(SearchFieldDataType.Single),
            searchable=True,
            vector_search_dimensions=embed_dim,
            vector_search_profile_name="hnsw-profile",
        ),
    ]

    # instantiate vector search and semantic ranker
    vector_search = VectorSearch(
        algorithms=[HnswAlgorithmConfiguration(name="hnsw",
                                               parameters=HnswParameters(m=4, ef_construction=400))],
        profiles=[VectorSearchProfile(name="hnsw-profile",
                                      algorithm_configuration_name="hnsw")],
    )
    semantic = SemanticSearch(configurations=[SemanticConfiguration(
        name="sem-config",
        prioritized_fields=SemanticPrioritizedFields(
            content_fields=[SemanticField(field_name="content")],
        ),
    )])

    # make a search index
    idx = SearchIndex(name=index_name,
                      fields=fields,
                      vector_search=vector_search,
                      semantic_search=semantic)
    SearchIndexClient(search_endpoint, cred).create_or_update_index(idx)

if __name__ == '__main__':
    make_index('ragidx')
