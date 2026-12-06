# edgeRAG — System Architecture

## 1. Purpose and scope

edgeRAG separates knowledge preparation from local retrieval and answer generation. A Windows Python application simulates the OEM development environment, building a portable knowledge base from temple PDFs and websites. A second Python entry point retrieves relevant excerpts from an embedded ObjectBox database and sends them to a local LLM through Ollama. Android deployment is planned.

| Capability | Status in repository |
|---|---|
| PDF and HTML extraction | Implemented |
| Token-aware chunking and local embeddings | Implemented |
| JSON export and validation | Implemented |
| ObjectBox similarity search demonstration | Implemented |
| Local answer generation through Ollama on Windows | Implemented |
| ONNX export and Android integration | Planned |

Implementation status describes source code presence, not independently verified execution.

## 2. Logical architecture

```mermaid
flowchart TB
    subgraph OEM[Windows OEM preparation environment]
        P[PDF documents] --> X[extract_documents.py]
        W[websites.txt / HTTP pages] --> X
        M[main.py] -. orchestrates .-> X
        X --> D[documents.json]
        D --> C[chunk_documents.py]
        M -. orchestrates .-> C
        C --> K[chunks.json]
        K --> E[generate_embeddings.py]
        M -. orchestrates .-> E
        E --> J[temple_knowledge_base.json]
        J --> V[validator.py]
    end
    subgraph Test[Windows retrieval and generation test]
        J --> I[JSON importer]
        I --> O[(ObjectBox / HNSW)]
        Q[Question] --> S[MiniLM query encoder]
        S --> O
        O --> R[Ranked text chunks and distances]
        Q --> L[Qwen3 1.7B via Ollama]
        R --> L
        L --> T[Terminal answer]
    end
    J -. future deployment .-> A[Android application]
```

The JSON file is the boundary between ingestion and retrieval. The preparation pipeline does not depend on ObjectBox; the retrieval test does not repeat document extraction or embedding generation for stored chunks.

## 3. Component responsibilities

| Module | Inputs | Processing / outputs |
|---|---|---|
| `main.py` | `--project-dir`, optional `--output-dir` | Creates output directory and calls the three pipeline functions in order. |
| `extract_documents.py` | PDF directory, URL list | Extracts page/website text and writes `documents.json`. |
| `chunk_documents.py` | `documents.json` | Splits each section independently and writes `chunks.json`. |
| `generate_embeddings.py` | `chunks.json` | Encodes chunk text, attaches vectors and writes final knowledge base. |
| `validator.py` | Default knowledge-base path | Checks count, dimensions, finite values and normalization. |
| `test_similarity_search.py` | Default knowledge-base path, optional question and `--llm-model` | Imports records, embeds the question, retrieves ranked excerpts and prints the excerpts and Ollama answer. |
| `objectbox-model.json` | ObjectBox schema metadata | Preserves stable entity/property/index IDs across schema evolution. |

## 4. Ingestion pipeline

### 4.1 Document extraction

`extract_documents(documents_dir, websites_file, output_file)` enumerates `*.pdf` files. For each page, it clips the left and right halves of the page, excludes the bottom 60 points, extracts sorted text and concatenates the left column before the right. Nonempty pages become individual records with a one-based page number.

For each nonblank URL, Requests performs a GET with a 30-second timeout and checks HTTP status. BeautifulSoup removes script, style, navigation, footer, header and aside elements; it selects `main`, then `article`, then the remaining document. Nonempty text becomes a record with `page: null`.

### 4.2 Chunking

`chunk_documents(documents_file, output_file)` loads the MiniLM tokenizer and configures `RecursiveCharacterTextSplitter.from_huggingface_tokenizer` with a target size of 200 tokens and overlap of 30 tokens. It splits each extracted section independently, assigns sequential one-based chunk IDs and copies source metadata. Overlap is a splitter target, not a guarantee of exactly 30 tokens for every pair.

### 4.3 Embedding generation

`generate_embeddings(chunks_file, output_file)` loads `sentence-transformers/all-MiniLM-L6-v2` on CPU. It rejects an empty chunk list and encodes text in batches of 16 with `normalize_embeddings=True`. Each resulting vector is serialized as a JSON array. The declared vector dimension is 384. The pipeline stores the model name but not an immutable model revision.

### 4.4 Orchestration and validation

```mermaid
sequenceDiagram
    participant M as main.py
    participant X as Extractor
    participant C as Chunker
    participant E as Encoder
    M->>X: documents directory, websites.txt, documents.json
    X-->>M: extracted records
    M->>C: documents.json, chunks.json
    C-->>M: chunks
    M->>E: chunks.json, temple_knowledge_base.json
    E-->>M: knowledge base
    Note over M,E: validator.py runs separately
```

Exceptions propagate to the caller. The current pipeline does not implement retries, atomic multi-file publication or rollback; an interrupted run may leave outputs from different runs. Rebuild and validate before handover.

## 5. Data contract

`documents.json` is an array of records with `source_type`, `source`, `page`, `text`. `chunks.json` adds `chunk_id`. The final knowledge base wraps the chunk array with version and embedding metadata.

| JSON field | Type | Meaning |
|---|---|---|
| `version` | integer | Format version, currently 1 |
| `embedding_model` | string | Model identifier |
| `dimensions` | integer | 384 |
| `normalized` | boolean | True for the current encoder |
| `total_chunks` | integer | Number of chunk records |
| `chunks` | array | Text, provenance and embeddings |
| `chunks[].chunk_id` | integer | Sequential ID within this build |
| `chunks[].source_type` | string | `pdf` or `website` |
| `chunks[].source` | string | PDF filename or URL |
| `chunks[].page` | integer or null | One-based PDF page; null for websites |
| `chunks[].text` | string | Retrieved text content |
| `chunks[].embedding` | number array | 384 finite, L2-normalized values |

