"""The only functions the frontend calls."""
import queue
from pathlib import Path

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

from backend.config import UPLOAD_DIR
from backend.graph import checkpointer, chatbot
from backend.runtime import run, submit
from backend.tools import ingest_tool


def index_document(filename: str, data: bytes):
    """Save an uploaded file and index it through the RAG MCP server."""
    name = Path(filename).name
    (UPLOAD_DIR / name).write_bytes(data)
    run(ingest_tool.ainvoke({"filename": name}))


def retrieve_thread_ids():
    """All saved thread IDs, newest first."""
    async def collect():
        ids = {}   # a dict keeps the order and removes duplicates
        async for checkpoint in checkpointer.alist(None):
            ids[checkpoint.config["configurable"]["thread_id"]] = None
        return list(ids)
    return run(collect())


def load_conversation(thread_id: str):
    state = run(chatbot.aget_state({"configurable": {"thread_id": thread_id}}))
    history = []
    for msg in state.values.get("messages", []):
        if isinstance(msg, HumanMessage):
            history.append({"role": "user", "content": msg.content})
        elif isinstance(msg, AIMessage) and msg.content:
            history.append({"role": "assistant", "content": msg.content})
    return history


def stream_reply(question: str, thread_id: str):
    """Yield ('tool', name) and ('text', piece) as the answer is produced."""
    events = queue.Queue()
    config = {
        "configurable": {"thread_id": thread_id},
        # These three show up in LangSmith
        "run_name": "rag_chat",
        "tags": ["rag", "streamlit"],
        "metadata": {"thread_id": thread_id},
    }

    async def produce():
        try:
            async for chunk, _ in chatbot.astream(
                    {"messages": [HumanMessage(content=question)]},
                    config=config, stream_mode="messages"):
                if isinstance(chunk, ToolMessage):
                    events.put(("tool", chunk.name))
                elif isinstance(chunk, AIMessage) and chunk.content:
                    events.put(("text", chunk.content))
        except Exception as error:
            events.put(("error", error))
        finally:
            events.put(None)   # finished

    submit(produce())
    while (event := events.get()) is not None:
        if event[0] == "error":
            raise event[1]
        yield event
