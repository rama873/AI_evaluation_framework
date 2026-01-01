from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, BackgroundTasks, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID

from app.core.database import get_db
from app.models import RAGEvaluationRun, RAGDataset
from app.schemas import (
    EvaluationUploadResponse,
    EvaluationStartRequest,
    EvaluationStartResponse,
    EvaluationResultResponse
)
from app.services.evaluation_service import EvaluationService

router = APIRouter()

@router.post("/upload", response_model=EvaluationUploadResponse)
async def upload_evaluation_file(
    file: UploadFile = File(...)
):
    """
    Upload model output file for validation.
    """
    content = await file.read()
    filename = file.filename or "unknown.csv"
    
    summary, row_count, status_val = await EvaluationService.validate_model_output(content, filename)
    
    if "error" in summary:
        raise HTTPException(status_code=400, detail=summary["error"])
        
    upload_id = EvaluationService.store_temp_upload(content)
    
    return EvaluationUploadResponse(
        evaluation_upload_id=upload_id,
        row_count=row_count,
        validation_summary=summary,
        status=status_val
    )

@router.post("/start", response_model=EvaluationStartResponse)
async def start_evaluation(
    request: EvaluationStartRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db)
):
    """
    Start the RAG evaluation process.
    """
    # Verify dataset exists
    result = await db.execute(select(RAGDataset).where(RAGDataset.id == request.dataset_id))
    dataset = result.scalar_one_or_none()
    
    if not dataset:
        raise HTTPException(status_code=404, detail="Dataset not found")
        
    # Verify upload exists (in temp storage)
    if not EvaluationService.get_temp_upload(request.evaluation_upload_id):
        raise HTTPException(status_code=400, detail="Evaluation upload not found or expired")

    # Create Run Record
    new_run = RAGEvaluationRun(
        dataset_id=request.dataset_id,
        dataset_version=request.dataset_version,
        config={
            "retriever_top_k": request.retriever_top_k,
            "metrics": request.metrics,
            "thresholds": request.thresholds
        },
        status="queued"
    )
    
    db.add(new_run)
    await db.commit()
    await db.refresh(new_run)
    
    # Trigger Background Task
    # Note: We need to pass a new DB session to the background task in a real app, 
    # or handle session lifecycle carefully. For this MVP, we'll assume the service 
    # handles it or we pass the ID and let the service create a session.
    # Since `EvaluationService.run_evaluation` expects a session, we need to be careful.
    # A better pattern for background tasks with DB is to instantiate a new session within the task.
    
    # Refactoring Service to handle session creation internally would be better, 
    # but for now, let's pass the IDs and let the service logic (which we'll wrap) handle it.
    
    # We'll define a wrapper here to handle the async session for the background task
    async def run_eval_wrapper(run_id, dataset_id, upload_id, config):
        async for session in get_db():
            await EvaluationService.run_evaluation(run_id, dataset_id, upload_id, config, session)
            break # Use one session then exit

    background_tasks.add_task(
        run_eval_wrapper,
        new_run.id,
        request.dataset_id,
        request.evaluation_upload_id,
        new_run.config
    )
    
    return EvaluationStartResponse(run_id=new_run.id, status="queued")

@router.get("/{run_id}/results", response_model=EvaluationResultResponse)
async def get_evaluation_results(
    run_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """
    Get results of an evaluation run.
    """
    result = await db.execute(select(RAGEvaluationRun).where(RAGEvaluationRun.id == run_id))
    run = result.scalar_one_or_none()
    
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
        
    # Fetch dataset name for response
    ds_result = await db.execute(select(RAGDataset).where(RAGDataset.id == run.dataset_id))
    dataset = ds_result.scalar_one_or_none()
    dataset_name = dataset.name if dataset else "Unknown Dataset"
    
    return EvaluationResultResponse(
        run_id=run.id,
        dataset_used=f"{dataset_name} ({run.dataset_version})",
        total_queries=run.total_queries,
        aggregated_metrics=run.aggregated_metrics,
        charts=run.charts,
        production_ready=run.production_ready,
        pass_fail_summary=run.pass_fail_summary,
        status=run.status
    )
