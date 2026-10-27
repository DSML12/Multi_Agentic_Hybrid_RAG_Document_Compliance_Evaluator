""" llm.py
"""
from langchain_openai import AzureOpenAIEmbeddings
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


def get_llm_client():

    client = OpenAI(
        base_url = os.getenv('AZURE_OPENAI_ENDPOINT'),
        api_key = os.getenv('AZURE_OPENAI_KEY')
    )

    return client


def get_embeddings():

    embedding = AzureOpenAIEmbeddings(
        azure_deployment = os.getenv('AZURE_EMBED_DEPLOYMENT_NAME', 'text-embedding-3-small'),
        api_version = os.getenv('AZURE_API_VERSION', '2024-06-01'),
        azure_endpoint = os.getenv('AZURE_OPENAI_ENDPOINT'),
        api_key = os.getenv('AZURE_OPENAI_KEY')
    )

    return embedding
