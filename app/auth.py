from datetime import UTC, datetime, timedelta

from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import User


pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
oauth_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login")


def hash_password(password):
    return pwd_context.hash(password)


def verify_password(password, hashed):
    return pwd_context.verify(password, hashed)


def create_token(user_id):
    expire = datetime.now(UTC) + timedelta(days=settings.token_expire_days)
    data = {"sub": str(user_id), "exp": expire}
    return jwt.encode(data, settings.secret_key, algorithm="HS256")


def decode_token(token):
    try:
        data = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
        return int(data.get("sub"))
    except JWTError:
        return None


def get_current_user(token: str = Depends(oauth_scheme), db: Session = Depends(get_db)):
    user_id = decode_token(token)
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token.")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found.")
    return user


def get_current_business(user: User = Depends(get_current_user)):
    if not user.business_id:
        raise HTTPException(status_code=400, detail="No business associated with user.")
    return user.business_id


def require_admin(user: User = Depends(get_current_user)):
    if user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin only.")
    return user