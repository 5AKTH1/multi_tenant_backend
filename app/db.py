"""
Database connection and master collections.
Loads MONGO_URI and MASTER_DB from .env
"""

from motor.motor_asyncio import AsyncIOMotorClient
from dotenv import load_dotenv
import os

load_dotenv()

MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
MASTER_DB = os.getenv("MASTER_DB", "master")

client = AsyncIOMotorClient(MONGO_URI)
master_db = client[MASTER_DB]

# Master collections
orgs_col = master_db["organizations"]
users_col = master_db["users"]
