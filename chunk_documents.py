import json

from transformers import AutoTokenizer
from langchain_text_splitters import RecursiveCharacterTextSplitter

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

def chunk_documents(documents_file, output_file):
    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME)

    splitter = RecursiveCharacterTextSplitter.from_huggingface_tokenizer(
        tokenizer,
        chunk_size=200,
        chunk_overlap=30
    )

    with open(documents_file, encoding="utf-8") as file:
        documents = json.load(file)

    chunks = []

    for document in documents:

        text_chunks = splitter.split_text(document["text"])

        for text in text_chunks:

            chunks.append({
                "chunk_id": len(chunks) + 1,
                "source_type": document["source_type"],
                "source": document["source"],
                "page": document["page"],
                "text": text
            })

    with open(output_file, "w", encoding="utf-8") as file:

        json.dump(chunks, file, indent=2, ensure_ascii=False)

    print("Total chunks:", len(chunks))
    return chunks
