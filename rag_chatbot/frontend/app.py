"""Frontend only:  python -m streamlit run frontend/app.py"""
import uuid

import streamlit as st

try:
    from backend.service import (index_document, load_conversation,
                                 retrieve_thread_ids, stream_reply)
except Exception as error:
    st.error(f"Backend could not start. Are the MCP servers running? ({error!r})")
    st.stop()

if "thread_id" not in st.session_state:
    st.session_state.thread_id = str(uuid.uuid4())
    st.session_state.history = []

with st.sidebar:
    st.title("RAG Chatbot")

    st.subheader("Upload documents")
    # Upload and indexes the file
    files = st.file_uploader("PDF files", type="pdf", accept_multiple_files=True)
    st.session_state.setdefault("processed", {})   # file_id -> error or None

    for file in files or []:
        if file.file_id not in st.session_state.processed:
            with st.spinner(f"Indexing {file.name}..."):
                try:
                    index_document(file.name, file.getvalue())
                    st.session_state.processed[file.file_id] = None
                except Exception as error:
                    st.session_state.processed[file.file_id] = str(error)

        error = st.session_state.processed[file.file_id]
        if error:
            st.error(f"{file.name}: {error}")
        else:
            st.success(f"{file.name} is ready")
    if st.button("Start new chat"):
        st.session_state.thread_id = str(uuid.uuid4())
        st.session_state.history = []

    st.subheader("My conversations")
    for tid in retrieve_thread_ids():
        if st.button(tid[:8], key=tid):
            st.session_state.thread_id = tid
            st.session_state.history = load_conversation(tid)

for msg in st.session_state.history:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if question := st.chat_input("Ask about your documents..."):
    st.session_state.history.append({"role": "user", "content": question})
    with st.chat_message("user"):
        st.markdown(question)
    with st.chat_message("assistant"):
        tools_used = st.container()
        box = st.empty()
        reply = ""
        try:
            for kind, value in stream_reply(question, st.session_state.thread_id):
                if kind == "tool":
                    tools_used.caption(f"🔧 Used tool: {value}")
                else:
                    reply += value
                    box.markdown(reply)
            st.session_state.history.append({"role": "assistant", "content": reply})
        except Exception as error:
            st.error(f"Something went wrong: {error!r}")
