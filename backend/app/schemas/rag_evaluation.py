from datetime import datetime
from typing import List, Optional, Dict, Any
from uuid import UUID

from pydantic import BaseModel, Field, ConfigDict

# ===== Upload Schemas =====

class EvaluationUploadResponse(BaseModel):
    evaluation_upload_id: UUID
    row_count: int
    validation_summary: Dict[str, Any]
    status: str

# ===== Start Schemas =====

class EvaluationStartRequest(BaseModel):
    dataset_id: UUID
    dataset_version: str
    evaluation_upload_id: UUID
    retriever_top_k: int = Field(5, ge=1)
    metrics: List[str] = Field(default_factory=lambda: ["recall", "faithfulness", "answer_relevancy"])
    thresholds: Dict[str, float] = Field(default_factory=dict)

class EvaluationStartResponse(BaseModel):
    run_id: UUID
    status: str

# ===== Result Schemas =====

class EvaluationResultResponse(BaseModel):
    run_id: UUID
    dataset_used: str
    total_queries: int
    aggregated_metrics: Dict[str, float]
    charts: Dict[str, List[Any]]
    production_ready: bool
    pass_fail_summary: Optional[str]
    status: str
    
    model_config = ConfigDict(from_attributes=True)
