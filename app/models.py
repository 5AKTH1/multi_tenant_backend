from pydantic import BaseModel, Field, EmailStr
from typing import Optional

class OrgCreateIn(BaseModel):
    organization_name: str = Field(..., min_length=1)
    email: EmailStr
    password: str

class OrgGetIn(BaseModel):
    organization_name: str

class OrgUpdateIn(BaseModel):
    organization_name: str
    new_organization_name: Optional[str] = None
    email: Optional[EmailStr] = None
    password: Optional[str] = None

class OrgDeleteIn(BaseModel):
    organization_name: str

class AdminLoginIn(BaseModel):
    email: EmailStr
    password: str
