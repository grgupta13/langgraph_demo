# Human-in-the-Loop AI Trading Desk

A LangGraph agent that pauses for your approval before it places a **simulated** stock order.
It uses `interrupt()`, `Command(resume=...)`, SQLite and Streamlit.

## Files

| File | Purpose |
| --- | --- |
| `hitl_langgraph_backend.py` | Tools, graph, SQLite checkpointer and command line runner |
| `langgraph_hitl_frontend.py` | Streamlit approval screen |
| `setup.py` | Python packages |
| `docker-compose.yml` | `frontend` and `backend` services |
| `.env.example` | Template for your API keys |

## Prerequisites

- Docker with Docker Compose, and internet access
- A [Groq API key](https://console.groq.com/keys)
- An [Alpha Vantage API key](https://www.alphavantage.co/support/#api-key)

## Setup

Copy `.env.example` to `.env` and add your keys.

```bat
copy .env.example .env
```

On macOS or Linux, use `cp .env.example .env`.

## Run the Streamlit app

```bat
docker compose up frontend
```

Wait for the install to finish, then open http://localhost:8501.
Use the sidebar to start a new chat or reopen a saved conversation.
Type `Buy 50 shares of Apple`, change the quantity if you like, then choose **Approve** or **Reject**.

## Run in the terminal

```bat
docker compose run --rm hitl_langgraph_backend
```

Use a new conversation ID with:

```bat
docker compose run --rm -e THREAD_ID=trade-2 hitl_langgraph_backend
```

## Run without Docker

```bat
python -m venv .venv
.venv\Scripts\activate
pip install .
python hitl_langgraph_backend.py
streamlit run langgraph_hitl_frontend.py
```

## Notes

- Packages are installed every time a container starts.
- Paused orders are stored in `chatbot_state.db` in the project folder. Delete it to start over.
- The frontend imports the backend file directly. There is no separate API server.
- Orders are simulated. The demo trusts the price passed by the model, so do not use it for real trading.