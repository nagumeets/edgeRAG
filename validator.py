import json
import math

with open(
    "output/temple_knowledge_base.json",
    encoding="utf-8"
) as file:
    data = json.load(file)

chunks = data["chunks"]

assert len(chunks) == data["total_chunks"]

for chunk in chunks:

    embedding = chunk["embedding"]

    assert len(embedding) == data["dimensions"]

    assert all(math.isfinite(v) for v in embedding)

    norm = math.sqrt(sum(v * v for v in embedding))

    assert abs(norm - 1.0) < 0.001

print("JSON validation successful")
print("Total chunks:", len(chunks))
print("Vector dimensions:", data["dimensions"])