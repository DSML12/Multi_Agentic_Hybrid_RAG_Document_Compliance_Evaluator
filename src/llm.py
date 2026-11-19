""" llm.py
"""
from langchain_openai import AzureOpenAIEmbeddings
import os
from openai import AzureOpenAI
from dotenv import load_dotenv

load_dotenv()


def get_llm_client():

    client = AzureOpenAI(
        azure_endpoint = os.getenv('AZURE_OPENAI_ENDPOINT'),
        api_key = os.getenv('AZURE_OPENAI_KEY'),
        api_version = os.getenv('AZURE_API_VERSION', '2024-08-01-preview')
    )

    return client


def get_chat_model() -> str:

    return os.getenv('AZURE_CHAT_DEPLOYMENT_NAME', 'gpt-4o-1')


def get_embeddings():

    embedding = AzureOpenAIEmbeddings(
        azure_deployment = os.getenv('AZURE_EMBED_DEPLOYMENT_NAME', 'text-embedding-3-small'),
        api_version = os.getenv('AZURE_API_VERSION', '2024-06-01'),
        azure_endpoint = os.getenv('AZURE_OPENAI_ENDPOINT'),
        api_key = os.getenv('AZURE_OPENAI_KEY')
    )

    return embedding
