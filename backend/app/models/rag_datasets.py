"""
RAG Datasets SQLAlchemy Models

Defines the database schema for RAG dataset management:
- rag_datasets: Main dataset metadata
- rag_dataset_rows: Individual Q/A pairs within datasets
- rag_dataset_versions: Version history for datasets
"""

import uuid
from datetime import datetime
from typing import List, Optional, Dict, Any

from sqlalchemy import (
    String, 
    Text, 
    Integer, 
    Boolean,
    ForeignKey, 
    TIMESTAMP,
    CheckConstraint,
    Index,
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.core.database import Base


class RAGDataset(Base):
    """
    Main dataset table storing metadata about uploaded datasets.
    
    Attributes:
        id: Unique identifier for the dataset
        name: Human-readable dataset name
        domain_tag: Category/domain classification (e.g., "Customer Service", "Legal")
        current_version: Current active version (e.g., "v1", "v2")
        row_count: Total number of Q/A pairs in the dataset
        status: Current status - "valid", "invalid", or "processing"
        upload_ts: Timestamp when dataset was uploaded
        checksum: SHA256 hash of the dataset file for integrity verification
    """
    
    __tablename__ = "rag_datasets"
    
    # Primary Key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        primary_key=True, 
        default=uuid.uuid4,
        comment="Unique dataset identifier"
    )
    
    # Dataset Info
    name: Mapped[str] = mapped_column(
        Text, 
        nullable=False,
        comment="Human-readable dataset name"
    )
    
    domain_tag: Mapped[str] = mapped_column(
        Text, 
        nullable=False,
        comment="Domain/category classification"
    )
    
    current_version: Mapped[str] = mapped_column(
        Text, 
        nullable=False, 
        default="v1",
        comment="Current active version"
    )
    
    row_count: Mapped[int] = mapped_column(
        Integer, 
        nullable=False, 
        default=0,
        comment="Total Q/A pairs count"
    )
    
    status: Mapped[str] = mapped_column(
        Text, 
        nullable=False, 
        default="processing",
        comment="Dataset status: valid, invalid, processing"
    )
    
    upload_ts: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), 
        nullable=False,
        server_default=func.now(),
        comment="Upload timestamp"
    )
    
    checksum: Mapped[Optional[str]] = mapped_column(
        Text, 
        nullable=True,
        comment="SHA256 hash of dataset file"
    )
    
    # Synthetic Data Fields
    is_synthetic: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default="false",
        comment="Flag indicating if dataset is synthetically generated"
    )
    
    source_dataset_ids: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
        comment="List of source dataset IDs used for synthetic generation"
    )
    
    generation_config: Mapped[Optional[Dict[str, Any]]] = mapped_column(
        JSONB,
        nullable=True,
        comment="Configuration used for synthetic data generation"
    )
    
    # Relationships
    rows: Mapped[List["RAGDatasetRow"]] = relationship(
        "RAGDatasetRow",
        back_populates="dataset",
        cascade="all, delete-orphan",
        lazy="selectin"
    )
    
    versions: Mapped[List["RAGDatasetVersion"]] = relationship(
        "RAGDatasetVersion",
        back_populates="dataset",
        cascade="all, delete-orphan",
        lazy="selectin"
    )
    
    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('valid', 'invalid', 'processing')",
            name="ck_rag_datasets_status"
        ),
        Index("ix_rag_datasets_domain_tag", "domain_tag"),
        Index("ix_rag_datasets_status", "status"),
        {"comment": "Main RAG evaluation datasets"}
    )
    
    def __repr__(self) -> str:
        return f"<RAGDataset(id={self.id}, name='{self.name}', version='{self.current_version}')>"


