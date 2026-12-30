"""RAG MCP server:  python mcp_servers/rag_server.py"""
import hashlib
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from fastmcp import FastMCP
from langchain_community.document_loaders import PyPDFLoader
from langchain_community.vectorstores import FAISS
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langsmith import traceable

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")   # LangSmith settings for this process

DATA_DIR = Path(os.getenv("DATA_DIR", ROOT / "data"))
UPLOAD_DIR = DATA_DIR / "uploads"
INDEX_DIR = DATA_DIR / "faiss_index"
MANIFEST = INDEX_DIR / "documents.json"   # which files are already indexed
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Loaded once, when the server starts
embedding = HuggingFaceEmbeddings(
    model_name="BAAI/bge-small-en-v1.5",
    encode_kwargs={"normalize_embeddings": True},
)
splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)

vector_store = None
if (INDEX_DIR / "index.faiss").exists():
    # Safe only because this server wrote these files itself
    vector_store = FAISS.load_local(str(INDEX_DIR), embedding,
                                    allow_dangerous_deserialization=True)
documents = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else {}

mcp = FastMCP("rag")


@traceable(run_type="retriever", name="faiss_search")
def retrieve(query: str):
    """Traced in LangSmith, so you can see which chunks were found."""
    return vector_store.similarity_search(query, k=5)


@mcp.tool
def ingest_pdf(filename: str) -> dict:
    """Index a PDF that is already in the uploads folder."""
    global vector_store
    path = UPLOAD_DIR / Path(filename).name   # never read outside uploads/
    if not path.is_file() or path.suffix.lower() != ".pdf":
        raise ValueError(f"No PDF named {filename} in the uploads folder.")

    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest in documents:
        return {"filename": path.name, "status": "already indexed", "chunks": 0}

    chunks = splitter.split_documents(PyPDFLoader(str(path)).load())
    chunks = [c for c in chunks if c.page_content.strip()]
    if not chunks:
        raise ValueError("No text found. Scanned PDFs need OCR first.")

    if vector_store is None:
        vector_store = FAISS.from_documents(chunks, embedding)
    else:
        vector_store.add_documents(chunks)

    documents[digest] = path.name
    vector_store.save_local(str(INDEX_DIR))
    MANIFEST.write_text(json.dumps(documents))
    return {"filename": path.name, "status": "indexed", "chunks": len(chunks)}


@mcp.tool
def list_documents() -> list[str]:
    """List the PDF documents that the user has uploaded."""
    return sorted(documents.values())


@mcp.tool
def search_documents(query: str) -> dict:
    """Search the user's uploaded PDF documents. Use this for any conceptual or
    factual question that those documents might answer."""
    if vector_store is None:
        return {"results": [], "note": "No documents have been uploaded yet."}
    found = retrieve(query)
    return {"results": [
        {"text": d.page_content,
         "source": Path(d.metadata.get("source", "")).name,
         "page": d.metadata.get("page", 0) + 1}
        for d in found
    ]}


if __name__ == "__main__":
    mcp.run(transport="http", host=os.getenv("MCP_HOST", "127.0.0.1"), port=8000, stateless_http=True)
