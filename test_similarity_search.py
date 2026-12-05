import json
from pathlib import Path

from objectbox import (
    Entity,
    Id,
    String,
    Int64,
    Store,
    Float32Vector,
    HnswIndex,
    VectorDistanceType
)

from sentence_transformers import SentenceTransformer


BASE_DIR = Path(__file__).resolve().parent

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

JSON_FILE = BASE_DIR / "output" / "temple_knowledge_base.json"

DB_DIRECTORY = BASE_DIR / "objectbox_db"


# Define ObjectBox entity
@Entity()
class TempleChunk:

    id = Id

    chunk_id = Int64

    source_type = String

    source = String

    page = Int64

    text = String

    embedding = Float32Vector(
        index=HnswIndex(
            dimensions=384,
            distance_type=VectorDistanceType.COSINE
        )
    )


# Import JSON data into ObjectBox
def import_knowledge_base(box):

    with open(JSON_FILE, encoding="utf-8") as file:
        data = json.load(file)

    if data["embedding_model"] != MODEL_NAME:
        raise ValueError("Embedding model mismatch")

    if data["dimensions"] != 384:
        raise ValueError("Vector dimension mismatch")

    if len(data["chunks"]) != data["total_chunks"]:
        raise ValueError("Chunk count mismatch")

    objects = []

    for chunk in data["chunks"]:

        if len(chunk["embedding"]) != 384:
            raise ValueError("Invalid embedding dimensions")

        obj = TempleChunk()

        obj.chunk_id = chunk["chunk_id"]
        obj.source_type = chunk["source_type"]
        obj.source = chunk["source"]
        obj.page = chunk["page"] or 0
        obj.text = chunk["text"]
        obj.embedding = chunk["embedding"]

        objects.append(obj)

    # Clear previous test data to avoid duplicates
    box.remove_all()

    # Insert objects into ObjectBox
    box.put(objects)

    print("Total records in ObjectBox:", box.count())


# Perform similarity search
def similarity_search(box, model, question, top_k=5):

    # Convert question into vector
    query_embedding = model.encode(
        question,
        normalize_embeddings=True
    ).tolist()

    print("\nQuestion:", question)
    print("Query vector dimensions:", len(query_embedding))

    # Build ObjectBox nearest-neighbor query
    query = box.query(
        TempleChunk.embedding.nearest_neighbor(
            query_embedding,
            top_k
        )
    ).build()

    # Execute similarity search
    results = query.find_with_scores()

    print("\nSimilarity Search Results")
    print("=" * 60)

    for rank, (chunk, score) in enumerate(results, start=1):

        print(f"\nRank: {rank}")
        print(f"Chunk ID: {chunk.chunk_id}")
        print(f"Source: {chunk.source}")
        print(f"Page: {chunk.page or 'N/A'}")
        print(f"Cosine distance: {score:.6f}")
        print(f"Text:\n{chunk.text}")
        print("-" * 60)


def main():

    # Initialize ObjectBox
    store = Store(directory=str(DB_DIRECTORY))

    try:

        box = store.box(TempleChunk)

        # Import existing document embeddings
        import_knowledge_base(box)

        # Load embedding model
        model = SentenceTransformer(
            MODEL_NAME,
            device="cpu"
        )

        # Hardcoded question
        #question = "When was the Thanjavur temple constructed?"
        #question = "Who built the Thanjavur Big Temple?"
        #question = "Who was Raja Raja Chola?""
        #question = "What is the height of the temple tower?"
        #question = "Why is the temple a UNESCO World Heritage Site?"
        #question = "What are the architectural features of the temple?""
        question = "Which deity is worshipped in the temple?"

        # Perform similarity search
        similarity_search(
            box,
            model,
            question,
            top_k=5
        )

    finally:
        store.close()


if __name__ == "__main__":
    main()