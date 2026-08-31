import sys
from types import SimpleNamespace
from types import ModuleType
from unittest import TestCase
from unittest.mock import MagicMock, patch

import numpy as np
from django.test import TestCase, override_settings
from rest_framework.test import APIRequestFactory, force_authenticate

from rag.models import Document
from rag.services.ai_insights import build_chat_prompt, generate_chat_answer
from rag.services.vector_store import _get_chunk_source, build_faiss_index, search_similar_chunks
from rag.tasks import process_document_upload
from rag.views import ChatView, DocumentUploadView, QuestionSearchView, WidgetSnippetView


class FakeIndexFlatIP:
    def __init__(self, dimension):
        self.dimension = dimension
        self.vectors = None

    def add(self, matrix):
        self.vectors = matrix

    def search(self, query, limit):
        scores = np.dot(self.vectors, query[0])
        ranked_positions = np.argsort(scores)[::-1][:limit]
        return scores[ranked_positions].reshape(1, -1), ranked_positions.reshape(1, -1)


class FakeFaissModule:
    IndexFlatIP = FakeIndexFlatIP

    @staticmethod
    def normalize_L2(matrix):
        norms = np.linalg.norm(matrix, axis=1, keepdims=True)
        norms[norms == 0] = 1.0
        matrix /= norms


class VectorStoreTests(TestCase):
    @patch("rag.services.vector_store.faiss", new=FakeFaissModule())
    @patch("rag.services.vector_store.generate_embedding", return_value=[1.0, 0.0])
    def test_search_returns_top_matching_chunks(self, _mock_generate_embedding):
        document = SimpleNamespace(id=10, title="Handbook")
        chunks = [
            SimpleNamespace(
                id=1,
                document=document,
                chunk_index=0,
                chunk_text="Alpha",
                embedding=[1.0, 0.0],
            ),
            SimpleNamespace(
                id=2,
                document=document,
                chunk_index=1,
                chunk_text="Beta",
                embedding=[0.0, 1.0],
            ),
        ]

        results = search_similar_chunks("What says alpha?", chunks=chunks)

        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["chunk_id"], 1)
        self.assertEqual(results[0]["chunk_text"], "Alpha")
        self.assertGreater(results[0]["score"], results[1]["score"])

    @patch("rag.services.vector_store.faiss", new=FakeFaissModule())
    def test_build_index_skips_invalid_embeddings(self):
        document = SimpleNamespace(id=11, title="Policy")
        chunks = [
            SimpleNamespace(
                id=1,
                document=document,
                chunk_index=0,
                chunk_text="Valid",
                embedding=[1.0, 0.0],
            ),
            SimpleNamespace(
                id=2,
                document=document,
                chunk_index=1,
                chunk_text="Missing",
                embedding=None,
            ),
            SimpleNamespace(
                id=3,
                document=document,
                chunk_index=2,
                chunk_text="Wrong shape",
                embedding=[1.0, 0.0, 3.0],
            ),
        ]

        index, indexed_chunks = build_faiss_index(chunks=chunks)

        self.assertIsNotNone(index)
        self.assertEqual(len(indexed_chunks), 1)
        self.assertEqual(indexed_chunks[0].chunk_text, "Valid")

    @patch("rag.services.vector_store.DocumentChunk.objects")
    def test_get_chunk_source_filters_by_business(self, mock_objects):
        business = SimpleNamespace(id=7)
        ordered_queryset = MagicMock()
        filtered_queryset = MagicMock()

        mock_objects.select_related.return_value.order_by.return_value = ordered_queryset
        ordered_queryset.filter.return_value = filtered_queryset

        result = _get_chunk_source(business=business)

        ordered_queryset.filter.assert_called_once_with(document__business=business)
        self.assertEqual(result, filtered_queryset)


