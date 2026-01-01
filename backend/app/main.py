"""
AEC Backend - FastAPI Application

AI Evaluation Console Backend API
Provides endpoints for RAG dataset management, evaluation, and more.
"""

from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import init_db, close_db
from app.api.v1 import api_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.
    Handles startup and shutdown events.
    """
    # Startup
    print(f"Starting {settings.app_name}...")
    print(f"Environment: {settings.app_env}")
    print(f"Database: {settings.get_database_url()[:50]}...")
    
    # Initialize database tables
    await init_db()
    print("Database initialized")
    
    yield
    
    # Shutdown
    print(f"Shutting down {settings.app_name}...")
    await close_db()
    print("Database connections closed")


# Create FastAPI application
app = FastAPI(
    title=settings.app_name,
    description="""
    ## AI Evaluation Console (AEC) Backend API
    
    Provides RESTful endpoints for:
    - **RAG Datasets**: Manage golden datasets for RAG evaluation
    - **Evaluations**: Run and track RAG pipeline evaluations
    - **Simulations**: Simulate RAG scenarios
    - **Synthetic Data**: Generate test data
    
    ### Authentication
    API endpoints require authentication via Bearer token.
    """,
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs" if settings.debug else None,
    redoc_url="/redoc" if settings.debug else None,
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(api_router, prefix="/api/v1")


# ===== Health Check Endpoints =====

@app.get("/", tags=["Health"])
async def root():
    """Root endpoint - API information."""
    return {
        "name": settings.app_name,
        "version": "1.0.0",
        "status": "healthy",
        "docs": "/docs" if settings.debug else "disabled",
    }


@app.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint for monitoring."""
    return {
        "status": "healthy",
        "environment": settings.app_env,
    }
