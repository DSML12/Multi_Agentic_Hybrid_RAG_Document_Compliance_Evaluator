"""tool.py
"""
from src.azure_ai_search.hybrid_search import hybrid_search

tools = [
   {
       "type": "function",
       "function": {
           "name": "hybrid_search_tool",
           "description": "Returns retrieved content for a query",
           "parameters": {
               "type": "object",
               "properties": {
                   "query": {
                       "type": "string",
                   },
                   "checklist_idx": {
                       "type": "integer"
                   },
               },
               "required": [
                   "query",
                   "checklist_idx"
               ],
               "additionalProperties": False
           },
           "strict": True
       }
   }
]

def hybrid_search_tool(query: str, checklist_idx: int, filter_expr: str):
    retrieved_doc = hybrid_search(query, filter_expr = filter_expr)
    return {
        f'retrieved_content for {checklist_idx}': "\n".join(
            [doc['content'] for doc in retrieved_doc]
        )
    }
