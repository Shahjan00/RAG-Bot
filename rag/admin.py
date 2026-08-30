from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from .models import Business, Document, DocumentChunk, Conversation, User, Chatbot, Message, AIUsage


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = ("email", "first_name", "last_name", "role", "business", "is_staff")
    list_filter = ("role", "is_staff", "is_superuser")
    search_fields = ("email", "first_name", "last_name")
    ordering = ("email",)
    
    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Personal info", {"fields": ("first_name", "last_name", "role", "business")}),
        ("Permissions", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Important dates", {"fields": ("last_login", "date_joined")}),
    )


@admin.register(Business)
class BusinessAdmin(admin.ModelAdmin):
	list_display = ("id", "name", "api_key", "plan", "created_at")
	readonly_fields = ("api_key", "created_at")
	list_filter = ("plan",)


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
	list_display = ("id", "title", "business", "processing_status", "uploaded_at")
	list_filter = ("processing_status", "business")
	readonly_fields = ("extracted_text", "processing_error", "uploaded_at")


@admin.register(DocumentChunk)
class DocumentChunkAdmin(admin.ModelAdmin):
	list_display = ("id", "document", "chunk_index", "created_at")
	search_fields = ("chunk_text",)


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
	list_display = ("id", "business", "chatbot", "question", "status", "created_at")
	list_filter = ("status", "business", "chatbot")
	readonly_fields = ("created_at",)


@admin.register(Chatbot)
class ChatbotAdmin(admin.ModelAdmin):
	list_display = ("id", "name", "business", "model", "is_active", "created_at")
	list_filter = ("is_active", "business", "model")
	readonly_fields = ("public_key", "created_at", "updated_at")


@admin.register(Message)
class MessageAdmin(admin.ModelAdmin):
	list_display = ("id", "conversation", "role", "created_at")
	list_filter = ("role",)


@admin.register(AIUsage)
class AIUsageAdmin(admin.ModelAdmin):
	list_display = ("id", "business", "model", "total_tokens", "created_at")
	list_filter = ("model", "business")
	readonly_fields = ("created_at",)
