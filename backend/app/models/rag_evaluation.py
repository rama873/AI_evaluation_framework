from sqlalchemy import Column, String, Integer, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid

from app.core.database import Base

class RAGEvaluationRun(Base):
    __tablename__ = "rag_evaluation_runs"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("rag_datasets.id"), nullable=False)
    dataset_version = Column(String, nullable=False)
    
    # Configuration used for this run
    config = Column(JSONB, nullable=False, default={})
    
    # Run statistics
    total_queries = Column(Integer, default=0)
    
    # Results
    aggregated_metrics = Column(JSONB, default={})
    charts = Column(JSONB, default={})
    
    # Status and Readiness
    production_ready = Column(Boolean, default=False)
    pass_fail_summary = Column(Text, nullable=True)
    status = Column(String, default="queued")  # queued, running, completed, failed
    
    # Timestamps
    run_ts = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    dataset = relationship("RAGDataset", backref="evaluation_runs")
