import json

from sentence_transformers import SentenceTransformer

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

def generate_embeddings(chunks_file, output_file):
    model = SentenceTransformer(
        MODEL_NAME,
        device="cpu"
    )

    with open(chunks_file, encoding="utf-8") as file:
        chunks = json.load(file)

    if not chunks:
        raise ValueError("No chunks available to embed")

    texts = [chunk["text"] for chunk in chunks]

    embeddings = model.encode(
        texts,
        batch_size=16,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    for chunk, embedding in zip(chunks, embeddings):

        chunk["embedding"] = embedding.tolist()

    knowledge_base = {
        "version": 1,
        "embedding_model": MODEL_NAME,
        "dimensions": 384,
        "normalized": True,
        "total_chunks": len(chunks),
        "chunks": chunks
    }

    with open(
        output_file,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(knowledge_base, file, indent=2, ensure_ascii=False)

    print("Total embeddings:", len(embeddings))
    print("Embedding dimensions:", embeddings.shape[1])
    print("Knowledge base generated successfully")
    return knowledge_base
