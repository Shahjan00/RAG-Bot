from django.db import transaction
from rest_framework import serializers
from django.contrib.auth import authenticate
from django.contrib.auth.password_validation import validate_password
from rest_framework.authtoken.models import Token

from .models import Document, Conversation, Business, Chatbot, User, Message
from .services.rag_pipeline import get_allowed_extensions_text, is_supported_file


class UserRegistrationSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True, required=True)
    business_name = serializers.CharField(required=False)
    
    class Meta:
        model = User
        fields = ['email', 'password', 'password_confirm', 'business_name', 'first_name', 'last_name']
    
    def validate(self, attrs):
        if attrs['password'] != attrs['password_confirm']:
            raise serializers.ValidationError({"password": "Password fields didn't match."})
        return attrs
    
    def create(self, validated_data):
        validated_data.pop('password_confirm')
        business_name = validated_data.pop('business_name', None)
        
        # Create business if provided
        business = None
        if business_name:
            business = Business.objects.create(name=business_name)
        
        user = User.objects.create_user(
            username=validated_data['email'],
            email=validated_data['email'],
            password=validated_data['password'],
            first_name=validated_data.get('first_name', ''),
            last_name=validated_data.get('last_name', ''),
            business=business
        )
        return user


class UserLoginSerializer(serializers.Serializer):
    email = serializers.EmailField(required=True)
    password = serializers.CharField(required=True)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ['id', 'email', 'first_name', 'last_name', 'role', 'business']
        read_only_fields = ['id', 'role', 'business']


class BusinessSerializer(serializers.ModelSerializer):
    class Meta:
        model = Business
        fields = ["id", "name", "api_key", "plan", "max_documents", "max_tokens_per_month", "max_chatbots", "created_at"]
        read_only_fields = ["id", "api_key", "created_at"]


class ChatbotSerializer(serializers.ModelSerializer):
    class Meta:
        model = Chatbot
        fields = [
            "id", "business", "name", "description", "welcome_message", 
            "system_instructions", "fallback_response", "public_key", 
            "model", "temperature", "max_response_length", "show_sources", 
            "is_active", "created_at", "updated_at"
        ]
        read_only_fields = ["id", "business", "public_key", "created_at", "updated_at"]
        extra_kwargs = {
            "business": {"required": False, "read_only": True},
        }

    def validate_model(self, value):
        return Chatbot.normalize_model_name(value)

    def create(self, validated_data):
        validated_data["model"] = Chatbot.normalize_model_name(validated_data.get("model"))
        return super().create(validated_data)

    def update(self, instance, validated_data):
        if "model" in validated_data:
            validated_data["model"] = Chatbot.normalize_model_name(validated_data.get("model"))
        return super().update(instance, validated_data)


class DocumentUploadSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = [
            "id",
            "business",
            "title",
            "uploaded_file",
            "extracted_text",
            "processing_status",
            "processing_error",
            "uploaded_at",
        ]
        read_only_fields = ["id", "extracted_text", "processing_status", "processing_error", "uploaded_at"]
        extra_kwargs = {
            "business": {"required": False},
            "title": {"required": False},
        }

    def validate_uploaded_file(self, value):
        if not is_supported_file(value.name):
            raise serializers.ValidationError(
                f"Unsupported file type. Allowed types: {get_allowed_extensions_text()}."
            )
        return value

    def create(self, validated_data):
        document = Document.objects.create(
            extracted_text="",
            processing_status=Document.STATUS_PENDING,
            processing_error="",
            **validated_data,
        )
        
        return document


class QuestionSearchSerializer(serializers.Serializer):
    question = serializers.CharField()
    top_k = serializers.IntegerField(required=False, min_value=1, max_value=20, default=5)


class ChatRequestSerializer(serializers.Serializer):
    question = serializers.CharField()
    top_k = serializers.IntegerField(required=False, min_value=1, max_value=20, default=5)


class ConversationSerializer(serializers.ModelSerializer):
    messages = serializers.SerializerMethodField()
    
    class Meta:
        model = Conversation
        fields = ["id", "business", "chatbot", "session_id", "question", "answer", "results", "status", "messages", "created_at"]
        read_only_fields = ["id", "created_at"]
    
    def get_messages(self, obj):
        messages = Message.objects.filter(conversation=obj).order_by('created_at')
        return MessageSerializer(messages, many=True).data


class MessageSerializer(serializers.ModelSerializer):
    class Meta:
        model = Message
        fields = ["id", "role", "content", "created_at"]
        read_only_fields = ["id", "created_at"]


class DocumentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Document
        fields = ["id", "business", "title", "uploaded_file", "processing_status", "processing_error", "uploaded_at"]
        read_only_fields = ["id", "processing_status", "processing_error", "uploaded_at"]
