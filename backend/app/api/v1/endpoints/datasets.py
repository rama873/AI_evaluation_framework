"""
RAG Datasets API Endpoints

CRUD operations for RAG golden datasets with file upload and validation.
"""

import json
from typing import List, Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.core.database import get_db
from app.core.supabase_storage import (
    get_storage_client,
    generate_checksum,
    RAG_DATASETS_BUCKET,
)
from app.models import RAGDataset, RAGDatasetRow, RAGDatasetVersion
from app.schemas import (
    RAGDatasetCreate,
    RAGDatasetUpdate,
    RAGDatasetResponse,
    RAGDatasetDetailResponse,
    RAGDatasetListResponse,
    ValidationSummary,
    FileValidationSummary,
    DatasetUploadResponse,
    DatasetPreviewResponse,
    VersionPreviewResponse,
    RAGDatasetRowResponse,
    RAGDatasetVersionResponse,
)
from app.services.dataset_validator import (
    validate_file,
    normalize_columns,
    parse_tags_column,
)


router = APIRouter()


# ===== Dataset Upload Endpoint =====

@router.post("/upload", response_model=DatasetUploadResponse, status_code=status.HTTP_201_CREATED)
async def upload_dataset(
    name: str = Form(..., description="Dataset name"),
    domain_tag: str = Form("General", description="Domain/category tag"),
    file: UploadFile = File(..., description="CSV or Excel file with Q/A pairs"),
    db: AsyncSession = Depends(get_db),
):
    """
    Upload a new RAG golden dataset.
    
    The file must be CSV or Excel (.xlsx) format with required columns:
    - row_id: Unique identifier for each row
    - question: The question text
    - gold_answer: The expected/gold answer
    
    Optional columns:
    - context_ids: Comma-separated document reference IDs
    - tags: JSON object with metadata (intent, difficulty, etc.)
    
    The endpoint will:
    1. Validate the file format and content
    2. Generate a checksum for integrity verification
    3. Upload the original file to Supabase Storage
    4. Create database records for dataset, version, and rows
    5. Return a summary response
    """
    # Read file content
    file_content = await file.read()
    filename = file.filename or "unknown.csv"
    
    # Validate file
    validation_report, df = validate_file(file_content, filename)
    
    # Generate checksum
    checksum = generate_checksum(file_content)
    
    # Determine file extension
    file_ext = ".csv" if filename.lower().endswith(".csv") else ".xlsx"
    content_type = "text/csv" if file_ext == ".csv" else "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    
    # Create dataset record
    db_dataset = RAGDataset(
        name=name,
        domain_tag=domain_tag,
        current_version="v1",
        row_count=validation_report.row_count,
        status=validation_report.status,
        checksum=checksum,
    )
    db.add(db_dataset)
    await db.flush()  # Get the dataset ID
    
    dataset_id = db_dataset.id
    version = "v1"
    
    # Upload files to Supabase Storage
    try:
        storage = get_storage_client()
        
        # Upload original file
        file_path = f"{dataset_id}/{version}/original{file_ext}"
        await storage.upload_file(
            bucket=RAG_DATASETS_BUCKET,
            path=file_path,
            content=file_content,
            content_type=content_type,
        )
        
        # Upload checksum file
        checksum_path = f"{dataset_id}/{version}/checksum.txt"
        await storage.upload_file(
            bucket=RAG_DATASETS_BUCKET,
            path=checksum_path,
            content=checksum.encode("utf-8"),
            content_type="text/plain",
        )
        
        # Upload validation report
        report_path = f"{dataset_id}/{version}/validation_report.json"
        await storage.upload_file(
            bucket=RAG_DATASETS_BUCKET,
            path=report_path,
            content=validation_report.to_json().encode("utf-8"),
            content_type="application/json",
        )
        
        storage_file_path = f"{RAG_DATASETS_BUCKET}/{file_path}"
        
    except ValueError:
        # Supabase not configured - store locally for development
        storage_file_path = f"local/{dataset_id}/{version}/original{file_ext}"
    except Exception as e:
        # Storage upload failed - rollback and raise error
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to upload file to storage: {str(e)}",
        )
    
    # Create version record
    db_version = RAGDatasetVersion(
        dataset_id=dataset_id,
        version=version,
        file_path=storage_file_path,
        row_count=validation_report.row_count,
        status=validation_report.status,
        checksum=checksum,
    )
    db.add(db_version)
    
    # Parse and insert rows if DataFrame is available
    if df is not None and not df.empty:
        # Normalize column names
        df = normalize_columns(df)
        df = parse_tags_column(df)
        
        # Insert rows in batches
        rows_to_insert = []
        for idx, row in df.iterrows():
            row_id_value = str(row.get("row_id", idx))
            question_value = str(row.get("question", ""))
            gold_answer_value = str(row.get("gold_answer", ""))
            context_ids_value = str(row.get("context_ids", "")) if "context_ids" in row else None
            tags_value = row.get("tags", {}) if "tags" in row else {}
            
            db_row = RAGDatasetRow(
                dataset_id=dataset_id,
                row_id=row_id_value,
                question=question_value,
                gold_answer=gold_answer_value,
                context_ids=context_ids_value if context_ids_value else None,
                tags=tags_value if isinstance(tags_value, dict) else {},
            )
            rows_to_insert.append(db_row)
        
        db.add_all(rows_to_insert)
    
    # Commit all changes
    await db.commit()
    await db.refresh(db_dataset)
    
    # Build response
    return DatasetUploadResponse(
        dataset_id=dataset_id,
        version=version,
        row_count=validation_report.row_count,
        status=validation_report.status,
        preview_available=True,
        validation_summary=FileValidationSummary(
            duplicates=validation_report.duplicates,
            missing_questions=validation_report.missing_questions,
            missing_answers=validation_report.missing_answers,
            encoding=validation_report.encoding,
        ),
        message="Dataset uploaded successfully" if validation_report.is_valid else "Dataset uploaded with validation errors",
    )


