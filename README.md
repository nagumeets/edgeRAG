# edgeRAG

A Python proof of concept for preparing a portable knowledge base and testing local semantic retrieval and answer generation on Windows. The demonstration corpus covers the Brihadeeswarar Temple (Thanjavur) and related Chola temples. The Windows laptop represents an OEM knowledge-base preparation environment for a planned Android deployment.

## Features

- Extract text from PDF pages and configured websites, preserving source metadata.
- Split documents into overlapping, tokenizer-aware chunks.
- Generate normalized 384-dimensional embeddings locally on CPU.
- Export a portable JSON knowledge base for downstream applications.
- Validate embedding dimensions, finite values and unit norms.
- Import precomputed embeddings into embedded ObjectBox and retrieve the five nearest chunks using cosine distance.

- Generate an answer locally with Qwen3 1.7B through Ollama and print it below the ranked search results.

## Architecture at a glance

```mermaid
flowchart LR
    A[PDFs and websites] --> B[Extract text]
    B --> C[Chunk text]
    C --> D[MiniLM embeddings]
    D --> E[Knowledge base JSON]
    E --> F[ObjectBox]
    Q[Question] --> G[MiniLM query embedding]
    G --> F
    F --> H[Top five chunks]
    Q --> L[Qwen3 1.7B via Ollama]
    H --> L
    L --> A[Terminal answer]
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
| Local answer generation | Ollama, `qwen3:1.7b` |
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
├── test_similarity_search.py   # ObjectBox retrieval and local answer generation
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

### 4. Set up Qwen3 1.7B in Ollama

Install [Ollama for Windows](https://ollama.com/download/windows) and open it. In PowerShell, download the model and start an interactive session to verify it works.

```powershell
ollama pull qwen3:1.7b
ollama run qwen3:1.7b
```

Type a question at the Ollama prompt to try the model. Enter `/bye` to return to PowerShell and leave the Ollama app running for the Python script.

### 5. Test similarity search and local answer generation

```powershell
python test_similarity_search.py
python test_similarity_search.py "Who built the Thanjavur Big Temple?"
```

The script loads the existing JSON, checks model name and vector dimensions, clears the existing `TempleChunk` test records, imports the chunks, and searches using the same embedding model. **Use a disposable test database: every execution removes existing records in this entity.**

The default question is “Which deity is worshipped in the temple?” The script uses `qwen3:1.7b` by default. Pass `--llm-model` followed by another installed model tag to select a different model.

The console displays the ranked chunks with their sources, pages, cosine distances and text. The script sends the question and numbered excerpts to Ollama at `http://127.0.0.1:11434/api/chat`. It asks for an answer based on the excerpts with citations such as `[1]` and prints the answer below the search results. Compare the citations with the displayed excerpts when checking an answer.

Once the models are downloaded and the knowledge base is available, retrieval and generation run locally.

## Android handover (planned)

Share `output/temple_knowledge_base.json` with the Android developer. The Android app will import its records into its own ObjectBox store and create a compatible 384-dimensional cosine HNSW index. For natural-language queries it will also need a compatible MiniLM model (for example, an ONNX export), tokenizer, pooling and normalization. JSON alone is sufficient for importing document vectors, not for generating query vectors.

## Known limitations and troubleshooting

- PDF extraction assumes two equal-width columns and excludes the bottom 60 PDF points. Single-column layouts or scanned PDFs may need different extraction or OCR.
- Web extraction fetches individual HTML pages; it does not crawl sites or execute JavaScript. HTTP errors stop the pipeline.
- The MiniLM embedding model is primarily English-oriented. Evaluate a multilingual embedding model before supporting Tamil queries. Changing the embedding model requires regenerating all document embeddings.
- The test script is a manual demonstration of retrieval and answer generation.
- If the script cannot reach Ollama, open the Ollama app. If the model is unavailable, run `ollama pull qwen3:1.7b`.
- If model loading fails, verify connectivity/cache and dependency compatibility. If ObjectBox reports schema problems, inspect `objectbox-model.json` and use a disposable test store rather than deleting schema metadata indiscriminately.

## Roadmap

1. Evaluate retrieval quality with a fixed set of questions and expected relevant chunks.
2. Export and validate the embedding model for ONNX Runtime on Android.
3. Implement Android JSON import and ObjectBox retrieval; compare results against Python.
4. Add on-device LLM generation and source attribution on Android, along with knowledge-base versioning and updates.

## Repository hygiene

Keep `objectbox-model.json` under version control. Consider ignoring virtual environments, `__pycache__/`, local database files and generated outputs unless deliberately publishing reproducible sample artifacts. Review source-document redistribution rights before publishing the corpus or its extracted text. No project license was visible in the reviewed repository root; establish one before distributing the code.
