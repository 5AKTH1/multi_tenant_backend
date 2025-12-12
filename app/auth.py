"""
Admin auth router:
- POST /admin/login -> returns JWT
"""

from fastapi import APIRouter, HTTPException, status
from app.models import AdminLoginIn
from app.db import users_col
from app.utils import verify_password, create_access_token, oid_to_str
import os

router = APIRouter(tags=["admin"])

@router.post("/login")
async def admin_login(payload: AdminLoginIn):
    # Find user by email
    email = payload.email.lower()
    user = await users_col.find_one({"email": email})
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    if not verify_password(payload.password, user.get("password_hash", "")):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
    # Token must contain immutable ids
    token_payload = {
        "sub": oid_to_str(user.get("_id")),
        "org": user.get("organization_id") or user.get("organization_name"),
        "roles": user.get("roles", [])
    }
    token = create_access_token(token_payload)
    return {"access_token": token, "token_type": "bearer", "expires_in_minutes": int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 60))}
