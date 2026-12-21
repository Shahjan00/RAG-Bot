# RAGBot · Document-based customer support

RAGBot turns a business’s policies, FAQs, and product guides into a chatbot that customers can use on its website. A support team can upload documents, configure a bot, and review conversations and token usage from a React dashboard.

The core is a **retrieval-augmented generation (RAG)** pipeline. It searches the business’s documents for passages relevant to a question, then gives those passages to Gemini to write an answer. Updating a policy means updating the document index without retraining the model.

[Architecture](#architecture) · [Retrieval example](#retrieval-example) · [Run locally](#run-locally) · [Evaluation](#evaluation) · [Code guide](#code-guide)

## What can it answer?

Consider a store with two refund windows. A customer asks a question that requires both rules from the [sample policy](seed_docs/policy.txt).

> **Customer** — What is the refund window for normal and damaged products?
>
> **Expected answer** — You can request a refund within 30 days of purchase. If the product arrived damaged, you can return it within 7 days for a full refund.

The distinction matters. An answer that mentions only the 30-day window could mislead someone with a damaged item. This example is also a test case in the [evaluation set](evals/questions.json).

## Architecture

```mermaid
flowchart LR
    subgraph Indexing
        A[PDF, DOCX, TXT] --> B[Extract and split text]
        B --> C[MiniLM embeddings]
        C --> D[(FAISS index per business)]
    end
    subgraph Chat
        E[Website widget] --> F[FastAPI chat endpoint]
        F --> G[Embed question]
        G --> H[Retrieve top passages]
        H --> I[Build prompt with recent dialogue]
        I --> J[Gemini]
        J --> K[Answer]
    end
    D --> H
    K --> E
    F --> L[(Conversations and token usage)]
    L --> M[React dashboard]
```

### Engineering decisions

| Component | Implementation and rationale |
| --- | --- |
| Document processing | Extract text with pypdf, python-docx, or a UTF-8 reader. Split recursively into chunks of up to 500 characters with 50 characters of overlap to preserve context near boundaries. |
| Semantic search | Sentence Transformers runs `all-MiniLM-L6-v2` locally. It produces normalized 384-dimensional vectors, so FAISS inner product scores correspond to cosine similarity. |
| Business separation | Each business has its own FAISS index and passage metadata. Its bots share that knowledge base and can use different instructions, models, and response settings. |
| Follow-up questions | For a follow-up of eight words or fewer, the retriever combines it with the previous question. The generation prompt can include up to six prior exchanges. |
| Caching | Redis or an in-memory cache stores answers for one hour by business, bot, and question. Requests with conversation history bypass the cache. |
| Application layer | FastAPI and SQLAlchemy manage users, documents, chatbots, and usage records. The React dashboard uses JWT authentication. The JavaScript widget uses a public bot key. |

Embedding runs locally. Gemini receives the question, retrieved passages, and relevant conversation history. Only upload information appropriate for the bot’s audience.

## Retrieval example

For the refund question above, a local run with the default embedding model ranked the four [sample documents](seed_docs/) as follows. Each document fit into one chunk.

| Rank | Document | Cosine similarity |
| --- | --- | ---: |
| 1 | [Refund policy](seed_docs/policy.txt) | 0.606 |
| 2 | [Customer support](seed_docs/support.txt) | 0.188 |
| 3 | [Pricing](seed_docs/pricing.txt) | 0.124 |
| 4 | [Shipping](seed_docs/shipping.txt) | 0.039 |

The correct policy ranked first. The default `top_k=5` still sends all four passages to Gemini for this small collection. A useful next experiment is to compare smaller values of `top_k` on questions that need one document versus questions that need several. Similarity scores measure how closely text matches the query. They do not establish whether the answer is correct.

## Run locally

### 1. Configure the app

Install Docker with Compose and get a [Gemini API key](https://aistudio.google.com/apikey). From the repository root, create your local configuration and generate a signing secret.

```bash
cp -n .env.example .env
openssl rand -hex 32
```

In `.env`, set `SECRET_KEY` to the generated value, add `GEMINI_API_KEY`, and choose a `CHAT_MODEL` available to your account. Keep this file private.

### 2. Start RAGBot

```bash
docker compose up --build -d
docker compose logs -f api
```

Open the [dashboard](http://localhost:8000) or explore the [interactive API docs](http://localhost:8000/docs). The first upload downloads the embedding model from Hugging Face. Compose runs Redis and stores SQLite, uploads, indexes, and the model cache in a named volume. Stop the services with `docker compose down`.

### 3. Try the refund example

1. Register with a business name. Open **Documents** and upload the four TXT files from [seed_docs](seed_docs/). Wait for each file to show `completed`.
2. In **Chatbots**, create a bot using **Server default** and select **Copy snippet**.
3. Paste the snippet before `</body>` in a local copy of [test.html](test.html). Open the page in your browser and ask the refund question.
4. Try a follow-up such as **What if it arrived damaged?** Then inspect **Conversations** in the dashboard.

To test the same bot directly, replace `YOUR_BOT_PUBLIC_KEY` with the snippet’s `data-public-key` value.

```bash
curl -fsS http://localhost:8000/api/chat/ \
  -H 'Content-Type: application/json' \
  -H 'X-Public-Key: YOUR_BOT_PUBLIC_KEY' \
  -d '{"question":"What is the refund window for normal and damaged products?","top_k":5}'
```

## Development without Docker

Use Python 3.13 and Node.js 22. Configure `.env` as above and stop Compose to free port 8000. These commands use CPU PyTorch on Linux.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.16.0
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

In another terminal, start the React development server.

```bash
cd frontend
npm ci
npm start
```

Open [localhost:3000](http://localhost:3000). React proxies API requests to FastAPI. This setup uses a separate local SQLite database and `data/` directory. Leave `REDIS_URL` blank to use the in-memory cache.

## Evaluation

The [evaluation set](evals/questions.json) contains **21 questions** across three categories.

| Category | Cases | What it checks |
| --- | ---: | --- |
| Multiple facts | 7 | Can the answer combine related rules, such as both refund windows? |
| Edge cases | 6 | Can the model apply a cutoff to a specific order amount or purchase date? |
| Missing information | 8 | Does the bot acknowledge missing details, such as an undocumented warranty period? |

The [evaluation script](evals/run_evals.py) records each answer, latency, token count, and keyword match. It checks for all required keywords or any accepted phrase, depending on the question. A response can contain the expected terms and still apply a rule incorrectly. Review the answers alongside the scores.

The [saved results](evals/results.json) cover an earlier 12-question set. They provide examples of recorded responses and timings. The current 21-question set requires a fresh run.

### Run the evaluation

With the Python environment active, run the commands below from the repository root. They create a fresh database and index so the seed script can use business ID 1 without changing your workspace. The evaluation makes live Gemini requests, may incur charges, and overwrites `evals/results.json`.

```bash
(
  set -e
  workdir=$(mktemp -d)
  export DATABASE_URL="sqlite:///$workdir/eval.db"
  export FAISS_DIR="$workdir/faiss"
  export UPLOAD_DIR="$workdir/uploads"
  python scripts/seed_docs.py
  python evals/run_evals.py
)
```

### Run automated tests

The backend workflow test exercises registration, upload, FAISS search, cached responses, and public versus private chat access with mocked model calls. Frontend tests cover session restoration, expiry, and dashboard errors.

```bash
python -m pytest -q
(cd frontend && CI=true npm test -- --watchAll=false --runInBand)
```

## Code guide

| Where to look | What to explore |
| --- | --- |
| [Document ingestion](app/routers/documents.py) · [Chunking](app/services/chunking.py) | How uploaded files become searchable passages |
| [Embeddings](app/services/embeddings.py) · [Vector store](app/services/vector_store.py) | How vectors are normalized, stored, searched, and removed |
| [RAG pipeline](app/services/rag.py) · [Gemini client](app/services/llm.py) | How retrieval, conversation context, and instructions shape an answer |
| [Chat API](app/routers/chat.py) · [Widget](app/static/chat-widget.js) | How a website starts a session and receives replies |
| [Dashboard](frontend/src/pages/Dashboard.js) · [Usage metrics](app/services/metrics.py) | How a business manages its bots and reviews usage |

## Current limitations

- **Unanswerable questions.** Retrieval has no minimum similarity threshold. An unrelated question can still return passages, so the model must recognize when evidence is missing.
- **Document formats.** PDF extraction needs a text layer. Scanned pages require OCR before upload.
- **Index updates.** FAISS indexes and metadata live in separate files. Concurrent writes need coordination before scaling to multiple workers.
