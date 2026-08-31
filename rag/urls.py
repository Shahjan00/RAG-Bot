from django.urls import path

from .views import (
    ChatView, DocumentUploadView, QuestionSearchView, WidgetSnippetView,
    ConversationListView, BusinessCreateView, BusinessRotateKeyView, DocumentListView,
    RegisterView, LoginView, LogoutView, UserProfileView, ChangePasswordView,
    DashboardStatsView, AIUsageView, ChatbotListView, ChatbotDetailView,
    ConversationDetailView,
)


urlpatterns = [
    # Authentication
    path("auth/register/", RegisterView.as_view(), name="register"),
    path("auth/login/", LoginView.as_view(), name="login"),
    path("auth/logout/", LogoutView.as_view(), name="logout"),
    path("auth/profile/", UserProfileView.as_view(), name="profile"),
    path("auth/change-password/", ChangePasswordView.as_view(), name="change-password"),
    
    # Dashboard
    path("dashboard/stats/", DashboardStatsView.as_view(), name="dashboard-stats"),
    path("dashboard/usage/", AIUsageView.as_view(), name="ai-usage"),
    
    # Chatbots
    path("chatbots/", ChatbotListView.as_view(), name="chatbot-list"),
    path("chatbots/<int:pk>/", ChatbotDetailView.as_view(), name="chatbot-detail"),
    
    # Documents
    path("documents/upload/", DocumentUploadView.as_view(), name="document-upload"),
    path("documents/", DocumentListView.as_view(), name="documents-list"),
    
    # Conversations
    path("conversations/", ConversationListView.as_view(), name="conversations"),
    path("conversations/<int:conversation_id>/", ConversationDetailView.as_view(), name="conversation-detail"),
    
    # Public API (widget)
    path("search/", QuestionSearchView.as_view(), name="question-search"),
    path("chat/", ChatView.as_view(), name="chat"),
    path("widget/snippet/", WidgetSnippetView.as_view(), name="widget-snippet"),
    
    # Business management
    path("businesses/", BusinessCreateView.as_view(), name="business-create"),
    path("businesses/rotate-key/", BusinessRotateKeyView.as_view(), name="business-rotate-key"),
]
