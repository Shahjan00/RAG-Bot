import logging

from django.templatetags.static import static
from rest_framework import status, permissions
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.generics import ListCreateAPIView, RetrieveUpdateDestroyAPIView
from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token

from .models import Business, Conversation, User, Chatbot
from .serializers import (
    ChatRequestSerializer,
    DocumentUploadSerializer,
    QuestionSearchSerializer,
    ConversationSerializer,
    UserRegistrationSerializer,
    UserLoginSerializer,
    UserSerializer,
    BusinessSerializer,
    DocumentSerializer,
    ChatbotSerializer,
)
from .authentication import BusinessAPIKeyAuthentication
from .models import Document
from django.db import transaction
from django.conf import settings
import uuid
from .services.ai_insights import generate_chat_answer
from .services.vector_store import search_similar_chunks
from .tasks import process_document_upload


class DocumentUploadView(APIView):
    parser_classes = [MultiPartParser, FormParser]
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        business = getattr(request.user, "business", None)
        if not business:
            return Response(
                {"detail": "No business associated with user"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        uploaded_file = request.data.get("uploaded_file")
        serializer = DocumentUploadSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        document = serializer.save(
            business=business,
            title=request.data.get("title") or getattr(uploaded_file, "name", "Untitled document"),
        )

        # Trigger Celery task for document processing. In local/dev mode
        # the broker may not be running, so execute the task eagerly instead of
        # leaving the document stuck in a pending state.
        logger = logging.getLogger(__name__)

        def queue_document_processing():
            try:
                if getattr(settings, "CELERY_TASK_ALWAYS_EAGER", False):
                    process_document_upload(document.id)
                    return
                process_document_upload.delay(document.id)
            except Exception as e:
                logger.warning(
                    "Celery task dispatch failed for document %s; running synchronously instead: %s",
                    document.id,
                    e,
                )
                try:
                    process_document_upload(document.id)
                except Exception as sync_error:
                    logger.exception(
                        "Synchronous document processing fallback failed for document %s: %s",
                        document.id,
                        sync_error,
                    )

        try:
            if getattr(settings, "CELERY_TASK_ALWAYS_EAGER", False):
                queue_document_processing()
            else:
                transaction.on_commit(queue_document_processing)
        except Exception as e:
            logger.warning(
                "Could not schedule background processing for document %s: %s",
                document.id,
                e,
            )
            queue_document_processing()

        return Response(
            {
                "message": "Document uploaded successfully. Processing started in background.",
                "document_id": document.id,
                "business_id": document.business_id,
                "title": document.title,
                "processing_status": document.processing_status,
            },
            status=status.HTTP_201_CREATED,
        )


def get_authenticated_business(request):
    user = getattr(request, "user", None)
    if getattr(user, "is_authenticated", False):
        return getattr(user, "business", None)
    return None


def get_request_business(request):
    authenticated_business = get_authenticated_business(request)
    if authenticated_business is not None:
        return authenticated_business

    api_key = request.headers.get("X-API-Key", "").strip()
    if not api_key:
        api_key = str(request.data.get("api_key", "")).strip()
    if not api_key:
        return None

    return Business.objects.filter(api_key=api_key).first()


def add_widget_cors_headers(response):
    response["Access-Control-Allow-Origin"] = "*"
    response["Access-Control-Allow-Methods"] = "POST, OPTIONS"
    response["Access-Control-Allow-Headers"] = (
        "Content-Type, Authorization, X-API-Key, X-Public-Key"
    )
    return response


class QuestionSearchView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def post(self, request):
        business = get_request_business(request)
        if business is None:
            return Response(
                {"detail": "Valid X-API-Key header is required."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        serializer = QuestionSearchSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        question = serializer.validated_data["question"]
        top_k = serializer.validated_data["top_k"]
        matches = search_similar_chunks(question, limit=top_k, business=business)

        return Response(
            {
                "business_id": business.id,
                "question": question,
                "match_count": len(matches),
                "results": matches,
            },
            status=status.HTTP_200_OK,
        )


class ChatView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []

    def options(self, request):
        response = Response(status=status.HTTP_200_OK)
        return add_widget_cors_headers(response)

    def post(self, request):
        # Try to get chatbot by public_key first, fallback to business api_key
        public_key = request.headers.get("X-Public-Key", "").strip()
        chatbot = None
        business = None
        
        if public_key:
            try:
                chatbot = Chatbot.objects.get(public_key=public_key, is_active=True)
                business = chatbot.business
            except Chatbot.DoesNotExist:
                pass
        
        if not business:
            business = get_request_business(request)
        
        if business is None:
            response = Response(
                {"detail": "Valid X-API-Key or X-Public-Key header is required."},
                status=status.HTTP_401_UNAUTHORIZED,
            )
            return add_widget_cors_headers(response)

        serializer = ChatRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        question = serializer.validated_data["question"]
        top_k = serializer.validated_data["top_k"]
        
        print(f"Chat request: business={business.name}, question={question[:50]}...")
        result = generate_chat_answer(question, business=business, top_k=top_k, chatbot=chatbot)
        print(f"Chat response generated successfully")
        
        result["business_id"] = business.id
        if chatbot:
            result["chatbot_id"] = chatbot.id
            result["chatbot_name"] = chatbot.name

        # Expose assistant name for frontend rendering
        if chatbot:
            result["assistant_name"] = chatbot.name
            result["welcome_message"] = chatbot.welcome_message
        else:
            result["assistant_name"] = "Assistant"
            result["welcome_message"] = "Hello! How can I help you today?"

        response = Response(result, status=status.HTTP_200_OK)
        # If this request came from the embeddable widget (public key), hide
        # sources for a cleaner widget-only experience unless the chatbot
        # explicitly wants to show them.
        if public_key:
            result["sources"] = []
            response = Response(result, status=status.HTTP_200_OK)
            return add_widget_cors_headers(response)

        return add_widget_cors_headers(response)


class WidgetSnippetView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        business = get_authenticated_business(request)
        if business is None:
            return Response(
                {"detail": "No business associated with user"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Get active chatbot for this business
        chatbot = Chatbot.objects.filter(business=business, is_active=True).first()
        
        widget_script_url = request.build_absolute_uri(static("rag/chat-widget.js"))
        chat_api_url = request.build_absolute_uri("/api/chat/")
        
        if chatbot:
            script_tag = (
                f'<script src="{widget_script_url}" '
                f'data-public-key="{chatbot.public_key}" '
                f'data-chat-url="{chat_api_url}" '
                f'data-chatbot-name="{chatbot.name}" '
                f'data-chatbot-welcome="{chatbot.welcome_message}"></script>'
            )
        else:
            script_tag = (
                f'<script src="{widget_script_url}" '
                f'data-api-key="{business.api_key}" '
                f'data-chat-url="{chat_api_url}"></script>'
            )

        return Response(
            {
                "business_id": business.id,
                "chatbot_id": chatbot.id if chatbot else None,
                "chatbot_name": chatbot.name if chatbot else None,
                "script_tag": script_tag,
            },
            status=status.HTTP_200_OK,
        )


class ConversationListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        business = getattr(request.user, "business", None)
        if business is None:
            return Response({"detail": "No business associated with user"}, status=status.HTTP_400_BAD_REQUEST)

        conversations = Conversation.objects.filter(business=business).order_by("-created_at")
        serializer = ConversationSerializer(conversations, many=True)
        return Response({"business_id": business.id, "conversations": serializer.data}, status=status.HTTP_200_OK)


class BusinessCreateView(APIView):
    def post(self, request):
        serializer = BusinessSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        business = serializer.save()
        return Response(BusinessSerializer(business).data, status=status.HTTP_201_CREATED)


class BusinessRotateKeyView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        business = getattr(request.user, "business", None)
        if business is None:
            return Response({"detail": "No business associated with user"}, status=status.HTTP_400_BAD_REQUEST)

        business.api_key = uuid.uuid4().hex
        business.save(update_fields=["api_key"])
        return Response({"business_id": business.id, "api_key": business.api_key}, status=status.HTTP_200_OK)


class DocumentListView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    def get(self, request):
        business = getattr(request.user, "business", None)
        if business is None:
            return Response({"detail": "No business associated with user"}, status=status.HTTP_400_BAD_REQUEST)

        documents = Document.objects.filter(business=business).order_by("-uploaded_at")
        serializer = DocumentSerializer(documents, many=True)
        return Response({"business_id": business.id, "documents": serializer.data}, status=status.HTTP_200_OK)

    def delete(self, request):
        # delete a document by id
        business = getattr(request.user, "business", None)
        if business is None:
            return Response({"detail": "No business associated with user"}, status=status.HTTP_400_BAD_REQUEST)

        doc_id = request.data.get("document_id")
        if not doc_id:
            return Response({"detail": "document_id is required."}, status=status.HTTP_400_BAD_REQUEST)

        try:
            doc = Document.objects.get(id=doc_id, business=business)
        except Document.DoesNotExist:
            return Response({"detail": "Document not found."}, status=status.HTTP_404_NOT_FOUND)

        # remove file and related chunks
        with transaction.atomic():
            doc.uploaded_file.delete(save=False)
            doc.delete()

        return Response({"detail": "Document deleted."}, status=status.HTTP_200_OK)


# Authentication Views
class RegisterView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    
    def post(self, request):
        serializer = UserRegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, created = Token.objects.get_or_create(user=user)
        return Response({
            'user': UserSerializer(user).data,
            'token': token.key
        }, status=status.HTTP_201_CREATED)


class LoginView(APIView):
    permission_classes = [permissions.AllowAny]
    authentication_classes = []
    
    def post(self, request):
        serializer = UserLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        email = serializer.validated_data['email']
        password = serializer.validated_data['password']
        
        user = authenticate(username=email, password=password)
        if not user:
            return Response({'detail': 'Invalid credentials'}, status=status.HTTP_401_UNAUTHORIZED)
        
        token, created = Token.objects.get_or_create(user=user)
        return Response({
            'user': UserSerializer(user).data,
            'token': token.key
        }, status=status.HTTP_200_OK)


class LogoutView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        try:
            request.user.auth_token.delete()
        except:
            pass
        return Response({'detail': 'Successfully logged out'}, status=status.HTTP_200_OK)


class UserProfileView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        serializer = UserSerializer(request.user)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def post(self, request):
        from django.contrib.auth.password_validation import validate_password
        from rest_framework import serializers
        
        old_password = request.data.get('old_password')
        new_password = request.data.get('new_password')
        
        if not old_password or not new_password:
            return Response(
                {'detail': 'Both old_password and new_password are required.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Verify old password
        if not request.user.check_password(old_password):
            return Response(
                {'detail': 'Old password is incorrect.'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate new password
        try:
            validate_password(new_password, request.user)
        except Exception as e:
            return Response(
                {'detail': str(e)},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Change password
        request.user.set_password(new_password)
        request.user.save()
        
        return Response(
            {'detail': 'Password changed successfully.'},
            status=status.HTTP_200_OK
        )


# Dashboard Views
class DashboardStatsView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        business = request.user.business
        if not business:
            return Response({'detail': 'No business associated with user'}, status=status.HTTP_400_BAD_REQUEST)
        
        from django.db.models import Count, Sum
        from .models import AIUsage, Document, Conversation
        from django.utils import timezone
        from datetime import timedelta
        
        # Get current month start
        now = timezone.now()
        month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        
        # Basic stats
        total_documents = Document.objects.filter(business=business).count()
        processed_documents = Document.objects.filter(business=business, processing_status='completed').count()
        total_conversations = Conversation.objects.filter(business=business).count()
        
        # AI Usage stats
        usage_records = AIUsage.objects.filter(business=business)
        total_ai_requests = usage_records.count()
        total_tokens = usage_records.aggregate(total=Sum('total_tokens'))['total'] or 0
        input_tokens = usage_records.aggregate(total=Sum('input_tokens'))['total'] or 0
        output_tokens = usage_records.aggregate(total=Sum('output_tokens'))['total'] or 0
        
        # Monthly usage
        monthly_usage = usage_records.filter(created_at__gte=month_start)
        monthly_tokens = monthly_usage.aggregate(total=Sum('total_tokens'))['total'] or 0
        monthly_requests = monthly_usage.count()
        
        # Ensure we have valid integer values
        total_ai_requests = total_ai_requests if total_ai_requests is not None else 0
        total_tokens = total_tokens if total_tokens is not None else 0
        input_tokens = input_tokens if input_tokens is not None else 0
        output_tokens = output_tokens if output_tokens is not None else 0
        monthly_tokens = monthly_tokens if monthly_tokens is not None else 0
        monthly_requests = monthly_requests if monthly_requests is not None else 0
        
        # Remaining quota
        remaining_tokens = business.max_tokens_per_month - monthly_tokens
        
        # Recent activity
        recent_conversations = Conversation.objects.filter(business=business).order_by('-created_at')[:5]
        recent_documents = Document.objects.filter(business=business).order_by('-uploaded_at')[:5]
        
        return Response({
            'business': BusinessSerializer(business).data,
            'stats': {
                'total_documents': total_documents,
                'processed_documents': processed_documents,
                'total_conversations': total_conversations,
                'total_ai_requests': total_ai_requests,
                'total_tokens': total_tokens,
                'input_tokens': input_tokens,
                'output_tokens': output_tokens,
                'monthly_tokens': monthly_tokens,
                'monthly_requests': monthly_requests,
                'remaining_tokens': remaining_tokens,
            },
            'recent_conversations': ConversationSerializer(recent_conversations, many=True).data,
            'recent_documents': DocumentSerializer(recent_documents, many=True).data,
        }, status=status.HTTP_200_OK)


class AIUsageView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request):
        business = request.user.business
        if not business:
            return Response({'detail': 'No business associated with user'}, status=status.HTTP_400_BAD_REQUEST)
        
        from .models import AIUsage
        from django.db.models import Count, Sum
        from django.utils import timezone
        from datetime import timedelta
        
        # Time range filtering
        days = int(request.query_params.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)
        
        usage_records = AIUsage.objects.filter(business=business, created_at__gte=start_date)
        
        # Aggregate by model
        usage_by_model = usage_records.values('model').annotate(
            requests=Count('id'),
            total_tokens=Sum('total_tokens'),
            input_tokens=Sum('input_tokens'),
            output_tokens=Sum('output_tokens')
        ).order_by('-requests')
        
        # Ensure we have valid values
        usage_by_model_list = []
        for item in usage_by_model:
            usage_by_model_list.append({
                'model': item['model'] or 'Unknown',
                'requests': item['requests'] or 0,
                'total_tokens': item['total_tokens'] or 0,
                'input_tokens': item['input_tokens'] or 0,
                'output_tokens': item['output_tokens'] or 0,
            })
        
        # Daily usage
        daily_usage = usage_records.extra(
            select={'day': 'date(created_at)'}
        ).values('day').annotate(
            requests=Count('id'),
            total_tokens=Sum('total_tokens')
        ).order_by('day')
        
        return Response({
            'usage_by_model': usage_by_model_list,
            'daily_usage': list(daily_usage),
            'total_records': usage_records.count(),
        }, status=status.HTTP_200_OK)


class ChatbotListView(ListCreateAPIView):
    serializer_class = ChatbotSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        business = self.request.user.business
        if not business:
            return Chatbot.objects.none()
        return Chatbot.objects.filter(business=business)
    
    def perform_create(self, serializer):
        business = self.request.user.business
        if not business:
            raise serializers.ValidationError("No business associated with user")
        serializer.save(business=business)


class ChatbotDetailView(RetrieveUpdateDestroyAPIView):
    serializer_class = ChatbotSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    def get_queryset(self):
        business = self.request.user.business
        if not business:
            return Chatbot.objects.none()
        return Chatbot.objects.filter(business=business)


class ConversationDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated]
    
    def get(self, request, conversation_id):
        business = request.user.business
        if not business:
            return Response({'detail': 'No business associated with user'}, status=status.HTTP_400_BAD_REQUEST)
        
        try:
            conversation = Conversation.objects.get(id=conversation_id, business=business)
        except Conversation.DoesNotExist:
            return Response({'detail': 'Conversation not found'}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = ConversationSerializer(conversation)
        return Response(serializer.data, status=status.HTTP_200_OK)
