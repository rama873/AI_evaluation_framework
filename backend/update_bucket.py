import asyncio
import httpx
from app.core.config import settings

async def update_bucket():
    url = f"{settings.supabase_url}/storage/v1/bucket/rag-golden-datasets"
    headers = {
        "Authorization": f"Bearer {settings.supabase_service_key}",
        "apikey": settings.supabase_service_key,
        "Content-Type": "application/json"
    }
    data = {
        "allowed_mime_types": [
            "text/csv", 
            "application/json", 
            "text/plain",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        ]
    }
    
    async with httpx.AsyncClient() as client:
        print(f"Updating bucket at {url}...")
        response = await client.put(url, headers=headers, json=data)
        
        if response.status_code == 200:
            print("Bucket updated successfully!")
        else:
            print(f"Failed to update bucket: {response.status_code} - {response.text}")

if __name__ == "__main__":
    asyncio.run(update_bucket())
