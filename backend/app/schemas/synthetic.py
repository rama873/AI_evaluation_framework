"""
Pydantic Schemas for Synthetic Data Generation API

Defines request/response models for synthetic data generation endpoints.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict


# ===== Configuration Response =====

class SyntheticConfigResponse(BaseModel):
    """Response schema for synthetic generation configuration."""
    generation_types: List[str] = Field(
        ...,
        description="Available generation strategy types"
    )
    difficulty_levels: List[str] = Field(
        ...,
        description="Available difficulty levels"
    )
    max_volume: int = Field(
        ...,
        description="Maximum volume multiplier allowed"
    )
    default_temperature: float = Field(
        default=0.7,
        description="Default LLM temperature for generation"
    )


# ===== Preview Request/Response =====

class SyntheticPreviewRequest(BaseModel):
    """Request schema for generating preview synthetic rows."""
    source_dataset_ids: List[UUID] = Field(
        ...,
        description="List of source dataset IDs to generate from",
        min_length=1
    )
    generation_type: str = Field(
        ...,
        description="Type of generation: paraphrase, multihop, adversarial, unanswerable"
    )
    difficulty: str = Field(
        default="medium",
        description="Difficulty level: easy, medium, hard"
    )
    sample_size: int = Field(
        default=5,
        ge=1,
        le=10,
        description="Number of sample rows to generate"
    )
    temperature: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=2.0,
        description="LLM temperature (optional)"
    )


class SyntheticPreviewRow(BaseModel):
    """Schema for a single synthetic preview row."""
    question: str = Field(
        ...,
        description="Generated synthetic question"
    )
    expected_answer: Optional[str] = Field(
        None,
        description="Expected answer for the synthetic question"
    )
    expected_behavior: str = Field(
        ...,
        description="Expected evaluation behavior: answerable, unanswerable, multihop"
    )
    generation_type: str = Field(
        ...,
        description="Type of generation used"
    )
    difficulty: str = Field(
        ...,
        description="Difficulty level"
    )
    source_question: Optional[str] = Field(
        None,
        description="Original source question (for reference)"
    )
    source_row_id: Optional[str] = Field(
        None,
        description="ID of the source row"
    )


class SyntheticPreviewResponse(BaseModel):
    """Response schema for synthetic preview generation."""
    preview_rows: List[SyntheticPreviewRow] = Field(
        ...,
        description="List of generated preview rows"
    )
    generation_type: str = Field(
        ...,
        description="Type of generation used"
    )
    difficulty: str = Field(
        ...,
        description="Difficulty level used"
    )
    source_dataset_count: int = Field(
        ...,
        description="Number of source datasets used"
    )


# ===== Generate Request/Response =====

class SyntheticGenerateRequest(BaseModel):
    """Request schema for full synthetic dataset generation."""
    source_dataset_ids: List[UUID] = Field(
        ...,
        description="List of source dataset IDs",
        min_length=1
    )
    generation_type: str = Field(
        ...,
        description="Type of generation: paraphrase, multihop, adversarial, unanswerable"
    )
    difficulty: str = Field(
        default="medium",
        description="Difficulty level: easy, medium, hard"
    )
    volume_multiplier: int = Field(
        default=2,
        ge=1,
        le=10,
        description="How many synthetic rows to generate per source row"
    )
    dataset_name: str = Field(
        ...,
        min_length=1,
        max_length=200,
        description="Name for the new synthetic dataset"
    )
    domain_tag: Optional[str] = Field(
        default=None,
        description="Optional domain tag (defaults to source dataset domain)"
    )
    temperature: Optional[float] = Field(
        default=None,
        ge=0.0,
        le=2.0,
        description="LLM temperature (optional)"
    )
    max_answer_length: Optional[int] = Field(
        default=500,
        ge=50,
        le=2000,
        description="Maximum length for generated answers"
    )


class SyntheticGenerateResponse(BaseModel):
    """Response schema for synthetic dataset generation."""
    dataset_id: UUID = Field(
        ...,
        description="ID of the newly created synthetic dataset"
    )
    status: str = Field(
        ...,
        description="Status of the generation: created, partial, failed"
    )
    row_count: int = Field(
        ...,
        description="Number of synthetic rows generated"
    )
    message: str = Field(
        ...,
        description="Human-readable status message"
    )
    generation_config: Dict[str, Any] = Field(
        ...,
        description="Configuration used for generation (for reproducibility)"
    )


# ===== Extended Dataset Schemas (for synthetic datasets) =====

class SyntheticDatasetInfo(BaseModel):
    """Additional info for synthetic datasets."""
    is_synthetic: bool = Field(
        default=False,
        description="Whether this is a synthetic dataset"
    )
    source_dataset_ids: Optional[List[UUID]] = Field(
        None,
        description="Source dataset IDs if synthetic"
    )
    generation_config: Optional[Dict[str, Any]] = Field(
        None,
        description="Generation configuration if synthetic"
    )
    
    model_config = ConfigDict(from_attributes=True)


class SyntheticRowInfo(BaseModel):
    """Additional info for synthetic rows."""
    source_row_id: Optional[str] = Field(
        None,
        description="Reference to original source row"
    )
    generation_type: Optional[str] = Field(
        None,
        description="Type of synthetic generation"
    )
    difficulty: Optional[str] = Field(
        None,
        description="Difficulty level"
    )
    expected_behavior: Optional[str] = Field(
        None,
        description="Expected evaluation behavior"
    )
    
    model_config = ConfigDict(from_attributes=True)
