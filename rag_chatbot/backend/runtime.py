"""One event loop in a background thread, so synchronous Streamlit can use async code."""
import asyncio
import threading

loop = asyncio.new_event_loop()
threading.Thread(target=loop.run_forever, daemon=True).start()


def submit(coroutine):
    """Start a coroutine on the backend loop without waiting."""
    return asyncio.run_coroutine_threadsafe(coroutine, loop)


def run(coroutine):
    """Run a coroutine on the backend loop and wait for its result."""
    return submit(coroutine).result()
