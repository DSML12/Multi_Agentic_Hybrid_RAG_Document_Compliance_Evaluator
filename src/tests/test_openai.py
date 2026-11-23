""" test_openai.py
"""

import pytest
from src.llm import get_llm_client, get_chat_model, get_embeddings
from pydantic import BaseModel, Field

def test_openai_chat_llm():

    client = get_llm_client()
    response = None

    try: 
      messages = [
          {
              'role': 'user',
              'content': 'What is the capital of Canada?'
          }
      ]
      completion = client.chat.completions.create(
          model = get_chat_model(),
          messages = messages
      )

      response = completion.choices[0].message
    except Exception as e:
      print(e)
    
    assert response != None

def test_openai_chat_llm_pydantic():

    client = get_llm_client()
    answer = None

    class ResponseSchema(BaseModel):
        answer: str = Field(descriptiion="Final answer")
    try: 
      messages = [
          {'role': 'user', 
           'content': 'What is the capital of Canada?'}
      ]

      completion = client.beta.chat.completions.parse(
            model = get_chat_model(),
            messages = messages,
            response_format = ResponseSchema
      )                   
      response = completion.choices[0].message.parsed
      answer = response.answer
    except Exception as e:
      print(e)

    assert answer != None

def test_openai_embedding():

    client = get_embeddings()
    query_vector = None
    
    try:
      query = 'Embed this query.'
      query_vector = client.embed_documents(query)
    except Exception as e:
      print(e)   

    assert query_vector != None
    assert len(query_vector[0]) == 1536
