from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from app.config import settings
from app.database import create_tables
from app.routers import auth, chat, chatbots, dashboard, documents


create_tables()

# Allow any customer origin on the public chat endpoint only.
# Dashboard and auth routes keep the restricted CORS list below.
class PublicChatCORSMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http":
            await self.app(scope, receive, send)
            return
        path = scope.get("path", "")
        if path != "/api/chat" and not path.startswith("/api/chat/"):
            await self.app(scope, receive, send)
            return
        headers = {
            k.decode("latin-1").lower(): v.decode("latin-1")
            for k, v in scope.get("headers", [])
        }
        if scope.get("method") == "OPTIONS" and "access-control-request-method" in headers:
            allow_headers = headers.get("access-control-request-headers", "*")
            response_headers = [
                (b"access-control-allow-origin", b"*"),
                (b"access-control-allow-methods", b"POST, OPTIONS"),
                (b"access-control-allow-headers", allow_headers.encode("latin-1")),
                (b"access-control-max-age", b"86400"),
                (b"content-length", b"0"),
            ]
            await send({"type": "http.response.start", "status": 200, "headers": response_headers})
            await send({"type": "http.response.body", "body": b""})
            return

        async def send_with_cors(message):
            if message.get("type") == "http.response.start":
                kept = [
                    (k, v) for k, v in message.get("headers", [])
                    if k.lower() != b"access-control-allow-origin"
                ]
                kept.append((b"access-control-allow-origin", b"*"))
                message = {**message, "headers": kept}
            await send(message)

        await self.app(scope, receive, send_with_cors)

app = FastAPI(title="RAGBot")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.get_cors_list(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.add_middleware(PublicChatCORSMiddleware)

app.include_router(auth.router, prefix="/api")
app.include_router(documents.router, prefix="/api")
app.include_router(chatbots.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(dashboard.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/")
def root():
    return {"name": "RAGBot", "status": "ok"}