import uuid

from django.contrib.auth.models import AbstractUser
from django.db import models


def generate_api_key():
    return uuid.uuid4().hex


class User(AbstractUser):
    ROLE_ADMIN = "admin"
    ROLE_STAFF = "staff"
    
    ROLE_CHOICES = [
        (ROLE_ADMIN, "Admin"),
        (ROLE_STAFF, "Staff"),
    ]
    
    role = models.CharField(max_length=20, choices=ROLE_CHOICES, default=ROLE_ADMIN)
    business = models.ForeignKey("Business", on_delete=models.CASCADE, related_name="users", null=True, blank=True)
    
    def __str__(self):
        return f"{self.email} ({self.get_role_display()})"


class Business(models.Model):
    name = models.CharField(max_length=255)
    api_key = models.CharField(max_length=32, unique=True, default=generate_api_key, editable=False)
    created_at = models.DateTimeField(auto_now_add=True)
    
    # Subscription
    PLAN_FREE = "free"
    PLAN_PRO = "pro"
    PLAN_BUSINESS = "business"
    
    PLAN_CHOICES = [
        (PLAN_FREE, "Free"),
        (PLAN_PRO, "Pro"),
        (PLAN_BUSINESS, "Business"),
    ]
    
    plan = models.CharField(max_length=20, choices=PLAN_CHOICES, default=PLAN_FREE)
    
    # Usage limits
    max_documents = models.IntegerField(default=50)
    max_tokens_per_month = models.IntegerField(default=10000)
    max_chatbots = models.IntegerField(default=1)
    
    def __str__(self):
        return self.name


class Document(models.Model):
    STATUS_PENDING = "pending"
    STATUS_PROCESSING = "processing"
    STATUS_COMPLETED = "completed"
    STATUS_FAILED = "failed"

    STATUS_CHOICES = [
        (STATUS_PENDING, "Pending"),
        (STATUS_PROCESSING, "Processing"),
        (STATUS_COMPLETED, "Completed"),
        (STATUS_FAILED, "Failed"),
    ]

    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="documents",
    )
    title = models.CharField(max_length=255)
    uploaded_file = models.FileField(upload_to="documents/")
    extracted_text = models.TextField(blank=True)
    processing_status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default=STATUS_PENDING,
    )
    processing_error = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.title


class DocumentChunk(models.Model):
    document = models.ForeignKey(
        Document,
        on_delete=models.CASCADE,
        related_name="chunks",
    )
    chunk_index = models.PositiveIntegerField()
    chunk_text = models.TextField()
    embedding = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.document.title} - Chunk {self.chunk_index}"


class Conversation(models.Model):
    business = models.ForeignKey(
        Business,
        on_delete=models.CASCADE,
        related_name="conversations",
    )
    chatbot = models.ForeignKey(
        "Chatbot",
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="conversations",
    )
    session_id = models.CharField(max_length=255, blank=True, null=True)
    question = models.TextField()
    answer = models.TextField()
    results = models.JSONField(blank=True, null=True)
    status = models.CharField(max_length=20, default="completed")
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Conversation {self.id} for {self.business.name}"


class Chatbot(models.Model):
    business = models.ForeignKey(
        Business, on_delete=models.CASCADE, related_name="chatbots"
    )
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    welcome_message = models.TextField(default="Hello! How can I help you today?")
    system_instructions = models.TextField(
        default="You are a helpful assistant for question answering over business documents. Answer the question using only the context provided. If the context does not contain the answer, say you do not know."
    )
    fallback_response = models.TextField(default="I'm sorry, I couldn't find information about that in the documents.")
    public_key = models.CharField(max_length=64, unique=True, editable=False, default=generate_api_key)
    model = models.CharField(max_length=255, default="gemini-3.6-flash")
    temperature = models.FloatField(default=0.0)
    max_response_length = models.IntegerField(default=1000)
    show_sources = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    @staticmethod
    def normalize_model_name(model_name):
        if not model_name:
            return "gemini-3.6-flash"

        cleaned = str(model_name).strip().replace("models/", "")
        if cleaned.startswith("gemini-3"):
            return cleaned
        if cleaned.startswith("gemini-"):
            return "gemini-3.6-flash"
        return "gemini-3.6-flash"

    def save(self, *args, **kwargs):
        self.model = self.normalize_model_name(self.model)
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.business.name})"


class Message(models.Model):
    ROLE_USER = "user"
    ROLE_ASSISTANT = "assistant"
    ROLE_SYSTEM = "system"

    ROLE_CHOICES = [
        (ROLE_USER, "User"),
        (ROLE_ASSISTANT, "Assistant"),
        (ROLE_SYSTEM, "System"),
    ]

    conversation = models.ForeignKey(
        Conversation, on_delete=models.CASCADE, related_name="messages"
    )
    role = models.CharField(max_length=20, choices=ROLE_CHOICES)
    content = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.role}: {self.content[:40]}"


class AIUsage(models.Model):
    business = models.ForeignKey(Business, on_delete=models.CASCADE, related_name="usage")
    conversation = models.ForeignKey(
        Conversation, on_delete=models.SET_NULL, null=True, blank=True, related_name="usages"
    )
    model = models.CharField(max_length=255, blank=True)
    input_tokens = models.IntegerField(null=True, blank=True)
    output_tokens = models.IntegerField(null=True, blank=True)
    total_tokens = models.IntegerField(null=True, blank=True)
    estimated_cost = models.DecimalField(max_digits=12, decimal_places=6, null=True, blank=True)
    raw_response = models.JSONField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Usage {self.id} for {self.business.name}"

    # Ensure vectors are removed from the vector store when a Document is deleted.
from django.db.models.signals import pre_delete
from django.dispatch import receiver
from .services.vector_store import delete_document_vectors


@receiver(pre_delete, sender=Document)
def _remove_vectors_before_document_delete(sender, instance, **kwargs):
    try:
        delete_document_vectors(instance)
    except Exception:
        pass
