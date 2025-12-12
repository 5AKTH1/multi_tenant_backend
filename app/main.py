from fastapi import FastAPI
from app.org import router as org_router
from app.auth import router as auth_router

app = FastAPI(title="Multi-tenant Org Service")

app.include_router(org_router, prefix="/org")
app.include_router(auth_router, prefix="/admin")

@app.get("/")
async def root():
    return {"message": "Multi-tenant Org Service - alive"}
