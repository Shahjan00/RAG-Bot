# RAGBot - B2B Multi-Tenant RAG SaaS Platform

A complete AI-powered chatbot platform that lets businesses train chatbots on their own documents with proper multi-tenant isolation, analytics, and embeddable widgets.

## Features

### Core Functionality
- **Multi-Tenant Architecture**: Complete data isolation between businesses
- **Document Processing**: Upload PDFs, Word docs, Excel, PowerPoint with automatic text extraction
- **AI-Powered Chat**: RAG (Retrieval-Augmented Generation) using OpenAI GPT models
- **Vector Search**: FAISS-based semantic search with SentenceTransformers embeddings
- **Source Attribution**: Chat responses show which documents were used

### Business Dashboard
- **Overview**: Real-time statistics on documents, conversations, and token usage
- **Knowledge Base**: Upload, manage, and track document processing status
- **Conversations**: View complete chat history and customer interactions
- **Chatbot Configuration**: Customize personality, system instructions, and behavior
- **AI Usage Analytics**: Track token consumption, costs, and usage trends
- **Integration**: Get embed codes for website integration

### Authentication & Security
- User registration and login with token-based authentication
- Role-based access control (Admin/Staff)
- Business-level data isolation
- API key management

### Subscription Management
- Free, Pro, and Business plans
- Configurable usage limits (documents, tokens, chatbots)
- Usage quota tracking

## Tech Stack

**Backend:**
- Django 4.2 + Django REST Framework
- PostgreSQL
- Celery + Redis for async processing
- LangChain for document processing
- FAISS for vector search
- SentenceTransformers for embeddings
- OpenAI API for LLM

**Frontend:**
- React 18
- React Router
- Axios for API calls
- Lucide React for icons
- Tailwind CSS styling

**Infrastructure:**
- Docker & Docker Compose
- Nginx (production)

## Quick Start

### Prerequisites
- Docker and Docker Compose
- OpenAI API Key

### 1. Clone and Setup

```bash
cd RAG-Bot
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY
```

### 2. Build and Start Services

```bash
docker-compose build
docker-compose up -d
```

### 3. Run Migrations

```bash
docker-compose exec web python manage.py makemigrations
docker-compose exec web python manage.py migrate
```

### 4. Create Superuser (Optional)

```bash
docker-compose exec web python manage.py createsuperuser
```

### 5. Start Frontend (Development)

```bash
cd frontend
npm install
npm start
```

The frontend will be available at `http://localhost:3000` and the backend API at `http://localhost:8000`.

## Usage

### 1. Sign Up
- Visit `http://localhost:3000`
- Click "Get Started Free"
- Create an account (optionally create a business during signup)

### 2. Upload Documents
- Go to Dashboard → Documents
- Upload PDFs, Word docs, or other supported formats
- Documents are processed automatically in the background

### 3. Configure Chatbot
- Go to Dashboard → Chatbot
- Create a new chatbot
- Customize:
  - Name and description
  - Welcome message
  - System instructions
  - Model (GPT-4o, GPT-4, etc.)
  - Temperature
  - Source attribution

### 4. Integrate Chatbot
- Go to Dashboard → Integration
- Copy the embed script
- Paste it into your website's HTML

### 5. Monitor Usage
- Dashboard → Overview for real-time stats
- Dashboard → AI Usage for detailed analytics
- Dashboard → Conversations to view customer interactions

## API Endpoints

### Authentication
- `POST /api/auth/register/` - User registration
- `POST /api/auth/login/` - User login
- `POST /api/auth/logout/` - User logout
- `GET /api/auth/profile/` - Get user profile

### Dashboard
- `GET /api/dashboard/stats/` - Overview statistics
- `GET /api/dashboard/usage/` - AI usage analytics

### Chatbots
- `GET /api/chatbots/` - List chatbots
- `POST /api/chatbots/` - Create chatbot
- `GET /api/chatbots/{id}/` - Get chatbot details
- `PUT /api/chatbots/{id}/` - Update chatbot
- `DELETE /api/chatbots/{id}/` - Delete chatbot

### Documents
- `POST /api/documents/upload/` - Upload document
- `GET /api/documents/` - List documents
- `DELETE /api/documents/` - Delete document

### Conversations
- `GET /api/conversations/` - List conversations
- `GET /api/conversations/{id}/` - Get conversation details

### Public Widget API
- `POST /api/chat/` - Chat endpoint (uses X-API-Key or X-Public-Key header)
- `GET /api/widget/snippet/` - Get embed code

## Multi-Tenant Security

The platform implements strict multi-tenant isolation:

1. **Database Level**: All queries are scoped to the authenticated user's business
2. **Vector Search**: FAISS indexes are built per-business, ensuring no cross-tenant data leakage
3. **API Authentication**: Business API keys and chatbot public keys are validated on every request
4. **User Authorization**: Users can only access their own business data

## Development

### Backend Development

```bash
# Run backend with hot reload
docker-compose up web

# Run Celery worker
docker-compose up worker

# Run tests
docker-compose exec web python manage.py test

# Create migrations
docker-compose exec web python manage.py makemigrations

# Apply migrations
docker-compose exec web python manage.py migrate
```

### Frontend Development

```bash
cd frontend
npm install
npm start
```

### Production Deployment

1. Set environment variables in `.env`
2. Use a secure `DJANGO_SECRET_KEY`
3. Configure proper database backups
4. Set up SSL/HTTPS
5. Use a production WSGI server (Gunicorn is configured)
6. Set up monitoring and logging

## Troubleshooting

### Documents not processing
- Check Celery worker is running: `docker-compose logs worker`
- Verify OpenAI API key is set
- Check document format is supported

### Chatbot not responding
- Verify chatbot is set to "active"
- Check business has documents uploaded
- Verify OpenAI API key has credits
- Check token quota hasn't been exceeded

### Frontend can't connect to backend
- Ensure backend is running on port 8000
- Check CORS settings if deploying separately
- Verify API base URL in frontend

## License

Proprietary - All rights reserved

## Support

For issues and questions, please contact support.
