# RAG chatbot: LangGraph, MCP, Streamlit, LangSmith

## Layout
    backend/
      config.py     settings and MCP server addresses
      runtime.py    background event loop
      tools.py      loads MCP tools
      graph.py      compiles the chatbot
      service.py    functions the frontend calls
    frontend/app.py         Streamlit screen
    mcp_servers/
      rag_server.py         index and search PDFs (port 8000)
      arithmetic_server.py  maths tools (port 8001)
      Dockerfile, requirements.txt
    Dockerfile, docker-compose.yml, requirements.txt

## Run with Docker (Docker Desktop must be running)
    copy .env.example .env      # Mac/Linux: cp. Then add your GROQ_API_KEY
    docker compose up --build

Open http://localhost:8501. The first build and the first start are slow
(packages and the embedding model are downloaded).

    docker compose logs -f      # see what is happening
    docker compose down         # stop, keeping your data
    docker compose down -v      # stop and DELETE documents, chats and the model cache

## Run without Docker (PowerShell, in this folder)
    uv venv
    .\.venv\Scripts\Activate.ps1
    uv pip install -r requirements.txt -r mcp_servers/requirements.txt

Then three terminals, each with the venv active:

    python mcp_servers/rag_server.py
    python mcp_servers/arithmetic_server.py
    python -m streamlit run frontend/app.py

Use `python -m streamlit`, so that the `backend` package is found.

## LangSmith
In .env set LANGSMITH_TRACING=true and LANGSMITH_API_KEY, then restart
(`docker compose up -d`). Open the `rag-chatbot` project at
https://smith.langchain.com. You will see `rag_chat` runs (model and tool calls)
and `faiss_search` runs (the chunks found). The two are separate traces.
If your account is not in the default US region, also set LANGSMITH_ENDPOINT.

Tracing sends your questions, answers and document text to LangSmith.
Leave it off for private documents.