# ===== Dataset CRUD Endpoints =====

@router.get("/", response_model=RAGDatasetListResponse)
async def list_datasets(
    page: int = Query(1, ge=1, description="Page number"),
    page_size: int = Query(10, ge=1, le=100, description="Items per page"),
    status_filter: Optional[str] = Query(None, description="Filter by status"),
    domain_filter: Optional[str] = Query(None, description="Filter by domain"),
    search: Optional[str] = Query(None, description="Search by name"),
    db: AsyncSession = Depends(get_db),
):
    """
    List all RAG datasets with pagination and filtering.
    """
    query = select(RAGDataset)
    
    # Apply filters
    if status_filter:
        query = query.where(RAGDataset.status == status_filter)
    if domain_filter:
        query = query.where(RAGDataset.domain_tag == domain_filter)
    if search:
        query = query.where(RAGDataset.name.ilike(f"%{search}%"))
    
    # Get total count
    count_query = select(func.count()).select_from(query.subquery())
    total = await db.scalar(count_query) or 0
    
    # Apply pagination
    query = query.offset((page - 1) * page_size).limit(page_size)
    query = query.order_by(RAGDataset.upload_ts.desc())
    
    result = await db.execute(query)
    datasets = result.scalars().all()
    
    return RAGDatasetListResponse(
        datasets=[RAGDatasetResponse.model_validate(d) for d in datasets],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/summary", response_model=ValidationSummary)
async def get_validation_summary(
    db: AsyncSession = Depends(get_db),
):
    """
    Get validation summary statistics across all datasets.
    """
    # Get dataset counts by status
    result = await db.execute(
        select(
            RAGDataset.status,
            func.count(RAGDataset.id).label("count"),
            func.sum(RAGDataset.row_count).label("total_rows"),
        ).group_by(RAGDataset.status)
    )
    status_counts = {row.status: {"count": row.count, "rows": row.total_rows or 0} for row in result}
    
    # Get domain distribution
    result = await db.execute(
        select(
            RAGDataset.domain_tag,
            func.count(RAGDataset.id).label("count"),
        ).group_by(RAGDataset.domain_tag)
    )
    domain_dist = {row.domain_tag: row.count for row in result}
    
    # Calculate totals
    total_datasets = sum(s["count"] for s in status_counts.values())
    total_rows = sum(s["rows"] for s in status_counts.values())
    valid_count = status_counts.get("valid", {"count": 0})["count"]
    
    return ValidationSummary(
        total_datasets=total_datasets,
        total_rows=total_rows,
        valid_count=valid_count,
        invalid_count=status_counts.get("invalid", {"count": 0})["count"],
        processing_count=status_counts.get("processing", {"count": 0})["count"],
        valid_percentage=round((valid_count / total_datasets * 100) if total_datasets > 0 else 0, 2),
        avg_question_length=0,  # TODO: Calculate from rows
        avg_answer_length=0,    # TODO: Calculate from rows
        domain_distribution=domain_dist,
    )


@router.get("/{dataset_id}", response_model=RAGDatasetDetailResponse)
async def get_dataset(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific dataset with all rows and versions.
    """
    result = await db.execute(
        select(RAGDataset).where(RAGDataset.id == dataset_id)
    )
    dataset = result.scalar_one_or_none()
    
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )
    
    return RAGDatasetDetailResponse.model_validate(dataset)


@router.get("/{dataset_id}/versions", response_model=List[RAGDatasetVersionResponse])
async def list_dataset_versions(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    List all versions of a dataset.
    """
    # Verify dataset exists
    result = await db.execute(
        select(RAGDataset).where(RAGDataset.id == dataset_id)
    )
    dataset = result.scalar_one_or_none()
    
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )
    
    # Get versions
    result = await db.execute(
        select(RAGDatasetVersion)
        .where(RAGDatasetVersion.dataset_id == dataset_id)
        .order_by(RAGDatasetVersion.upload_ts.desc())
    )
    versions = result.scalars().all()
    
    return [RAGDatasetVersionResponse.model_validate(v) for v in versions]


@router.get("/{dataset_id}/preview", response_model=DatasetPreviewResponse)
async def preview_dataset(
    dataset_id: UUID,
    limit: int = Query(50, ge=1, le=100, description="Number of rows to preview"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a preview of dataset rows (current version).
    """
    # Get dataset
    result = await db.execute(
        select(RAGDataset).where(RAGDataset.id == dataset_id)
    )
    dataset = result.scalar_one_or_none()
    
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )
    
    # Get preview rows
    result = await db.execute(
        select(RAGDatasetRow)
        .where(RAGDatasetRow.dataset_id == dataset_id)
        .limit(limit)
    )
    rows = result.scalars().all()
    
    return DatasetPreviewResponse(
        dataset=RAGDatasetResponse.model_validate(dataset),
        rows=[RAGDatasetRowResponse.model_validate(r) for r in rows],
        total_rows=dataset.row_count,
        preview_limit=limit,
    )


@router.get("/{dataset_id}/versions/{version}/preview", response_model=VersionPreviewResponse)
async def preview_version(
    dataset_id: UUID,
    version: str,
    limit: int = Query(50, ge=1, le=100, description="Number of rows to preview"),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a preview of rows for a specific dataset version.
    """
    # Verify dataset and version exist
    result = await db.execute(
        select(RAGDatasetVersion)
        .where(RAGDatasetVersion.dataset_id == dataset_id)
        .where(RAGDatasetVersion.version == version)
    )
    version_record = result.scalar_one_or_none()
    
    if not version_record:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} version {version} not found",
        )
    
    # Get preview rows
    # Note: In a full implementation, rows would be linked to versions
    # For MVP, we return rows from the dataset
    result = await db.execute(
        select(RAGDatasetRow)
        .where(RAGDatasetRow.dataset_id == dataset_id)
        .limit(limit)
    )
    rows = result.scalars().all()
    
    return VersionPreviewResponse(
        dataset_id=dataset_id,
        version=version,
        rows=[RAGDatasetRowResponse.model_validate(r) for r in rows],
        total_rows=version_record.row_count,
        preview_limit=limit,
    )


@router.post("/", response_model=RAGDatasetResponse, status_code=status.HTTP_201_CREATED)
async def create_dataset(
    dataset: RAGDatasetCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new dataset (metadata only).
    Use /upload endpoint to upload data file.
    """
    db_dataset = RAGDataset(
        name=dataset.name,
        domain_tag=dataset.domain_tag,
        status="processing",
    )
    db.add(db_dataset)
    await db.commit()
    await db.refresh(db_dataset)
    
    return RAGDatasetResponse.model_validate(db_dataset)


@router.put("/{dataset_id}", response_model=RAGDatasetResponse)
async def update_dataset(
    dataset_id: UUID,
    dataset_update: RAGDatasetUpdate,
    db: AsyncSession = Depends(get_db),
):
    """
    Update dataset metadata.
    """
    result = await db.execute(
        select(RAGDataset).where(RAGDataset.id == dataset_id)
    )
    dataset = result.scalar_one_or_none()
    
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )
    
    # Update fields
    update_data = dataset_update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(dataset, field, value)
    
    await db.commit()
    await db.refresh(dataset)
    
    return RAGDatasetResponse.model_validate(dataset)


@router.delete("/{dataset_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_dataset(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a dataset and all its rows/versions.
    Also deletes files from Supabase Storage.
    """
    result = await db.execute(
        select(RAGDataset).where(RAGDataset.id == dataset_id)
    )
    dataset = result.scalar_one_or_none()
    
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )
    
    # Try to delete files from storage
    try:
        storage = get_storage_client()
        await storage.delete_folder(RAG_DATASETS_BUCKET, f"{dataset_id}/")
    except ValueError:
        # Supabase not configured - skip storage deletion
        pass
    except Exception:
        # Storage deletion failed - log but continue with DB deletion
        pass
    
    await db.delete(dataset)
    await db.commit()


@router.post("/{dataset_id}/validate")
async def validate_dataset(
    dataset_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    Re-validate a dataset and update its status.
    """
    result = await db.execute(
        select(RAGDataset).where(RAGDataset.id == dataset_id)
    )
    dataset = result.scalar_one_or_none()
    
    if not dataset:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Dataset {dataset_id} not found",
        )
    
    # Get all rows for this dataset
    result = await db.execute(
        select(RAGDatasetRow).where(RAGDatasetRow.dataset_id == dataset_id)
    )
    rows = result.scalars().all()
    
    # Check for validation issues
    duplicates = 0
    missing_questions = 0
    missing_answers = 0
    
    row_ids_seen = set()
    for row in rows:
        if row.row_id in row_ids_seen:
            duplicates += 1
        row_ids_seen.add(row.row_id)
        
        if not row.question or row.question.strip() == "":
            missing_questions += 1
        if not row.gold_answer or row.gold_answer.strip() == "":
            missing_answers += 1
    
    # Determine status
    is_valid = duplicates == 0 and missing_questions == 0 and missing_answers == 0
    new_status = "valid" if is_valid else "invalid"
    
    # Update dataset status
    dataset.status = new_status
    await db.commit()
    
    return {
        "dataset_id": str(dataset_id),
        "status": new_status,
        "validation_summary": {
            "duplicates": duplicates,
            "missing_questions": missing_questions,
            "missing_answers": missing_answers,
            "encoding": "utf-8 ok",
        },
        "message": "Validation completed",
    }
