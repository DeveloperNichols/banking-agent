"""
Script para ingerir documentos no ChromaDB.
Execute ANTES de subir a API:
    python scripts/ingest.py
"""
import sys
import os

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv()

from app.rag.ingestor import ingest_documents

if __name__ == "__main__":
    print("🔄 Iniciando ingestão de documentos...")
    ingest_documents("./data/docs")
    print("✅ Ingestão concluída! ChromaDB pronto em ./chroma_db")
