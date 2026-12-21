import uuid

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.orm import relationship

from app.database import Base


def make_key():
    return uuid.uuid4().hex


class Business(Base):
    __tablename__ = "businesses"

    id = Column(Integer, primary_key=True)
    name = Column(String, nullable=False)
    api_key = Column(String, unique=True, default=make_key)
    plan = Column(String, default="free")
    max_documents = Column(Integer, default=50)
    max_tokens_per_month = Column(Integer, default=10000)
    max_chatbots = Column(Integer, default=1)
    created_at = Column(DateTime, default=func.now())

    users = relationship("User", back_populates="business")
    documents = relationship("Document", back_populates="business")
    chatbots = relationship("Chatbot", back_populates="business")
    conversations = relationship("Conversation", back_populates="business")


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True)
    email = Column(String, unique=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    first_name = Column(String, default="")
    last_name = Column(String, default="")
    role = Column(String, default="admin")
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=True)
    created_at = Column(DateTime, default=func.now())

    business = relationship("Business", back_populates="users")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    title = Column(String, nullable=False)
    file_path = Column(String, nullable=False)
    extracted_text = Column(Text, default="")
    status = Column(String, default="pending")
    error = Column(Text, default="")
    uploaded_at = Column(DateTime, default=func.now())

    business = relationship("Business", back_populates="documents")
    chunks = relationship("DocumentChunk", back_populates="document")


class DocumentChunk(Base):
    __tablename__ = "document_chunks"

    id = Column(Integer, primary_key=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    chunk_index = Column(Integer, nullable=False)
    chunk_text = Column(Text, nullable=False)
    embedding = Column(JSON, nullable=True)
    created_at = Column(DateTime, default=func.now())

    document = relationship("Document", back_populates="chunks")


class Chatbot(Base):
    __tablename__ = "chatbots"

    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(Text, default="")
    welcome_message = Column(Text, default="Hello! How can I help you today?")
    system_instructions = Column(Text, default="You are a friendly customer support assistant for this business. Help customers warmly, clearly, and concisely. If you do not have the answer, briefly apologize and ask the customer to contact our team for help. Never mention documents, context, or provided information, and never reply with only I do not know.")
    fallback_response = Column(Text, default="I'm sorry, I don't have that information right now. Please contact our team and they'll be happy to help you.")
    public_key = Column(String, unique=True, default=make_key)
    model = Column(String, default="gemini-2.5-flash")
    temperature = Column(Float, default=0.0)
    max_response_length = Column(Integer, default=1000)
    rate_limit_per_minute = Column(Integer, default=20)
    rate_limit_window = Column(Integer, default=60)
    show_sources = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=func.now())
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now())

    business = relationship("Business", back_populates="chatbots")
    conversations = relationship("Conversation", back_populates="chatbot")


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    chatbot_id = Column(Integer, ForeignKey("chatbots.id"), nullable=True)
    session_id = Column(String, nullable=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    results = Column(JSON, nullable=True)
    status = Column(String, default="completed")
    created_at = Column(DateTime, default=func.now())

    business = relationship("Business", back_populates="conversations")
    chatbot = relationship("Chatbot", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation")


class Message(Base):
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    role = Column(String, nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=func.now())

    conversation = relationship("Conversation", back_populates="messages")


class AIUsage(Base):
    __tablename__ = "ai_usage"

    id = Column(Integer, primary_key=True)
    business_id = Column(Integer, ForeignKey("businesses.id"), nullable=False)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=True)
    model = Column(String, default="")
    input_tokens = Column(Integer, nullable=True)
    output_tokens = Column(Integer, nullable=True)
    total_tokens = Column(Integer, nullable=True)
    estimated_cost = Column(Float, nullable=True)
    created_at = Column(DateTime, default=func.now())