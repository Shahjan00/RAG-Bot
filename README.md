# RAG-Bot

This repository is a multi-tenant RAG chatbot backend built with Django, Celery, FAISS, and SentenceTransformers. It supports per-business data isolation via API keys, async PDF ingestion, embeddings, and retrieval.

Quick start (local, using docker-compose)

1. Build and start services:

```bash
docker compose build
docker compose build
docker compose up -d
```

2. Run migrations and create a superuser:

```bash
docker compose exec web python manage.py migrate
docker compose exec web python manage.py createsuperuser
```

3. Upload documents via the API or Django admin. Use the widget snippet returned by `/api/widget/snippet/` to embed the chat widget in a website.

Frontend (development)

1. Install Node dependencies and start the React dev server:

```bash
cd frontend
npm install
npm start
```

The frontend is a minimal demo that stores `api_key` in `localStorage` and posts to `/api/chat/`.

Notes
- The project requires additional system dependencies for some Python packages (faiss, unstructured). When running locally without Docker you may need to install apt packages.
- The frontend includes a minimal embeddable `static/rag/chat-widget.js`.

Full image with ML dependencies

If you need the full image with embeddings, FAISS, and document loaders, build with the full `requirements.txt`:

```bash
docker compose build --build-arg REQUIREMENTS=requirements.txt
docker compose up -d
```

Be aware the full build installs large binary packages (torch, faiss, unstructured) and may take significant time and disk space.
