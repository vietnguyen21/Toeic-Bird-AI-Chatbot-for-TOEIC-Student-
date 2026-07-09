import os
import csv
import numpy as np
from pypdf import PdfReader
from supabase import create_client

# Import services from the backend app
import sys
import os

# Calculate project root relative to this script's location
# __file__ is .../multi-llm/Data/ingest_chunk.py
# script_dir is .../multi-llm/Data
script_dir = os.path.dirname(os.path.abspath(__file__))
# project_root is .../multi-llm
project_root = os.path.dirname(script_dir)
sys.path.append(project_root)

from backend.app.services import embedding_service

# Configuration
ENV_FILE = ".env.example"
DATA_ROOT = "Data/System_knowledge"
SUPABASE_TABLE = "chunks"

def load_env(file_path):
    env_vars = {}
    try:
        with open(file_path, "r") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "=" in line:
                    key, value = line.split("=", 1)
                    env_vars[key.strip()] = value.strip().strip("'").strip('"')
    except FileNotFoundError:
        print(f"Warning: {file_path} not found.")
    return env_vars

def get_supabase_client():
    env = load_env(ENV_FILE)
    url = env.get("SUPABASE_URL")
    key = env.get("SUPABASE_SECRET_KEY") or env.get("SUPABASE_PUBLISHABLE_KEY")
    if not url or not key:
        raise ValueError("SUPABASE_URL and SUPABASE_KEY are required in .env")
    return create_client(url, key)

def process_pdf(file_path, category):
    """Extracts text from PDF and generates chunks."""
    print(f"Processing PDF: {file_path} [{category}]")
    reader = PdfReader(file_path)
    full_text = ""
    for page in reader.pages:
        full_text += page.extract_text() + "\n"

    # Use the existing embedding_service.embed_text logic for chunking
    # Since embed_text returns embeddings, we need the actual texts.
    # We'll reimplement the split logic here to get the text chunks.
    from langchain_text_splitters import RecursiveCharacterTextSplitter
    custom_separators = ["def ", "for ", "\n\n", " "]
    text_splitter = RecursiveCharacterTextSplitter(
        separators=custom_separators,
        chunk_size=800, # Reduced from 1200 to save DB space
        chunk_overlap=80
    )
    chunks = text_splitter.split_text(full_text)

    return [{"text": c, "category": category, "source": file_path} for c in chunks]

def process_csv(file_path, category):
    """Processes CSV files into chunks of examples."""
    print(f"Processing CSV: {file_path} [{category}]")
    chunks = []
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            reader = csv.reader(f)
            next(reader) # skip header

            batch = []
            for row in reader:
                if len(row) >= 2:
                    example = f"English: {row[0]} | Vietnamese: {row[1]}"
                    batch.append(example)

                # Group every 15 examples into one chunk to avoid too many small rows
                if len(batch) >= 15:
                    chunk_text = "\n".join(batch)
                    chunks.append({"text": chunk_text, "category": category, "source": file_path})
                    batch = []

            if batch:
                chunks.append({"text": "\n".join(batch), "category": category, "source": file_path})
    except Exception as e:
        print(f"Error processing CSV {file_path}: {e}")

    return chunks

def create_document(client, filename, category):
    """Creates a document record and returns the ID."""
    res = client.table("documents").insert({
        "title": filename,
        "owner_type": "system",
        "source_type": "manual",
        "skill": category,
        "status": "ready"
    }).execute()
    if not res.data:
        raise Exception(f"Failed to create document for {filename}")
    return res.data[0]["id"]

def ingest_to_supabase(client, document_id, data_chunks, category):
    """Generates embeddings and inserts chunks into Supabase."""
    print(f"Ingesting {len(data_chunks)} chunks for doc {document_id} into Supabase...")

    for i, item in enumerate(data_chunks):
        text = item["text"]

        try:
            # Generate embedding using our robust service
            embedding = embedding_service.embed_query(text)

            # Prepare row for Supabase matching init_database.sql schema
            row = {
                "document_id": document_id,
                "owner_type": "system",
                "chunk_text": text,
                "embedding": embedding,
                "skill": category,
            }

            client.table(SUPABASE_TABLE).insert(row).execute()

            if (i + 1) % 10 == 0:
                print(f"Ingested {i + 1}/{len(data_chunks)}...")

        except Exception as e:
            print(f"Failed to ingest chunk {i}: {e}")

def main():
    client = get_supabase_client()

    # 1. Process Grammar PDFs
    grammar_dir = os.path.join(DATA_ROOT, "Grammar")
    if os.path.exists(grammar_dir):
        for file in os.listdir(grammar_dir):
            if file.endswith(".pdf"):
                path = os.path.join(grammar_dir, file)
                doc_id = create_document(client, file, "grammar")
                chunks = process_pdf(path, "grammar")
                ingest_to_supabase(client, doc_id, chunks, "grammar")

    # 2. Process Vocabulary PDFs
    vocab_dir = os.path.join(DATA_ROOT, "Vocabulary")
    if os.path.exists(vocab_dir):
        for file in os.listdir(vocab_dir):
            if file.endswith(".pdf"):
                path = os.path.join(vocab_dir, file)
                doc_id = create_document(client, file, "vocabulary")
                chunks = process_pdf(path, "vocabulary")
                ingest_to_supabase(client, doc_id, chunks, "vocabulary")

    # 3. Process Sentence Examples CSV
    sentence_dir = os.path.join(DATA_ROOT, "sentence_examples")
    if os.path.exists(sentence_dir):
        for file in os.listdir(sentence_dir):
            if file.endswith(".csv"):
                path = os.path.join(sentence_dir, file)
                doc_id = create_document(client, file, "sentence_examples")
                chunks = process_csv(path, "sentence_examples")
                ingest_to_supabase(client, doc_id, chunks, "sentence_examples")

    print("Ingestion complete!")

if __name__ == "__main__":
    main()
