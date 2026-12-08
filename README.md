# Multi_Agentic_Hybrid_RAG_Document_Compliance_Evaluator

A Multi-Agentic Hybrid RAG system that evaluates a document against a compliance checklist, built on LangGraph and Azure, served through a containerized FastAPI service.

## Architecture

![Architecture](Architecture.png)

| Node | Role |
|---|---|
| **Query Generator** | Writes one retrieval query per checklist item |
| **Chunk & Retrieve** | Splits the document, embeds it, and retrieves the top chunks per query |
| **Compliance Evaluator** | Judges each item against the retrieved evidence and returns a decision, a rationale and flagged items |
| **Critique** | Reviews the evaluator's reasoning for false and missed flags |
| **Escalate** | Appends the critique feedback to the final rationale |

A `Flag` decision goes back through to the evaluator node with the critique feedback, for at most 2 evaluation passes.

## Demo

![Evaluate against all](Evaluate_against_all.png)
![Only focus on checklist1](Only_focus_on_checklist1.png)


## Project Structure

```
src/
├── api.py          
├── app.py          
├── graph.py        
├── state.py       
├── llm.py
├── tool.py     
├── nodes/         
├── postgre/
├── azure_ai_search/       
├── eval/evals.py  
└── tests/         
```

## Setup

**Requirements:** Python 3.11+, PostgreSQL, an Azure OpenAI resource with a chat and embedding deployments.

```bash
pip install -r requirements.txt
cp .env.example .env        # fill in the values below
python -m src.postgre.db_setup   # make db tables
python -m src.azure_ai_search.make_index # make Azure AI search index
```

| Variable | Description |
|---|---|
| `AZURE_OPENAI_KEY` | Azure OpenAI API key |
| `AZURE_OPENAI_ENDPOINT` | Azure OpenAI endpoint URL |
| `AZURE_API_VERSION` | API version |
| `AZURE_SEARCH_ENDPOINT` | Azure AI Search endpoint URL |
| `AZURE_SEARCH_KEY` | Azure AI Search key |
| `AZURE_CHAT_DEPLOYMENT_NAME` | Chat deployment (default `gpt-4o-1`) |
| `AZURE_EMBED_DEPLOYMENT_NAME` | Embedding deployment (default `text-embedding-3-small`) |
| `POSTGRE_URL` | PostgreSQL connection string |
| `LANGSMITH_API_KEY`, `LANGSMITH_PROJECT`, `LANGSMITH_TRACING` | Optional LangSmith tracing |

## Running

```bash
# API 
uvicorn src.api:app --host 0.0.0.0 --port 8000

# UI 
python -m src.app
```

With Docker (API only):

```bash
docker build -t compliance-agent .
docker run --env-file .env -p 8000:8000 compliance-agent
```

## API

```bash
curl -F session_id=s1 -F kind=checklist -F file=@checklist.txt localhost:8000/upload
curl -F session_id=s1 -F kind=document  -F file=@policy.pdf     localhost:8000/upload
curl -H "Content-Type: application/json" \
     -d '{"session_id":"s1","request":"Evaluate the document"}' localhost:8000/chat
```

## Testing and Evaluation

```bash
pytest src/tests          # calls Azure OpenAI, so credentials are required
python -m src.eval.evals data   # reads data/eval_df.csv, writes evals_result.json
```
