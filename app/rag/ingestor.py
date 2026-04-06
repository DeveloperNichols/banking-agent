from langchain_community.document_loaders import PyPDFLoader, TextLoader
from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.vectorstores import Chroma
from langchain_openai import OpenAIEmbeddings
import os

CHROMA_PATH = "./chroma_db"


def get_embeddings():
    return OpenAIEmbeddings(model="text-embedding-3-small")


def ingest_documents(docs_path: str = "./data/docs") -> Chroma:
    """Lê arquivos .txt e .pdf da pasta e indexa no ChromaDB."""
    documents = []

    for filename in os.listdir(docs_path):
        filepath = os.path.join(docs_path, filename)
        if filename.endswith(".txt"):
            loader = TextLoader(filepath, encoding="utf-8")
            documents.extend(loader.load())
        elif filename.endswith(".pdf"):
            loader = PyPDFLoader(filepath)
            documents.extend(loader.load())

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=50,
        separators=["\n\n", "\n", ".", " "]
    )
    chunks = splitter.split_documents(documents)

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=get_embeddings(),
        persist_directory=CHROMA_PATH
    )
    print(f"✅ {len(chunks)} chunks indexados no ChromaDB.")
    return vectorstore


def load_vectorstore() -> Chroma:
    """Carrega ChromaDB já existente."""
    return Chroma(
        persist_directory=CHROMA_PATH,
        embedding_function=get_embeddings()
    )
