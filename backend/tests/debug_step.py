import asyncio
import os
import sys

sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

print("Step 0: importing app...")
from backend.app.main import app
print("Step 1: importing db_manager and auth_service...")
from backend.app.database.connection import db_manager
from backend.app.services.auth_service import auth_service
from httpx import AsyncClient, ASGITransport

async def main():
    print("Step 2: connecting db...")
    await db_manager.connect()
    print("Step 3: init seed users...")
    await auth_service.init_seed_users()
    print("Step 4: entering AsyncClient...")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        print("Step 5: calling /api/health...")
        r = await ac.get("/api/health")
        print(f"Step 6: got response: {r.status_code}, {r.json()}")

if __name__ == "__main__":
    print("Starting debug run...")
    asyncio.run(main())
    print("All debug steps completed successfully!")
