from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class UserRegister(BaseModel):
    email: str
    password: str
    password_confirm: str
    business_name: Optional[str] = None
    first_name: str = ""
    last_name: str = ""


class UserLogin(BaseModel):
    email: str
    password: str


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    first_name: str
    last_name: str
    role: str
    business_id: Optional[int] = None


class BusinessCreate(BaseModel):
    name: str


class BusinessOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    api_key: str
    plan: str
    max_documents: int
    max_tokens_per_month: int
    max_chatbots: int


class DocumentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    title: str
    status: str
    error: str


class ChatbotCreate(BaseModel):
    name: str
    description: str = ""
    welcome_message: str = "Hello! How can I help you today?"
    system_instructions: str = "You are a friendly customer support assistant for this business. Help customers warmly, clearly, and concisely. If you do not have the answer, briefly apologize and ask the customer to contact our team for help. Never mention documents, context, or provided information, and never reply with only I do not know."
    fallback_response: str = "I'm sorry, I don't have that information right now. Please contact our team and they'll be happy to help you."
    model: str = ""
    temperature: float = 0.0
    max_response_length: int = 1000
    rate_limit_per_minute: int = 20
    rate_limit_window: int = 60
    show_sources: bool = False


class ChatbotUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    welcome_message: Optional[str] = None
    system_instructions: Optional[str] = None
    fallback_response: Optional[str] = None
    model: Optional[str] = None
    temperature: Optional[float] = None
    max_response_length: Optional[int] = None
    rate_limit_per_minute: Optional[int] = None
    rate_limit_window: Optional[int] = None
    show_sources: Optional[bool] = None
    is_active: Optional[bool] = None


class ChatbotOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    name: str
    description: str
    welcome_message: str
    system_instructions: str
    fallback_response: str
    public_key: str
    model: str
    temperature: float
    max_response_length: int
    rate_limit_per_minute: int
    rate_limit_window: int
    show_sources: bool
    is_active: bool


class ChatRequest(BaseModel):
    question: str
    session_id: Optional[str] = None
    top_k: int = Field(default=5, ge=1, le=20)


class ChatResponse(BaseModel):
    question: str
    answer: str
    match_count: int
    results: list = []
    sources: list = []
    chatbot_id: Optional[int] = None
    chatbot_name: Optional[str] = None


class MessageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str


class ConversationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    business_id: int
    chatbot_id: Optional[int] = None
    question: str
    answer: str
    messages: List[MessageOut] = []