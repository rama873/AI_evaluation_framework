"""
Supabase Storage Client

Provides async interface for uploading, downloading, and managing files
in Supabase Storage buckets.
"""

import hashlib
from typing import Optional, Tuple
import httpx

from app.core.config import settings


class SupabaseStorageClient:
    """
    Async client for Supabase Storage operations.
    
    Usage:
        storage = SupabaseStorageClient()
        file_path = await storage.upload_file(
            bucket="rag-golden-datasets",
            path="dataset-id/v1/original.csv",
            content=file_bytes,
            content_type="text/csv"
        )
    """
    
    def __init__(self):
        self.base_url = settings.supabase_url
        self.service_key = settings.supabase_service_key
        
        if not self.base_url or not self.service_key:
            raise ValueError(
                "SUPABASE_URL and SUPABASE_SERVICE_KEY must be set in environment"
            )
        
        self.storage_url = f"{self.base_url}/storage/v1"
        self.headers = {
            "Authorization": f"Bearer {self.service_key}",
            "apikey": self.service_key,
        }
    
    async def upload_file(
        self,
        bucket: str,
        path: str,
        content: bytes,
        content_type: str = "application/octet-stream",
        upsert: bool = True,
    ) -> str:
        """
        Upload a file to Supabase Storage.
        
        Args:
            bucket: Storage bucket name
            path: File path within bucket (e.g., "dataset-id/v1/original.csv")
            content: File content as bytes
            content_type: MIME type of the file
            upsert: If True, overwrite existing file; if False, fail if exists
            
        Returns:
            Full storage path of uploaded file
        """
        url = f"{self.storage_url}/object/{bucket}/{path}"
        
        headers = {
            **self.headers,
            "Content-Type": content_type,
            "x-upsert": str(upsert).lower(),
        }
        
        async with httpx.AsyncClient() as client:
            response = await client.post(url, content=content, headers=headers)
            
            if response.status_code not in (200, 201):
                raise Exception(
                    f"Failed to upload file: {response.status_code} - {response.text}"
                )
        
        return f"{bucket}/{path}"
    
    async def download_file(self, bucket: str, path: str) -> bytes:
        """
        Download a file from Supabase Storage.
        
        Args:
            bucket: Storage bucket name
            path: File path within bucket
            
        Returns:
            File content as bytes
        """
        url = f"{self.storage_url}/object/{bucket}/{path}"
        
        async with httpx.AsyncClient() as client:
            response = await client.get(url, headers=self.headers)
            
            if response.status_code != 200:
                raise Exception(
                    f"Failed to download file: {response.status_code} - {response.text}"
                )
        
        return response.content
    
    async def delete_file(self, bucket: str, path: str) -> bool:
        """
        Delete a file from Supabase Storage.
        
        Args:
            bucket: Storage bucket name
            path: File path within bucket
            
        Returns:
            True if deleted successfully
        """
        url = f"{self.storage_url}/object/{bucket}"
        
        async with httpx.AsyncClient() as client:
            response = await client.request(
                "DELETE",
                url,
                headers=self.headers,
                json={"prefixes": [path]},
            )
            
            if response.status_code not in (200, 204):
                raise Exception(
                    f"Failed to delete file: {response.status_code} - {response.text}"
                )
        
        return True
    
    async def delete_folder(self, bucket: str, folder_path: str) -> bool:
        """
        Delete a folder and all its contents from Supabase Storage.
        
        Args:
            bucket: Storage bucket name
            folder_path: Folder path within bucket (e.g., "dataset-id/")
            
        Returns:
            True if deleted successfully
        """
        # List all files in folder
        url = f"{self.storage_url}/object/list/{bucket}"
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                headers=self.headers,
                json={"prefix": folder_path, "limit": 1000},
            )
            
            if response.status_code != 200:
                raise Exception(
                    f"Failed to list folder: {response.status_code} - {response.text}"
                )
            
            files = response.json()
            
            if not files:
                return True
            
            # Delete all files
            file_paths = [f["name"] for f in files]
            delete_url = f"{self.storage_url}/object/{bucket}"
            
            response = await client.request(
                "DELETE",
                delete_url,
                headers=self.headers,
                json={"prefixes": file_paths},
            )
            
            if response.status_code not in (200, 204):
                raise Exception(
                    f"Failed to delete files: {response.status_code} - {response.text}"
                )
        
        return True
    
    def get_public_url(self, bucket: str, path: str) -> str:
        """
        Get public URL for a file (if bucket is public).
        
        Args:
            bucket: Storage bucket name
            path: File path within bucket
            
        Returns:
            Public URL string
        """
        return f"{self.storage_url}/object/public/{bucket}/{path}"
    
    async def get_signed_url(
        self,
        bucket: str,
        path: str,
        expires_in: int = 3600,
    ) -> str:
        """
        Get a signed URL for private file access.
        
        Args:
            bucket: Storage bucket name
            path: File path within bucket
            expires_in: URL expiry time in seconds (default 1 hour)
            
        Returns:
            Signed URL string
        """
        url = f"{self.storage_url}/object/sign/{bucket}/{path}"
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                url,
                headers=self.headers,
                json={"expiresIn": expires_in},
            )
            
            if response.status_code != 200:
                raise Exception(
                    f"Failed to get signed URL: {response.status_code} - {response.text}"
                )
            
            data = response.json()
            return f"{self.base_url}/storage/v1{data['signedURL']}"


# ===== Helper Functions =====

def generate_checksum(content: bytes) -> str:
    """
    Generate SHA256 checksum for file content.
    
    Args:
        content: File content as bytes
        
    Returns:
        Hex-encoded SHA256 hash string
    """
    return hashlib.sha256(content).hexdigest()


def verify_checksum(content: bytes, expected_checksum: str) -> bool:
    """
    Verify file content matches expected checksum.
    
    Args:
        content: File content as bytes
        expected_checksum: Expected SHA256 hash
        
    Returns:
        True if checksum matches
    """
    return generate_checksum(content) == expected_checksum


# ===== Module-level client instance =====

def get_storage_client() -> SupabaseStorageClient:
    """
    Get Supabase Storage client instance.
    
    Returns:
        SupabaseStorageClient instance
        
    Raises:
        ValueError if Supabase credentials not configured
    """
    return SupabaseStorageClient()


# Bucket name constant
RAG_DATASETS_BUCKET = "rag-golden-datasets"
