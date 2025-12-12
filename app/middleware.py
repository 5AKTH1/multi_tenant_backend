"""
Auth dependency to validate admin JWT and return admin info.
Used by endpoints that require admin authorization.
"""

from fastapi import Header, HTTPException, status
from typing import Optional
from app.utils import decode_access_token
from app.db import users_col
from bson import ObjectId

async def get_current_admin(authorization: Optional[str] = Header(None)):
    if not authorization:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing Authorization header")
    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid auth scheme")
    token = parts[1]
    try:
        payload = decode_access_token(token)
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    sub = payload.get("sub")
    org = payload.get("org")
    # Try to find the user by ObjectId (if token holds ObjectId string)
    user = None
    try:
        user = await users_col.find_one({"_id": ObjectId(sub)})
    except Exception:
        pass
    # Fallbacks if the above fails:
    if not user:
        # try by organization_id and roles
        user = await users_col.find_one({"organization_id": org, "roles": {"$in": ["admin"]}})
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found or not admin")
    if "admin" not in user.get("roles", []):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not an admin")
    return user