class RAGDatasetRow(Base):
    """
    Individual Q/A pairs within a dataset.
    
    Attributes:
        id: Unique identifier for the row
        dataset_id: Foreign key to parent dataset
        row_id: Original row identifier from uploaded file
        question: The question text
        gold_answer: The expected/gold answer
        context_ids: Comma-separated document references for retrieval
        tags: JSONB field for flexible metadata (intent, difficulty, answer_type, etc.)
        created_ts: Timestamp when row was created
    """
    
    __tablename__ = "rag_dataset_rows"
    
    # Primary Key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        primary_key=True, 
        default=uuid.uuid4,
        comment="Unique row identifier"
    )
    
    # Foreign Key
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("rag_datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Reference to parent dataset"
    )
    
    # Row Data
    row_id: Mapped[str] = mapped_column(
        Text, 
        nullable=False,
        comment="Original row ID from uploaded file"
    )
    
    question: Mapped[str] = mapped_column(
        Text, 
        nullable=False,
        comment="Question text"
    )
    
    gold_answer: Mapped[str] = mapped_column(
        Text, 
        nullable=False,
        comment="Expected/gold answer"
    )
    
    context_ids: Mapped[Optional[str]] = mapped_column(
        Text, 
        nullable=True,
        comment="Comma-separated document reference IDs"
    )
    
    tags: Mapped[Optional[dict]] = mapped_column(
        JSONB, 
        nullable=True,
        default=dict,
        comment="Flexible metadata: intent, difficulty, answer_type, etc."
    )
    
    created_ts: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), 
        nullable=False,
        server_default=func.now(),
        comment="Row creation timestamp"
    )
    
    # Synthetic Data Fields
    source_row_id: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Reference to original source row ID for synthetic data"
    )
    
    generation_type: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Type of synthetic generation: paraphrase, multihop, adversarial, unanswerable"
    )
    
    difficulty: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Difficulty level: easy, medium, hard"
    )
    
    expected_behavior: Mapped[Optional[str]] = mapped_column(
        Text,
        nullable=True,
        comment="Expected evaluation behavior: answerable, unanswerable, multihop"
    )
    
    # Relationships
    dataset: Mapped["RAGDataset"] = relationship(
        "RAGDataset",
        back_populates="rows"
    )
    
    # Indexes
    __table_args__ = (
        Index("ix_rag_dataset_rows_dataset_id", "dataset_id"),
        {"comment": "Individual Q/A pairs in RAG datasets"}
    )
    
    def __repr__(self) -> str:
        return f"<RAGDatasetRow(id={self.id}, row_id='{self.row_id}')>"
    
    @property
    def context_ids_list(self) -> List[str]:
        """Parse context_ids string into a list."""
        if not self.context_ids:
            return []
        return [cid.strip() for cid in self.context_ids.split(",")]


class RAGDatasetVersion(Base):
    """
    Version history for datasets.
    Tracks all versions uploaded for a dataset.
    
    Attributes:
        id: Unique identifier for the version
        dataset_id: Foreign key to parent dataset
        version: Version label (e.g., "v1", "v2")
        file_path: Path where the original CSV/Excel file is stored
        row_count: Number of rows in this version
        status: Version status - "valid", "invalid", or "processing"
        checksum: SHA256 hash of the version file
        upload_ts: Timestamp when this version was uploaded
    """
    
    __tablename__ = "rag_dataset_versions"
    
    # Primary Key
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), 
        primary_key=True, 
        default=uuid.uuid4,
        comment="Unique version identifier"
    )
    
    # Foreign Key
    dataset_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("rag_datasets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
        comment="Reference to parent dataset"
    )
    
    # Version Info
    version: Mapped[str] = mapped_column(
        Text, 
        nullable=False,
        comment="Version label (v1, v2, etc.)"
    )
    
    file_path: Mapped[str] = mapped_column(
        Text, 
        nullable=False,
        comment="Path to stored CSV/Excel file"
    )
    
    row_count: Mapped[int] = mapped_column(
        Integer, 
        nullable=False, 
        default=0,
        comment="Number of rows in this version"
    )
    
    status: Mapped[str] = mapped_column(
        Text, 
        nullable=False, 
        default="processing",
        comment="Version status: valid, invalid, processing"
    )
    
    checksum: Mapped[Optional[str]] = mapped_column(
        Text, 
        nullable=True,
        comment="SHA256 hash of version file"
    )
    
    upload_ts: Mapped[datetime] = mapped_column(
        TIMESTAMP(timezone=True), 
        nullable=False,
        server_default=func.now(),
        comment="Version upload timestamp"
    )
    
    # Relationships
    dataset: Mapped["RAGDataset"] = relationship(
        "RAGDataset",
        back_populates="versions"
    )
    
    # Constraints
    __table_args__ = (
        CheckConstraint(
            "status IN ('valid', 'invalid', 'processing')",
            name="ck_rag_dataset_versions_status"
        ),
        Index("ix_rag_dataset_versions_dataset_id", "dataset_id"),
        Index("ix_rag_dataset_versions_version", "version"),
        {"comment": "Version history for RAG datasets"}
    )
    
    def __repr__(self) -> str:
        return f"<RAGDatasetVersion(id={self.id}, version='{self.version}', status='{self.status}')>"