Illustrative JSON structure (vector abbreviated; not an importable file):

```json
{
  "version": 1,
  "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
  "dimensions": 384,
  "normalized": true,
  "total_chunks": 1,
  "chunks": [{
    "chunk_id": 1,
    "source_type": "pdf",
    "source": "Tanjavore.pdf",
    "page": 1,
    "text": "Example document text",
    "embedding": [0.01, -0.02, 0.03]
  }]
}
```

Raw Float32 vector storage is `N × 384 × 4` bytes. For the reported 74-chunk sample, this is 113,664 bytes (111 KiB), excluding JSON overhead, text, metadata and index storage. The count is illustrative and varies with inputs.

## 6. Local retrieval and answer generation

### 6.1 Entity mapping

| Python entity property | Type | Mapping |
|---|---|---|
| `id` | ObjectBox Id | Database-managed primary key |
| `chunk_id` | Int64 | JSON chunk ID |
| `source_type` | String | Source category |
| `source` | String | Filename or URL |
| `page` | Int64 | PDF page or 0 for website |
| `text` | String | Chunk content |
| `embedding` | Float32Vector | 384-dimensional cosine HNSW index |

The committed ObjectBox schema uses camel-case names `chunkId` and `sourceType`; the Python entity uses snake-case attributes. Verify schema compatibility with the installed ObjectBox version and retain the model metadata. The JSON exchange format is independent of the database's internal schema IDs.

### 6.2 Import and search

```mermaid
sequenceDiagram
    participant T as test_similarity_search.py
    participant B as ObjectBox
    participant M as SentenceTransformer
    T->>T: Read JSON and check model, dimensions, count
    T->>B: remove_all()
    T->>B: put(chunk objects)
    T->>M: encode(question, normalize_embeddings=True)
    M-->>T: 384-dimensional query vector
    T->>B: nearest_neighbor(vector, 5)
    B-->>T: find_with_scores()
    T->>T: Print ranked chunks and distances
    T->>B: close store
```

The importer checks each vector length before clearing the entity. It does not check finite values or norms itself; run `validator.py` first. The test rebuilds the entity contents on every run, and is intended only for a disposable store. The HNSW index supports approximate nearest-neighbor retrieval. Cosine distance measures angular separation; lower is closer, and a distance is not a confidence probability.

### 6.3 Local generation

After printing the ranked results and closing the ObjectBox store, the script sends the question and up to five numbered excerpts to Ollama with a non-streaming `POST` to `http://127.0.0.1:11434/api/chat`. Each excerpt includes the source, page when available, and text. The prompt asks the model to answer from the excerpts, cite their numbers, and say when the excerpts provide insufficient information. The script prints the returned `message.content`. If retrieval returns no excerpts, the script skips generation.

The default generation model is `qwen3:1.7b`. The [README](README.md) covers model setup and running the script.

## 7. Proposed Android deployment

```mermaid
flowchart LR
    subgraph Build[OEM environment]
        J[Knowledge base JSON]
        M[MiniLM model and tokenizer]
        M --> X[ONNX export and parity validation]
    end
    subgraph Android[Future Android application]
        J -. package or update .-> I[JSON importer]
        I --> B[(Embedded ObjectBox)]
        X -. deploy .-> O[ONNX Runtime and tokenizer]
        Q[User question] --> O
        O --> B
        B --> R[Retrieved chunks]
        R -. future .-> L[On-device LLM]
        L --> A[Grounded response]
    end
```

Android should build its own database from JSON rather than assuming the Windows database files are portable. The embedding implementation must match the original model revision, tokenization, truncation, attention-mask-aware mean pooling and L2 normalization. ONNX export may expose token-level outputs; pooling and normalization must be included or implemented separately. Validate query vectors and retrieval ranking against the Python baseline before deployment.

The proposed Android app can retrieve locally once the embedding model and knowledge base are installed. Offline answer generation on Android requires an on-device LLM runtime. Android code, ONNX export and OTA delivery remain planned.

## 8. Quality, security and evolution

| Concern | Current behavior / recommended next step |
|---|---|
| Extraction quality | Inspect PDF reading order and missing footer text; add layout-aware extraction and OCR where needed. |
| Web reliability | Add retries, source snapshots, content filtering and permitted-source controls. |
| Embedding reproducibility | Pin model revision and record tokenizer/pooling settings in a future manifest. |
| Retrieval evaluation | Build a fixed question set, label relevant chunks, measure Recall@5 and compare Android/Python rankings. |
| Data integrity | Run validator; add schema/version checks, unique IDs, checksums and atomic publication. |
| Local storage | Keep schema IDs stable; separate generated database files from source code. |
| Deployment | Use versioned, authenticated knowledge-base updates and rollback for production. |
| Content rights | Confirm permission to distribute extracted documents and embeddings. |

## 9. Source references

This design is based on the repository's `main` branch source files: [main.py](main.py), [extract_documents.py](extract_documents.py), [chunk_documents.py](chunk_documents.py), [generate_embeddings.py](generate_embeddings.py), [validator.py](validator.py), [test_similarity_search.py](test_similarity_search.py), [objectbox-model.json](objectbox-model.json) and [requirements.txt](requirements.txt). Future architecture and production recommendations are explicitly proposals.