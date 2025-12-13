# Multi-tenant Backend (FastAPI + MongoDB)

## Setup
1. Create virtual env:
   - `python -m venv venv`
   - `venv\Scripts\activate.bat`
2. Install dependencies:
   - `pip install -r requirements.txt`
3. Ensure MongoDB is running at `mongodb://localhost:27017`
4. Start server:
   - `uvicorn app.main:app --reload`

Open `http://127.0.0.1:8000/docs` to use the interactive API docs.

flowchart TD
    Client[Client / Frontend / API Tester]
    
    Client -->|HTTP Requests| FastAPI[FastAPI Backend Service]

    FastAPI -->|Auth & Metadata| MasterDB[(MongoDB - Master Database)]
    FastAPI -->|Tenant Data| TenantCollections[(MongoDB - Org Collections)]

    subgraph MongoDB
        MasterDB
        TenantCollections
    end

    subgraph MasterDB
        OrgTable[Organizations Collection]
        UserTable[Admin Users Collection]
    end

    subgraph TenantCollections
        Org1[org_org1]
        Org2[org_org2]
        OrgN[org_orgN]
    end

    FastAPI -->|JWT Issued| Client
