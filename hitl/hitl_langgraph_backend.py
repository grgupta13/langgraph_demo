import os
import sqlite3
import sys
from typing import Annotated, TypedDict

import requests
from dotenv import load_dotenv
from langchain_community.tools import DuckDuckGoSearchRun
from langchain_core.messages import BaseMessage, HumanMessage, SystemMessage
from langchain_core.tools import tool
from langchain_groq import ChatGroq
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from langgraph.types import Command, interrupt

load_dotenv()

# 1. Tools
search_tool = DuckDuckGoSearchRun(region="us-en")


@tool
def calculator_tool(first_number: float, second_number: float, operation: str) -> dict:
    """Arithmetic on two numbers. operation: add, subtract, multiply or divide."""
    match operation:
        case "add":
            result = first_number + second_number
        case "subtract":
            result = first_number - second_number
        case "multiply":
            result = first_number * second_number
        case "divide":
            if second_number == 0:
                raise ValueError("Cannot divide by zero.")
            result = first_number / second_number
        case _:
            raise ValueError("Use add, subtract, multiply or divide.")
    return {"result": result}


@tool
def get_stock_price_tool(symbol: str) -> dict:
    """Fetch the latest stock quote for a ticker symbol."""
    response = requests.get(
        "https://www.alphavantage.co/query",
        params={"function": "GLOBAL_QUOTE", "symbol": symbol,
                "apikey": os.getenv("ALPHA_VANTAGE_API_KEY")},
        timeout=10,
    )
    return response.json()


@tool
def buy_stock_tool(symbol: str, quantity: int, price: float) -> dict:
    """Place a simulated buy order. A human approves it first."""
    # Execution pauses on this line. Nothing below runs until a human answers.
    decision = interrupt({"symbol": symbol, "quantity": quantity, "price": price})

    if decision.get("action") != "approve":
        return {"status": "rejected by user", "symbol": symbol}

    final_quantity = int(decision.get("quantity", quantity))
    if final_quantity <= 0:
        return {"status": "rejected: quantity must be above zero"}

    # Side effects go after interrupt(). A real broker call would sit here.
    return {"status": "filled (simulated)", "symbol": symbol,
            "requested": quantity, "bought": final_quantity,
            "total": round(final_quantity * price, 2)}


tools = [search_tool, calculator_tool, get_stock_price_tool, buy_stock_tool]

# 2. State
class ChatState(TypedDict):
    messages: Annotated[list[BaseMessage], add_messages]


# 3. Model. One tool call at a time keeps approvals simple.
llm = ChatGroq(model="openai/gpt-oss-20b")
llm_with_tools = llm.bind_tools(tools, parallel_tool_calls=False)

SYSTEM = SystemMessage(content=(
    "You are a trading assistant. To buy stock: first get the price with "
    "get_stock_price_tool, then get the cost with calculator_tool, then call "
    "buy_stock_tool. If there is no price, say so and do not order. "
    "Report exactly what buy_stock_tool returns."
))


# 4. Graph
def chat_node(state: ChatState):
    return {"messages": [llm_with_tools.invoke([SYSTEM] + state["messages"])]}


graph = StateGraph(ChatState)
graph.add_node("chat_node", chat_node)
graph.add_node("tools", ToolNode(tools))
graph.add_edge(START, "chat_node")
graph.add_conditional_edges("chat_node", tools_condition)
graph.add_edge("tools", "chat_node")

# 5. SQLite keeps the paused graph on disk
connection = sqlite3.connect("chatbot_state.db", check_same_thread=False)
checkpointer = SqliteSaver(connection)
chatbot = graph.compile(checkpointer=checkpointer)


# 6. Helpers shared by the command line and Streamlit
def pending_order(config):
    """Return the order waiting for approval, or None."""
    for task in chatbot.get_state(config).tasks:
        for item in task.interrupts:
            return item.value
    return None


def retrieve_thread_ids():
    """Saved conversation IDs, most recent first."""
    ids = (c.config["configurable"]["thread_id"] for c in checkpointer.list(None))
    return list(dict.fromkeys(ids))


def show_state(config, label):
    """Print a short trace of the saved state."""
    state = chatbot.get_state(config)
    print(f"\n===== STATE {label} =====")
    print("next     :", state.next)
    print("interrupt:", pending_order(config))
    for number, message in enumerate(state.values.get("messages", []), 1):
        calls = getattr(message, "tool_calls", None)
        if calls:
            text = "; ".join(f"CALL {c['name']} {c['args']}" for c in calls)
        else:
            text = message.content
        print(f"  {number}. {message.type:5} {text}")


# 7. Command line runner: python hitl_langgraph_backend.py [thread_id]
def main():
    thread_id = sys.argv[1] if len(sys.argv) > 1 else os.getenv("THREAD_ID", "trade-1")
    config = {"configurable": {"thread_id": thread_id}}

    # An order may still be waiting from an earlier run.
    if pending_order(config) is None:
        text = input("You: ")
        chatbot.invoke({"messages": [HumanMessage(content=text)]}, config)

    while order := pending_order(config):
        show_state(config, "AFTER INTERRUPT")
        print(f"\nApprove buying {order['quantity']} {order['symbol']} at ${order['price']}?")
        action = input("approve / reject / q (quit): ").strip().lower()
        if action == "q":
            sys.exit("Order left pending. Run again to continue.")

        decision = {"action": action}
        if action == "approve":
            new_quantity = input(f"Quantity [{order['quantity']}]: ").strip()
            decision["quantity"] = int(new_quantity or order["quantity"])

        chatbot.invoke(Command(resume=decision), config)
        show_state(config, "AFTER COMMAND")

    print("\nAssistant:", chatbot.get_state(config).values["messages"][-1].content)


if __name__ == "__main__":
    main()