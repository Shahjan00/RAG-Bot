FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1


WORKDIR /app

RUN apt-get update && apt-get install -y build-essential git libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Allow selecting a lightweight requirements file at build time (default to full requirements)
ARG REQUIREMENTS=requirements.txt
COPY ${REQUIREMENTS} /app/requirements.txt
RUN pip install --no-cache-dir -r requirements.txt

# Copy source after installing deps to leverage layer cache
COPY . /app/

# collect static (if needed)
RUN python manage.py collectstatic --noinput || true

CMD ["gunicorn", "ragbot.wsgi:application", "--bind", "0.0.0.0:8000"]
