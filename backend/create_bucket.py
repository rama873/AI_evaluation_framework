import asyncio
import httpx
from app.core.config import settings

async def create_bucket():
    url = f"{settings.supabase_url}/storage/v1/bucket"
    headers = {
        "Authorization": f"Bearer {settings.supabase_service_key}",
        "apikey": settings.supabase_service_key,
        "Content-Type": "application/json"
    }
    data = {
        "id": "rag-golden-datasets",
        "name": "rag-golden-datasets",
        "public": False,
        "file_size_limit": 52428800, # 50MB
        "allowed_mime_types": ["text/csv", "application/json"]
    }
    
    async with httpx.AsyncClient() as client:
        print(f"Creating bucket at {url}...")
        response = await client.post(url, headers=headers, json=data)
        
        if response.status_code == 200:
            print("Bucket created successfully!")
        elif response.status_code == 400 and "already exists" in response.text:
             print("Bucket already exists.")
        else:
            print(f"Failed to create bucket: {response.status_code} - {response.text}")

if __name__ == "__main__":
    asyncio.run(create_bucket())
