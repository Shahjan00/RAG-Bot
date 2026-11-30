from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.auth import create_token, get_current_user, hash_password, verify_password
from app.database import get_db
from app.models import Business, User
from app.schemas import UserLogin, UserOut, UserRegister


router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register")
def register(data: UserRegister, db: Session = Depends(get_db)):
    if data.password != data.password_confirm:
        raise HTTPException(status_code=400, detail="Passwords do not match.")
    old = db.query(User).filter(User.email == data.email).first()
    if old:
        raise HTTPException(status_code=400, detail="Email already registered.")
    business = None
    if data.business_name:
        business = Business(name=data.business_name)
        db.add(business)
        db.commit()
        db.refresh(business)
    user = User(
        email=data.email,
        hashed_password=hash_password(data.password),
        first_name=data.first_name,
        last_name=data.last_name,
        business_id=business.id if business else None,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    token = create_token(user.id)
    return {"user": UserOut.model_validate(user), "token": token}


@router.post("/login")
def login(data: UserLogin, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == data.email).first()
    if not user or not verify_password(data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials.")
    token = create_token(user.id)
    return {"user": UserOut.model_validate(user), "token": token}


@router.get("/profile")
def profile(user: User = Depends(get_current_user)):
    return UserOut.model_validate(user)