#!/bin/bash

# Setup script for RAG-Bot local development environment
# This script helps configure the necessary environment variables for venv usage

echo "Setting up RAG-Bot local environment..."

# Check if .env exists, if not create from example
if [ ! -f .env ]; then
    echo "Creating .env file for local development..."
    cat > .env << EOF
# Django Settings
DJANGO_SECRET_KEY=django-insecure-local-dev-$(openssl rand -hex 32)
DJANGO_DEBUG=True

# Database Settings (using SQLite for local development)
USE_SQLITE=True
POSTGRES_DB=ragbot_db
POSTGRES_USER=raguser
POSTGRES_PASSWORD=PostgresPass#1
POSTGRES_HOST=localhost
POSTGRES_PORT=5432

# Gemini API Settings
GEMINI_API_KEY=your_gemini_api_key_here
GEMINI_CHAT_MODEL=gemini-2.5-flash
GEMINI_EMBEDDING_MODEL=text-embedding-004

# Celery Settings (using Redis)
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# CORS Settings
CORS_ALLOWED_ORIGINS=http://127.0.0.1:3000,http://localhost:3000
EOF
    echo "Created .env file. Please edit it and add your GEMINI_API_KEY."
else
    echo ".env file already exists."
fi

echo ""
echo "Setup complete. Please ensure:"
echo "1. You have added your GEMINI_API_KEY to the .env file"
echo "2. Redis is running for Celery (or set USE_SQLITE=True and skip Celery for basic testing)"
echo "3. Your venv is activated and dependencies are installed"
echo ""
echo "To install dependencies:"
echo "  source venv/bin/activate"
echo "  pip install -r requirements.txt"
echo ""
echo "To run migrations:"
echo "  python manage.py migrate"
echo ""
echo "To create a superuser:"
echo "  python manage.py createsuperuser"
echo ""
echo "To start the Django server:"
echo "  python manage.py runserver"
echo ""
echo "To start Celery worker (in separate terminal):"
echo "  celery -A ragbot worker --loglevel=info"
