import argparse
from pathlib import Path

from chunk_documents import chunk_documents
from extract_documents import extract_documents
from generate_embeddings import generate_embeddings


def main():
    parser = argparse.ArgumentParser(description="Build the temple knowledge base.")
    parser.add_argument("--project-dir", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args()

    project = args.project_dir
    output = args.output_dir or project / "output"
    output.mkdir(parents=True, exist_ok=True)
    documents = output / "documents.json"
    chunks = output / "chunks.json"

    extract_documents(project / "documents", project / "websites.txt", documents)
    chunk_documents(documents, chunks)
    generate_embeddings(chunks, output / "temple_knowledge_base.json")


if __name__ == "__main__":
    main()
