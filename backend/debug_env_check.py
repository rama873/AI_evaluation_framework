from app.core.config import settings
import os

print(f"Environment variable SUPABASE_URL: {os.getenv('SUPABASE_URL')}")
print(f"Loaded settings.supabase_url: {settings.supabase_url}")
print(f"Loaded settings.supabase_service_key: {settings.supabase_service_key}")
