from setuptools import setup

setup(
    name="trading-desk",
    version="1.0.0",
    python_requires=">=3.10",
    # Only dependencies are installed. The app code runs from the mounted folder.
    py_modules=[],
    install_requires=[
        "langgraph==1.3.6",
        "langgraph-checkpoint-sqlite==3.2.0",
        "streamlit==1.69.0",
        "langchain-groq",
        "langchain-community",
        "ddgs",
        "python-dotenv",
        "requests",
    ],
)