class ChatFlowTests(TestCase):
    def test_document_upload_serializer_creates_pending_document(self):
        serializer = __import__("rag.serializers", fromlist=["DocumentUploadSerializer"]).DocumentUploadSerializer()
        validated_data = {
            "business": SimpleNamespace(),
            "title": "Guide.pdf",
            "uploaded_file": SimpleNamespace(),
        }

        with patch("rag.serializers.Document.objects.create") as mock_create:
            document = SimpleNamespace(
                id=5,
                processing_status=Document.STATUS_PENDING,
                business_id=1,
                title="Guide.pdf",
            )
            mock_create.return_value = document

            result = serializer.create(validated_data)

        self.assertEqual(result, document)
        mock_create.assert_called_once()

    def test_build_chat_prompt_includes_question_and_context(self):
        chunks = [
            {
                "document_title": "Policy.pdf",
                "chunk_index": 0,
                "chunk_text": "Refunds are allowed within 30 days.",
            }
        ]

        prompt = build_chat_prompt("What is the refund policy?", chunks)

        self.assertIn("Question: What is the refund policy?", prompt)
        self.assertIn("Document: Policy.pdf", prompt)
        self.assertIn("Refunds are allowed within 30 days.", prompt)

    @patch("rag.services.ai_insights.search_similar_chunks")
    def test_generate_chat_answer_uses_retrieved_chunks(self, mock_search):
        business = SimpleNamespace(id=2)
        mock_search.return_value = [
            {
                "chunk_id": 1,
                "document_id": 2,
                "document_title": "Policy.pdf",
                "chunk_index": 0,
                "chunk_text": "Refunds are allowed within 30 days.",
                "score": 0.95,
            }
        ]
        fake_response = SimpleNamespace(
            text="The refund policy allows refunds within 30 days.",
            usage_metadata=SimpleNamespace(
                prompt_token_count=11,
                candidates_token_count=9,
                total_token_count=20,
            ),
            model_dump=lambda: {"id": "resp_123"},
        )
        mock_client = MagicMock()
        mock_client.models.generate_content.return_value = fake_response

        fake_google = ModuleType("google")
        fake_genai = ModuleType("google.genai")
        fake_genai.Client = MagicMock(return_value=mock_client)
        fake_genai.types = SimpleNamespace(GenerateContentConfig=lambda **kwargs: kwargs)
        fake_google.genai = fake_genai

        with patch.dict(sys.modules, {"google": fake_google, "google.genai": fake_genai}):
            result = generate_chat_answer("What is the refund policy?", business=business)

        self.assertEqual(
            result["answer"],
            "The refund policy allows refunds within 30 days.",
        )
        self.assertEqual(result["match_count"], 1)
        self.assertEqual(result["results"][0]["chunk_id"], 1)
        mock_search.assert_called_once_with(
            "What is the refund policy?",
            limit=5,
            business=business,
        )

    @patch("rag.views.generate_chat_answer")
    @patch("rag.views.get_request_business")
    def test_chat_view_returns_answer(self, mock_get_request_business, mock_generate_chat_answer):
        mock_get_request_business.return_value = SimpleNamespace(id=2)
        mock_generate_chat_answer.return_value = {
            "question": "What is the refund policy?",
            "answer": "Refunds are allowed within 30 days.",
            "match_count": 1,
            "results": [
                {
                    "chunk_id": 1,
                    "document_id": 2,
                    "document_title": "Policy.pdf",
                    "chunk_index": 0,
                    "chunk_text": "Refunds are allowed within 30 days.",
                    "score": 0.95,
                }
            ],
        }
        request = APIRequestFactory().post(
            "/api/chat/",
            {"question": "What is the refund policy?"},
            format="json",
        )

        response = ChatView.as_view()(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["answer"], "Refunds are allowed within 30 days.")
        self.assertEqual(response.data["business_id"], 2)

    def test_search_view_requires_api_key(self):
        request = APIRequestFactory().post(
            "/api/search/",
            {"question": "What is the refund policy?"},
            format="json",
        )

        response = QuestionSearchView.as_view()(request)

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.data["detail"], "Valid X-API-Key header is required.")

    @override_settings(ALLOWED_HOSTS=["testserver"])
    def test_widget_snippet_view_returns_script_tag(self):
        user = SimpleNamespace(
            is_authenticated=True,
            business=SimpleNamespace(id=2, api_key="abc123"),
        )
        request = APIRequestFactory().get("/api/widget/snippet/")
        force_authenticate(request, user=user)

        with patch("rag.views.Chatbot.objects.filter") as mock_filter:
            mock_filter.return_value.first.return_value = None
            response = WidgetSnippetView.as_view()(request)

        self.assertEqual(response.status_code, 200)
        self.assertIn("<script", response.data["script_tag"])
        self.assertIn('data-api-key="abc123"', response.data["script_tag"])

    @patch("rag.serializers.transaction.on_commit")
    def test_document_upload_view_uses_authenticated_business(self, mock_on_commit):
        user = SimpleNamespace(
            is_authenticated=True,
            business=SimpleNamespace(id=3),
        )
        uploaded_file = SimpleNamespace(name="notes.txt")
        request = APIRequestFactory().post(
            "/api/documents/upload/",
            {"uploaded_file": uploaded_file, "title": "notes.txt"},
            format="multipart",
        )
        force_authenticate(request, user=user)

        with patch("rag.views.DocumentUploadSerializer") as mock_serializer_class:
            mock_serializer = mock_serializer_class.return_value
            mock_serializer.save.return_value = SimpleNamespace(
                id=10,
                business_id=3,
                title="notes.txt",
                processing_status=Document.STATUS_PENDING,
            )

            response = DocumentUploadView.as_view()(request)

        self.assertEqual(response.status_code, 201)
        mock_serializer.is_valid.assert_called_once_with(raise_exception=True)
        mock_serializer.save.assert_called_once_with(
            business=user.business,
            title="notes.txt",
        )

    @patch("rag.views.get_request_business")
    @patch("rag.views.generate_chat_answer")
    def test_chat_view_adds_cors_header(self, mock_generate_chat_answer, mock_get_request_business):
        mock_get_request_business.return_value = SimpleNamespace(id=2)
        mock_generate_chat_answer.return_value = {
            "question": "Hello",
            "answer": "Hi",
            "match_count": 0,
            "results": [],
        }
        request = APIRequestFactory().post(
            "/api/chat/",
            {"question": "Hello", "api_key": "abc123"},
            format="json",
        )

        response = ChatView.as_view()(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Access-Control-Allow-Origin"], "*")

    @patch("rag.views.get_request_business")
    @patch("rag.views.generate_chat_answer")
    def test_chat_view_allows_file_origin_null_for_widget_requests(
        self,
        mock_generate_chat_answer,
        mock_get_request_business,
    ):
        mock_get_request_business.return_value = SimpleNamespace(id=2)
        mock_generate_chat_answer.return_value = {
            "question": "Hello",
            "answer": "Hi",
            "match_count": 0,
            "results": [],
        }
        request = APIRequestFactory().options(
            "/api/chat/",
            HTTP_ORIGIN="null",
        )

        response = ChatView.as_view()(request)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Access-Control-Allow-Origin"], "*")
        self.assertIn("X-Public-Key", response["Access-Control-Allow-Headers"])

    @override_settings(CELERY_TASK_ALWAYS_EAGER=False)
    @patch("rag.views.process_document_upload")
    @patch("rag.views.transaction.on_commit")
    def test_document_upload_falls_back_to_direct_processing_when_celery_is_unavailable(
        self,
        mock_on_commit,
        mock_process_document_upload,
    ):
        user = SimpleNamespace(
            is_authenticated=True,
            business=SimpleNamespace(id=3),
        )
        uploaded_file = SimpleNamespace(name="notes.txt")
        request = APIRequestFactory().post(
            "/api/documents/upload/",
            {"uploaded_file": uploaded_file, "title": "notes.txt"},
            format="multipart",
        )
        force_authenticate(request, user=user)

        with patch("rag.views.DocumentUploadSerializer") as mock_serializer_class:
            mock_serializer = mock_serializer_class.return_value
            mock_serializer.is_valid.return_value = True
            mock_serializer.save.return_value = SimpleNamespace(
                id=10,
                business_id=3,
                title="notes.txt",
                processing_status=Document.STATUS_PENDING,
            )
            mock_process_document_upload.delay.side_effect = RuntimeError("broker offline")
            mock_on_commit.side_effect = lambda func: func()

            response = DocumentUploadView.as_view()(request)

        self.assertEqual(response.status_code, 201)
        mock_on_commit.assert_called_once()
        mock_process_document_upload.delay.assert_called_once_with(10)


class DocumentTaskTests(TestCase):
    @patch("rag.tasks.sync_document_chunks_to_vector_store")
    @patch("rag.tasks.generate_embedding", return_value=[1.0, 0.0])
    @patch("rag.tasks.split_document_text", return_value=[
        SimpleNamespace(page_content="chunk one"),
        SimpleNamespace(page_content="chunk two"),
    ])
    @patch("rag.tasks.extract_text_from_file", return_value="document text")
    @patch("rag.tasks.DocumentChunk.objects.create")
    @patch("rag.tasks.Document.objects.get")
    def test_process_document_upload_completes_document(
        self,
        mock_get_document,
        mock_create_chunk,
        _mock_extract_text,
        _mock_split_document_text,
        _mock_generate_embedding,
        _mock_vector_sync,
    ):
        document = SimpleNamespace(
            id=10,
            title="test.pdf",
            uploaded_file=SimpleNamespace(path="/tmp/test.pdf"),
            extracted_text="",
            processing_status=Document.STATUS_PENDING,
            processing_error="",
            chunks=SimpleNamespace(all=lambda: SimpleNamespace(delete=lambda: None)),
        )
        document.save = MagicMock()
        mock_get_document.return_value = document

        process_document_upload(10)

        self.assertEqual(document.processing_status, Document.STATUS_COMPLETED)
        self.assertEqual(document.extracted_text, "document text")
        self.assertEqual(mock_create_chunk.call_count, 2)

    @patch("rag.tasks.extract_text_from_file", side_effect=ValueError("bad pdf"))
    @patch("rag.tasks.Document.objects.get")
    def test_process_document_upload_marks_failed(self, mock_get_document, _mock_extract_text):
        document = SimpleNamespace(
            id=10,
            uploaded_file=SimpleNamespace(path="/tmp/test.pdf"),
            extracted_text="",
            processing_status=Document.STATUS_PENDING,
            processing_error="",
            chunks=SimpleNamespace(all=lambda: SimpleNamespace(delete=lambda: None)),
        )
        document.save = MagicMock()
        mock_get_document.return_value = document

        process_document_upload(10)

        self.assertEqual(document.processing_status, Document.STATUS_FAILED)
        self.assertEqual(document.processing_error, "bad pdf")
