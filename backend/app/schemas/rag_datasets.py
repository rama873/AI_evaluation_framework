"""
Pydantic Schemas for RAG Datasets API

Defines request/response models for the RAG datasets endpoints.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# ===== Base Schemas =====

class RAGDatasetBase(BaseModel):
    """Base schema for RAG dataset data."""
    name: str = Field(..., description="Human-readable dataset name")
    domain_tag: str = Field(..., description="Domain/category classification")


class RAGDatasetRowBase(BaseModel):
    """Base schema for dataset row data."""
    row_id: str = Field(..., description="Original row ID from file")
    question: str = Field(..., description="Question text")
    gold_answer: str = Field(..., description="Expected/gold answer")
    context_ids: Optional[str] = Field(None, description="Comma-separated context IDs")
    tags: Optional[Dict[str, Any]] = Field(
        default_factory=dict,
        description="Flexible metadata tags",
        json_schema_extra={"example": {"intent": "medical", "difficulty": "medium"}}
    )


# ===== Create Schemas =====

class RAGDatasetCreate(RAGDatasetBase):
    """Schema for creating a new dataset."""
    pass


class RAGDatasetRowCreate(RAGDatasetRowBase):
    """Schema for creating a new dataset row."""
    pass


# ===== Update Schemas =====

class RAGDatasetUpdate(BaseModel):
    """Schema for updating a dataset."""
    name: Optional[str] = None
    domain_tag: Optional[str] = None
    status: Optional[str] = Field(None, pattern="^(valid|invalid|processing)$")


class RAGDatasetRowUpdate(BaseModel):
    """Schema for updating a dataset row."""
    question: Optional[str] = None
    gold_answer: Optional[str] = None
    context_ids: Optional[str] = None
    tags: Optional[Dict[str, Any]] = None


# ===== Response Schemas =====

class RAGDatasetRowResponse(RAGDatasetRowBase):
    """Response schema for a dataset row."""
    id: UUID
    dataset_id: UUID
    created_ts: datetime
    
    model_config = ConfigDict(from_attributes=True)


class RAGDatasetVersionResponse(BaseModel):
    """Response schema for a dataset version."""
    id: UUID
    dataset_id: UUID
    version: str
    file_path: str
    row_count: int
    status: str
    checksum: Optional[str]
    upload_ts: datetime
    
    model_config = ConfigDict(from_attributes=True)


class RAGDatasetResponse(RAGDatasetBase):
    """Response schema for a dataset."""
    id: UUID
    current_version: str
    row_count: int
    status: str
    upload_ts: datetime
    checksum: Optional[str]
    is_synthetic: bool = False
    
    model_config = ConfigDict(from_attributes=True)


class RAGDatasetDetailResponse(RAGDatasetResponse):
    """Detailed response schema including rows and versions."""
    rows: List[RAGDatasetRowResponse] = []
    versions: List[RAGDatasetVersionResponse] = []
    
    model_config = ConfigDict(from_attributes=True)


# ===== List/Summary Schemas =====

class RAGDatasetListResponse(BaseModel):
    """Response schema for dataset list."""
    datasets: List[RAGDatasetResponse]
    total: int
    page: int
    page_size: int


class ValidationSummary(BaseModel):
    """Summary statistics for datasets."""
    total_datasets: int
    total_rows: int
    valid_count: int
    invalid_count: int
    processing_count: int
    valid_percentage: float
    avg_question_length: float
    avg_answer_length: float
    domain_distribution: Dict[str, int]


# ===== Upload Schemas =====

class FileValidationSummary(BaseModel):
    """Validation summary for uploaded file."""
    duplicates: int = Field(0, description="Number of duplicate row_ids")
    missing_questions: int = Field(0, description="Number of rows with empty questions")
    missing_answers: int = Field(0, description="Number of rows with empty gold_answers")
    encoding: str = Field("utf-8 ok", description="Encoding status")


class DatasetUploadResponse(BaseModel):
    """Response after dataset file upload."""
    dataset_id: UUID
    version: str
    row_count: int
    status: str
    preview_available: bool = True
    validation_summary: FileValidationSummary
    message: str


# ===== Preview Schemas =====

class DatasetPreviewResponse(BaseModel):
    """Response for dataset preview."""
    dataset: RAGDatasetResponse
    rows: List[RAGDatasetRowResponse]
    total_rows: int
    preview_limit: int = 50


class VersionPreviewResponse(BaseModel):
    """Response for version-specific preview."""
    dataset_id: UUID
    version: str
    rows: List[RAGDatasetRowResponse]
    total_rows: int
    preview_limit: int = 50

