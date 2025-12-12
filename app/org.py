"""
Organization management router:
- POST /org/create
- GET  /org/get
- PUT  /org/update
- DELETE /org/delete
"""

from fastapi import APIRouter, HTTPException, status, Depends
from app.models import OrgCreateIn, OrgGetIn, OrgUpdateIn, OrgDeleteIn
from app.db import orgs_col, users_col, master_db
from app.utils import normalize_org_name, hash_password, oid_to_str
from datetime import datetime
from bson import ObjectId
from app.middleware import get_current_admin

router = APIRouter(tags=["org"])

@router.post("/create")
async def create_organization(payload: OrgCreateIn):
    org_name_raw = payload.organization_name
    org_name = normalize_org_name(org_name_raw)

    # Check existing
    existing = await orgs_col.find_one({"organization_name": org_name})
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Organization already exists")

    # Tenant collection name pattern
    tenant_collection_name = f"org_{org_name}"

    # Insert organization in master DB (status: provisioning)
    org_doc = {
        "organization_name": org_name,
        "collection_name": tenant_collection_name,
        "db_connection": str(master_db.client.address),
        "db_name": master_db.name,
        "status": "provisioning",
        "created_at": datetime.utcnow()
    }
    res = await orgs_col.insert_one(org_doc)
    org_id = str(res.inserted_id)

    # Create tenant collection explicitly and initialize with a sample doc
    try:
        await master_db.create_collection(tenant_collection_name)
    except Exception:
        # if already exists or server chooses, ignore
        pass

    tenant_col = master_db[tenant_collection_name]
    sample_init_doc = {
        "_meta": {
            "initialized_at": datetime.utcnow(),
            "initialized_by_org_id": org_id,
            "note": "Initial meta doc for tenant collection."
        }
    }
    try:
        await tenant_col.insert_one(sample_init_doc)
    except Exception:
        pass

    # Create admin user in master.users and store organization_id as immutable reference
    password_hash = hash_password(payload.password)
    user_doc = {
        "email": payload.email.lower(),
        "password_hash": password_hash,
        "roles": ["admin"],
        "organization_id": org_id,
        "organization_name": org_name,
        "created_at": datetime.utcnow()
    }
    user_res = await users_col.insert_one(user_doc)
    admin_user_id = str(user_res.inserted_id)

    # Update org with admin reference and mark active
    await orgs_col.update_one({"_id": ObjectId(org_id)}, {"$set": {"admin_user_id": admin_user_id, "status": "active", "provisioned_at": datetime.utcnow()}})

    return {
        "success": True,
        "organization": {
            "organization_name": org_name,
            "collection_name": tenant_collection_name,
            "org_id": org_id,
            "admin_user_id": admin_user_id
        }
    }

@router.get("/get")
async def get_organization(organization_name: str):
    org_name = normalize_org_name(organization_name)
    org = await orgs_col.find_one({"organization_name": org_name}, {"_id": 0})
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")
    return {"organization": org}

@router.put("/update")
async def update_organization(payload: OrgUpdateIn):
    org_name = normalize_org_name(payload.organization_name)
    org = await orgs_col.find_one({"organization_name": org_name})
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    # If new name provided -> rename flow (create new collection, copy documents)
    if payload.new_organization_name:
        new_name = normalize_org_name(payload.new_organization_name)
        existing = await orgs_col.find_one({"organization_name": new_name})
        if existing:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="New organization name already exists")

        old_collection = org["collection_name"]
        new_collection = f"org_{new_name}"

        # Create new collection
        try:
            await master_db.create_collection(new_collection)
        except Exception:
            pass

        # Copy data from old to new
        old_col = master_db[old_collection]
        new_col = master_db[new_collection]
        cursor = old_col.find({})
        batch = []
        async for doc in cursor:
            doc.pop("_id", None)
            batch.append(doc)
            if len(batch) >= 500:
                await new_col.insert_many(batch)
                batch = []
        if batch:
            await new_col.insert_many(batch)

        # Update master org record and users
        await orgs_col.update_one({"organization_name": org_name}, {"$set": {"organization_name": new_name, "collection_name": new_collection}})
        await users_col.update_many({"organization_name": org_name}, {"$set": {"organization_name": new_name}})

        return {"success": True, "organization_name": new_name, "collection_name": new_collection}

    # Otherwise update admin email/password if provided
    updates = {}
    if payload.email:
        updates["email"] = payload.email.lower()
    if payload.password:
        updates["password_hash"] = hash_password(payload.password)
    if updates:
        # find admin user for the org
        admin = await users_col.find_one({"organization_id": org.get("admin_user_id")}) or await users_col.find_one({"organization_name": org_name, "roles": {"$in": ["admin"]}})
        if not admin:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Admin user not found")
        await users_col.update_one({"_id": admin["_id"]}, {"$set": updates})
        return {"success": True, "updated_fields": list(updates.keys())}

    return {"success": False, "detail": "No changes provided"}

@router.delete("/delete")
async def delete_organization(payload: OrgDeleteIn, current_admin = Depends(get_current_admin)):
    org_name = normalize_org_name(payload.organization_name)
    # Only admin of the organization can delete it
    if current_admin.get("organization_name") != org_name and current_admin.get("organization_id") != (await orgs_col.find_one({"organization_name": org_name})).get("_id"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cannot delete organization you are not admin of")

    org = await orgs_col.find_one({"organization_name": org_name})
    if not org:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found")

    collection_name = org["collection_name"]

    # Drop tenant collection
    try:
        await master_db.drop_collection(collection_name)
    except Exception:
        pass

    # Delete users and org record
    await users_col.delete_many({"organization_name": org_name})
    await orgs_col.delete_one({"organization_name": org_name})

    return {"success": True, "detail": f"Organization {org_name} deleted"}
