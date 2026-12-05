<<<<<<< HEAD
# edgeRAG

A Python proof of concept for preparing a portable knowledge base and testing local semantic retrieval before deploying it to an Android edge device. The demonstration corpus covers the Brihadeeswarar Temple (Thanjavur) and related Chola temples. The Windows laptop represents an OEM knowledge-base preparation environment.

## Features

- Extract text from PDF pages and configured websites, preserving source metadata.
- Split documents into overlapping, tokenizer-aware chunks.
- Generate normalized 384-dimensional embeddings locally on CPU.
- Export a portable JSON knowledge base for downstream applications.
- Validate embedding dimensions, finite values and unit norms.
- Import precomputed embeddings into embedded ObjectBox and retrieve the five nearest chunks using cosine distance.

This is the retrieval portion of Edge RAG; it does not yet generate answers with an LLM or run on Android.

## Architecture at a glance

```mermaid
flowchart LR
    A[PDFs and websites] --> B[Extract text]
    B --> C[Chunk text]
    C --> D[MiniLM embeddings]
    D --> E[Knowledge base JSON]
    E --> F[ObjectBox]
    Q[Hardcoded question] --> G[MiniLM query embedding]
    G --> F
    F --> H[Top five chunks]
```

See [ARCHITECTURE.md](ARCHITECTURE.md) for the detailed design and Android handover contract.

## Technology stack

| Component | Technology |
|---|---|
| Language | Python |
| PDF extraction | PyMuPDF |
| Web extraction | Requests, BeautifulSoup4 |
| Chunking | LangChain Text Splitters, Hugging Face AutoTokenizer |
| Embeddings | Sentence Transformers, `sentence-transformers/all-MiniLM-L6-v2`, PyTorch |
| Vector database | ObjectBox 5.0.0 (pinned in requirements) |
| Index / distance | HNSW / cosine |
| Exchange format | UTF-8 JSON |

## Project structure

```text
edgeRAG/
├── documents/                  # Input PDFs
├── websites.txt                # Input URLs, one per line
├── main.py                     # Orchestrates knowledge-base generation
├── extract_documents.py        # PDF and website extraction
├── chunk_documents.py          # Token-aware splitting
├── generate_embeddings.py      # Local embedding generation
├── validator.py                # JSON integrity checks
├── test_similarity_search.py   # ObjectBox retrieval demonstration
├── requirements.txt            # Pinned Python dependencies
├── objectbox-model.json        # Persistent ObjectBox schema metadata
├── objectbox_db/               # Local database files
├── output/
│   ├── documents.json
│   ├── chunks.json
│   └── temple_knowledge_base.json
├── README.md
└── ARCHITECTURE.md
```

## Getting started (Windows PowerShell)

Install a 64-bit Python version compatible with the pinned dependencies and Git. Internet access is needed for package installation, initial model download and website extraction. Run the following from PowerShell:

```powershell
git clone https://github.com/nagumeets/edgeRAG.git
cd edgeRAG
cd edgeRAG
uv init
uv add -r requirements.txt
```

The repository does not declare a Python version; dependency installation must be verified on the target environment. A GPU is not required by the current code.

### 1. Prepare inputs

Place text-based PDFs in `documents/`. Edit `websites.txt` to list the desired page URLs, one per line. Blank lines are ignored. Use only content that you are permitted to process and redistribute.

### 2. Build the knowledge base

```powershell
python main.py
```

The pipeline creates the output directory if needed and runs extraction, chunking and embedding generation in sequence. It writes:

| Output | Contents |
|---|---|
| `output/documents.json` | Extracted PDF pages and website text |
| `output/chunks.json` | Text chunks with source metadata and IDs |
| `output/temple_knowledge_base.json` | Chunks, vectors and model metadata |

Optional paths:

```powershell
python main.py --project-dir . --output-dir output
```

The validator and search script expect the default output location; if you choose a different output directory, copy the final JSON to the default location or adjust those scripts.

### 3. Validate the JSON

Run from the repository root:

```powershell
python validator.py
```

The validator checks that the number of chunks matches the declared count, vector lengths match the declared dimensions, values are finite, and L2 norms differ from 1 by less than 0.001. Run without Python's `-O` flag so assertions remain active.

### 4. Test local similarity search

```powershell
python test_similarity_search.py
```

The script loads the existing JSON, checks model name and vector dimensions, clears the existing `TempleChunk` test records, imports the chunks, and searches using the same embedding model. **Use a disposable test database: every execution removes existing records in this entity.**

The current hardcoded question is:

```python
question = "Which deity is worshipped in the temple?"
```

Change `question` inside `main()` in `test_similarity_search.py` to test other queries. The console displays the question, query vector dimensions, record count, rank, chunk ID, source, page, cosine distance and retrieved text. Lower distance means closer vector direction. Results depend on the corpus; a top-five match is not proof of factual correctness.

Once the model is cached and the knowledge base is available, retrieval can run locally without fetching websites or calling a cloud LLM.

## Android handover (planned)

Share `output/temple_knowledge_base.json` with the Android developer. The Android app will import its records into its own ObjectBox store and create a compatible 384-dimensional cosine HNSW index. For natural-language queries it will also need a compatible MiniLM model (for example, an ONNX export), tokenizer, pooling and normalization. JSON alone is sufficient for importing document vectors, not for generating query vectors.

## Known limitations and troubleshooting

- PDF extraction assumes two equal-width columns and excludes the bottom 60 PDF points. Single-column layouts or scanned PDFs may need different extraction or OCR.
- Web extraction fetches individual HTML pages; it does not crawl sites or execute JavaScript. HTTP errors stop the pipeline.
- The current model is primarily English-oriented. Evaluate a multilingual model before supporting Tamil queries; changing models requires regenerating all document embeddings.
- The scripts are a proof of concept, not a production ingestion service. The test script is a manual retrieval demonstration, not an automated relevance benchmark.
- If model loading fails, verify connectivity/cache and dependency compatibility. If ObjectBox reports schema problems, inspect `objectbox-model.json` and use a disposable test store rather than deleting schema metadata indiscriminately.

## Roadmap

1. Evaluate retrieval quality with a fixed set of questions and expected relevant chunks.
2. Export and validate the embedding model for ONNX Runtime on Android.
3. Implement Android JSON import and ObjectBox retrieval; compare results against Python.
4. Add on-device LLM generation, source attribution and knowledge-base update/version management.

## Repository hygiene

Keep `objectbox-model.json` under version control. Consider ignoring virtual environments, `__pycache__/`, local database files and generated outputs unless deliberately publishing reproducible sample artifacts. Review source-document redistribution rights before publishing the corpus or its extracted text. No project license was visible in the reviewed repository root; establish one before distributing the code.
=======
# edgeRAG
>>>>>>> c745c2cde2b74859cf9f5198c2e2a22b59df16d3
