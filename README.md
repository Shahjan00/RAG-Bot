# RAGBot

Build a support chatbot from your own documents and embed it on a website. Upload a shipping policy, for example, and visitors can ask how long delivery takes. The dashboard shows conversations, document status, and token usage.

[Quick start](#quick-start) · [Try the widget](#try-the-widget) · [Development](#development) · [Deploy to Azure](docs/azure.md)

## How it works

1. **Index documents.** FastAPI extracts text from TXT, PDF, and DOCX files. Sentence Transformers embeds overlapping passages locally and FAISS indexes them by business.
2. **Answer questions.** The chat API retrieves relevant passages and sends them to Gemini with the question, chatbot instructions, and recent conversation context.
3. **Publish a widget.** Each chatbot has its own public key and a script you can paste into a website. Bots in the same business share a document collection.

Only upload material suitable for your chatbot’s audience. Questions and selected passages go to Gemini. The application stores uploaded files, extracted text, and conversation records.

## Quick start

You need Docker with Compose and a [Gemini API key](https://aistudio.google.com/apikey). Run these commands from the repository root.

```bash
cp -n .env.example .env
openssl rand -hex 32
```

Edit `.env`. Paste the generated value into `SECRET_KEY`, set `GEMINI_API_KEY`, and set `CHAT_MODEL` to a Gemini model ID available to your account. Keep this file private.

```bash
docker compose up --build -d
docker compose logs -f api
```

Open [RAGBot](http://localhost:8000), [API docs](http://localhost:8000/docs), or the [health endpoint](http://localhost:8000/health). The first build installs CPU PyTorch. The first upload downloads the embedding model from Hugging Face and can take longer than later uploads.

Compose runs the dashboard and API on port 8000 with Redis on the internal network. It overrides `DATABASE_URL` and `REDIS_URL` and keeps SQLite, uploads, indexes, and the model cache in the `ragbot-data` volume. Stop with `docker compose down`. Adding `-v` deletes that volume.

## Try the widget

1. Register with a business name. In **Documents**, upload [shipping.txt](seed_docs/shipping.txt) and wait for `completed`.
2. In **Chatbots**, create a bot with **Server default** selected. Choose **Copy snippet**.
3. Paste the snippet before `</body>` in a local copy of [test.html](test.html). Open that page and ask **How long does shipping take inside India?** The sample policy says **3 to 5 days**.
4. Check **Conversations** in the dashboard. For a live website, copy a fresh snippet from your deployed HTTPS app.

You can also call the chat endpoint directly. Replace the example key with the snippet’s `data-public-key`.

```bash
curl -fsS http://localhost:8000/api/chat/ \
  -H 'Content-Type: application/json' \
  -H 'X-Public-Key: YOUR_BOT_PUBLIC_KEY' \
  -d '{"question":"How long does shipping take inside India?","top_k":5}'
```

Keep business API keys, signing secrets, and Gemini credentials on the server. The public widget endpoint accepts cross-origin requests. Its responses omit raw retrieved passages.

## Development

Use Python 3.13 and Node.js 22. Set up `.env` as above and stop Compose to free port 8000. These commands target Linux with CPU PyTorch.

```bash
python3.13 -m venv .venv
source .venv/bin/activate
python -m pip install --index-url https://download.pytorch.org/whl/cpu torch==2.16.0
python -m pip install -r requirements.txt
python -m uvicorn app.main:app --reload
```

In another terminal, start the React development server. It proxies API requests to FastAPI.

```bash
cd frontend
npm ci
npm start
```

Open [localhost:3000](http://localhost:3000). Native development uses `ragbot.db` and `data/` by default, separate from Compose. A blank `REDIS_URL` enables the in-memory cache. A missing or placeholder `SECRET_KEY` generates a temporary key, so sessions expire on restart.

### Tests and production build

From the repository root with the virtual environment active, run the following checks.

```bash
(cd frontend && CI=true npm test -- --watchAll=false --runInBand && npm run build)
python -m pytest -q
```

Tests use temporary storage and mock model calls. Restart FastAPI after building the frontend to serve the compiled dashboard at `/`. Without a build, the root returns API status JSON. [GitHub Actions](.github/workflows/ci.yml) also builds the container and checks the dashboard, widget, and health endpoint.

## Deployment

Follow the [Azure App Service guide](docs/azure.md) to publish a single container with PostgreSQL and persistent file storage. Review registration access and usage limits before exposing the app publicly. Anyone who can register can create a business and consume your model quota.
