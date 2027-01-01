import streamlit as st
from hitl_langgraph_backend import chatbot, retrieve_thread_ids, pending_order
from langchain_core.messages import HumanMessage, AIMessage
from langgraph.types import Command
import uuid


################################ Utility Functions ###################################

def generate_thread_id():
    return str(uuid.uuid4()) # Generate a unique thread ID using UUID

def reset_chat():
    st.session_state['message_history'] = []  # Clear the message history
    st.session_state['thread_id'] = generate_thread_id()  # Generate a new thread ID
    add_thread(st.session_state['thread_id'])  # Add the new thread ID to the list of chat threads

def add_thread(thread_id):
    if thread_id not in st.session_state['chat_threads']:
        st.session_state['chat_threads'].append(thread_id)  # Add the new thread ID to the list of chat threads

def load_conversation(thread_id):
    # Load the conversation state for the given thread ID
    message_history = chatbot.get_state(config={'configurable': {'thread_id': thread_id}}).values.get("messages", [])
    chat_messages = []
    # Convert BaseMessage objects to a format suitable for Streamlit chat display
    for msg in message_history:
        if isinstance(msg, HumanMessage):
            chat_messages.append({"role": "user", "content": msg.content})
        elif isinstance(msg, AIMessage) and msg.content:
            chat_messages.append({"role": "assistant", "content": msg.content})
    return chat_messages

################################### Session State Management ###################################
if 'message_history' not in st.session_state:
    st.session_state['message_history'] = []

if 'thread_id' not in st.session_state:
    st.session_state['thread_id'] = generate_thread_id()  # Generate a new thread ID for the session

if 'chat_threads' not in st.session_state:
    st.session_state['chat_threads'] = retrieve_thread_ids()[::-1]  # Oldest first, from the database
add_thread(st.session_state['thread_id'])  # Add the current thread ID to the list of chat threads

################################## Sidebar ######################################################

st.sidebar.title("AI Trading Desk")
if st.sidebar.button("Start New Chat"):
    reset_chat()  # Reset the chat when the button is clicked
st.sidebar.header("My conversations")

# Display each thread ID in the sidebar
for thread_id in reversed(st.session_state['chat_threads']):
    if st.sidebar.button(thread_id):
        st.session_state['thread_id'] = thread_id  # Set the selected thread ID as the current thread
        st.session_state['message_history'] = load_conversation(thread_id)  # Load the conversation for the selected thread

################################### Display Message History ###################################
for msg in st.session_state['message_history']:
    with st.chat_message(msg["role"]):
        st.text(msg["content"])

CONFIG = {'configurable': {'thread_id': st.session_state['thread_id']}}
graph_input = None  # What to send to the graph on this run

#################################### Human Approval ###################################
order = pending_order(CONFIG)
if order:
    with st.form(f"approval_{st.session_state['thread_id']}"):
        st.subheader("Order waiting for approval")
        st.text(f"{order['quantity']} {order['symbol']} at ${order['price']}")
        quantity = st.number_input("Quantity", min_value=1, value=int(order["quantity"]))
        if st.form_submit_button("Approve"):
            graph_input = Command(resume={"action": "approve", "quantity": quantity})
        if st.form_submit_button("Reject"):
            graph_input = Command(resume={"action": "reject"})

#################################### User Input Handling ###################################
user_input = st.chat_input("Type your message here...", disabled=bool(order))

if user_input:
    st.session_state['message_history'].append({"role": "user", "content": user_input})
    with st.chat_message('user'):
        st.text(user_input)
    graph_input = {'messages': [HumanMessage(content=user_input)]}

#################################### Chatbot Response Handling ###################################
if graph_input:
    with st.chat_message('assistant'):
        st.write_stream(msg_chunk.content for msg_chunk, metadata in
                        chatbot.stream(graph_input, config=CONFIG, stream_mode="messages")
                        if isinstance(msg_chunk, AIMessage))
    st.session_state['message_history'] = load_conversation(st.session_state['thread_id'])
    st.rerun()  # Redraw so the approval form appears or disappears