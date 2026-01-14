"""
API v1 Router

Aggregates all API v1 endpoints.
"""

from fastapi import APIRouter

from app.api.v1.endpoints import datasets
from app.api.v1.endpoints.rag_evaluation import router as rag_eval_router
from app.api.v1.endpoints.synthetic import router as synthetic_router

api_router = APIRouter()

# Include endpoint routers
api_router.include_router(
    datasets.router, 
    prefix="/datasets", 
    tags=["RAG Datasets"]
)

api_router.include_router(
    rag_eval_router,
    prefix="/rag/evaluation",
    tags=["RAG Evaluation"]
)
print("DEBUG: RAG Evaluation router included")

api_router.include_router(
    synthetic_router,
    prefix="/rag/synthetic",
    tags=["Synthetic Data Generation"]
)
print("DEBUG: Synthetic Data router included")

