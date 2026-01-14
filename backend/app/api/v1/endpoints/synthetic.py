"""
Synthetic Data Generation API Endpoints

Provides REST APIs for synthetic data generation:
- GET /config - Get supported generation strategies and defaults
- POST /preview - Generate preview synthetic rows (not stored)
- POST /generate - Generate and store a full synthetic dataset
"""

from typing import List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.synthetic_service import SyntheticService
from app.schemas.synthetic import (
    SyntheticConfigResponse,
    SyntheticPreviewRequest,
    SyntheticPreviewRow,
    SyntheticPreviewResponse,
    SyntheticGenerateRequest,
    SyntheticGenerateResponse,
)


router = APIRouter()


# ===== Configuration Endpoint =====

@router.get("/config", response_model=SyntheticConfigResponse)
async def get_synthetic_config():
    """
    Get synthetic data generation configuration.
    
    Returns supported generation strategies, difficulty levels,
    and maximum volume multiplier.
    
    Response:
    - generation_types: List of available generation strategies
    - difficulty_levels: Available difficulty levels
    - max_volume: Maximum volume multiplier allowed
    - default_temperature: Default LLM temperature
    """
    config = SyntheticService.get_config()
    return SyntheticConfigResponse(**config)


# ===== Preview Endpoint =====

@router.post("/preview", response_model=SyntheticPreviewResponse)
async def generate_preview(
    request: SyntheticPreviewRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate preview synthetic rows without storing them.
    
    Use this endpoint to preview what synthetic data would look like
    before committing to full generation.
    
    Request Body:
    - source_dataset_ids: List of UUIDs for source datasets
    - generation_type: Type of generation (paraphrase, multihop, adversarial, unanswerable)
    - difficulty: Difficulty level (easy, medium, hard)
    - sample_size: Number of samples to generate (1-10)
    - temperature: Optional LLM temperature override
    
    Response:
    - preview_rows: List of generated sample rows
    - generation_type: Type used for generation
    - difficulty: Difficulty level used
    - source_dataset_count: Number of source datasets used
    """
    try:
        preview_rows = await SyntheticService.generate_preview(
            db=db,
            source_dataset_ids=request.source_dataset_ids,
            generation_type=request.generation_type,
            difficulty=request.difficulty,
            sample_size=request.sample_size,
            temperature=request.temperature,
        )
        
        return SyntheticPreviewResponse(
            preview_rows=[SyntheticPreviewRow(**row) for row in preview_rows],
            generation_type=request.generation_type,
            difficulty=request.difficulty,
            source_dataset_count=len(request.source_dataset_ids),
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate preview: {str(e)}",
        )


# ===== Generation Endpoint =====

@router.post("/generate", response_model=SyntheticGenerateResponse, status_code=status.HTTP_201_CREATED)
async def generate_dataset(
    request: SyntheticGenerateRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    Generate and store a full synthetic dataset.
    
    This endpoint creates a new dataset with synthetically generated
    Q/A pairs based on source datasets. The new dataset is marked
    as synthetic and includes full lineage tracking.
    
    Request Body:
    - source_dataset_ids: List of UUIDs for source datasets
    - generation_type: Type of generation (paraphrase, multihop, adversarial, unanswerable)
    - difficulty: Difficulty level (easy, medium, hard)
    - volume_multiplier: How many synthetic rows per source row (1-10)
    - dataset_name: Name for the new synthetic dataset
    - domain_tag: Optional domain tag (defaults to source dataset domain)
    - temperature: Optional LLM temperature override
    - max_answer_length: Maximum length for generated answers
    
    Response:
    - dataset_id: UUID of the newly created dataset
    - status: Creation status (created, partial, failed)
    - row_count: Number of synthetic rows generated
    - message: Human-readable status message
    - generation_config: Configuration used for reproducibility
    
    The synthetic dataset will:
    - Appear in the Datasets tab with a "Synthetic" badge
    - Be immediately usable in Evaluation
    - Have full lineage tracking to source rows
    """
    try:
        dataset_id, row_count, generation_config = await SyntheticService.generate_dataset(
            db=db,
            source_dataset_ids=request.source_dataset_ids,
            generation_type=request.generation_type,
            difficulty=request.difficulty,
            volume_multiplier=request.volume_multiplier,
            dataset_name=request.dataset_name,
            domain_tag=request.domain_tag,
            temperature=request.temperature,
            max_answer_length=request.max_answer_length or 500,
        )
        
        return SyntheticGenerateResponse(
            dataset_id=dataset_id,
            status="created",
            row_count=row_count,
            message=f"Synthetic dataset generated successfully with {row_count} rows",
            generation_config=generation_config,
        )
        
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to generate dataset: {str(e)}",
        )
