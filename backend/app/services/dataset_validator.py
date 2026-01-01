"""
Dataset Validation Service

Validates uploaded CSV/Excel files for RAG golden datasets.
Checks for required columns, unique row IDs, empty values, and encoding.
"""

import io
import json
import hashlib
from typing import Dict, List, Any, Tuple, Optional
from dataclasses import dataclass, asdict

import pandas as pd


@dataclass
class ValidationReport:
    """
    Validation results for an uploaded dataset file.
    """
    status: str  # "valid", "invalid", or "processing"
    duplicates: int
    missing_questions: int
    missing_answers: int
    encoding: str
    errors: List[str]
    row_count: int
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for JSON serialization."""
        return asdict(self)
    
    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), indent=2)
    
    @property
    def is_valid(self) -> bool:
        """Check if dataset passed validation."""
        return self.status == "valid"


# Required columns in the uploaded file
REQUIRED_COLUMNS = ["row_id", "question", "gold_answer"]

# Optional columns
OPTIONAL_COLUMNS = ["context_ids", "tags"]


def validate_file(
    file_content: bytes,
    filename: str,
) -> Tuple[ValidationReport, Optional[pd.DataFrame]]:
    """
    Validate an uploaded dataset file (CSV or Excel).
    
    Args:
        file_content: Raw file bytes
        filename: Original filename (used to detect format)
        
    Returns:
        Tuple of (ValidationReport, DataFrame or None if parsing failed)
    """
    errors: List[str] = []
    
    # Check encoding
    encoding_status = check_encoding(file_content)
    if encoding_status != "utf-8 ok":
        errors.append(f"Encoding error: {encoding_status}")
    
    # Parse file based on extension
    df = None
    try:
        if filename.lower().endswith(".csv"):
            df = parse_csv(file_content)
        elif filename.lower().endswith((".xlsx", ".xls")):
            df = parse_excel(file_content)
        else:
            errors.append(f"Unsupported file format: {filename}")
            return ValidationReport(
                status="invalid",
                duplicates=0,
                missing_questions=0,
                missing_answers=0,
                encoding=encoding_status,
                errors=errors,
                row_count=0,
            ), None
    except Exception as e:
        errors.append(f"Failed to parse file: {str(e)}")
        return ValidationReport(
            status="invalid",
            duplicates=0,
            missing_questions=0,
            missing_answers=0,
            encoding=encoding_status,
            errors=errors,
            row_count=0,
        ), None
    
    # Check required columns
    column_errors = check_required_columns(df)
    errors.extend(column_errors)
    
    if column_errors:
        # Cannot proceed without required columns
        return ValidationReport(
            status="invalid",
            duplicates=0,
            missing_questions=0,
            missing_answers=0,
            encoding=encoding_status,
            errors=errors,
            row_count=len(df),
        ), df
    
    # Check for duplicate row_ids
    duplicates = check_unique_row_ids(df)
    if duplicates > 0:
        errors.append(f"Found {duplicates} duplicate row_id values")
    
    # Check for empty values
    missing_questions, missing_answers = check_empty_values(df)
    if missing_questions > 0:
        errors.append(f"Found {missing_questions} rows with empty questions")
    if missing_answers > 0:
        errors.append(f"Found {missing_answers} rows with empty gold_answers")
    
    # Check context_ids if present
    if "context_ids" in df.columns:
        empty_context = check_empty_context_ids(df)
        if empty_context > 0:
            # Warning only, not an error
            pass
    
    # Determine overall status
    has_critical_errors = (
        duplicates > 0 or
        missing_questions > 0 or
        missing_answers > 0 or
        encoding_status != "utf-8 ok" or
        len(column_errors) > 0
    )
    
    status = "invalid" if has_critical_errors else "valid"
    
    return ValidationReport(
        status=status,
        duplicates=duplicates,
        missing_questions=missing_questions,
        missing_answers=missing_answers,
        encoding=encoding_status,
        errors=errors,
        row_count=len(df),
    ), df


def parse_csv(content: bytes) -> pd.DataFrame:
    """
    Parse CSV file content into DataFrame.
    
    Args:
        content: Raw CSV bytes
        
    Returns:
        pandas DataFrame
    """
    return pd.read_csv(io.BytesIO(content), encoding="utf-8")


def parse_excel(content: bytes) -> pd.DataFrame:
    """
    Parse Excel file content into DataFrame.
    
    Args:
        content: Raw Excel bytes
        
    Returns:
        pandas DataFrame (first sheet)
    """
    return pd.read_excel(io.BytesIO(content), engine="openpyxl")


def check_required_columns(df: pd.DataFrame) -> List[str]:
    """
    Check if all required columns exist in DataFrame.
    
    Args:
        df: pandas DataFrame
        
    Returns:
        List of error messages for missing columns
    """
    errors = []
    # Normalize column names for comparison
    actual_columns = [col.lower().strip() for col in df.columns]
    
    for required_col in REQUIRED_COLUMNS:
        if required_col.lower() not in actual_columns:
            errors.append(f"Missing required column: {required_col}")
    
    return errors


def check_unique_row_ids(df: pd.DataFrame) -> int:
    """
    Check for duplicate row_id values.
    
    Args:
        df: pandas DataFrame
        
    Returns:
        Number of duplicate row_id values
    """
    # Find the row_id column (case-insensitive)
    row_id_col = None
    for col in df.columns:
        if col.lower().strip() == "row_id":
            row_id_col = col
            break
    
    if row_id_col is None:
        return 0
    
    duplicates = df[row_id_col].duplicated().sum()
    return int(duplicates)


def check_empty_values(df: pd.DataFrame) -> Tuple[int, int]:
    """
    Check for empty/null values in question and gold_answer columns.
    
    Args:
        df: pandas DataFrame
        
    Returns:
        Tuple of (missing_questions, missing_answers)
    """
    # Find columns (case-insensitive)
    question_col = None
    answer_col = None
    
    for col in df.columns:
        col_lower = col.lower().strip()
        if col_lower == "question":
            question_col = col
        elif col_lower == "gold_answer":
            answer_col = col
    
    missing_questions = 0
    missing_answers = 0
    
    if question_col:
        missing_questions = df[question_col].isna().sum() + (df[question_col] == "").sum()
    
    if answer_col:
        missing_answers = df[answer_col].isna().sum() + (df[answer_col] == "").sum()
    
    return int(missing_questions), int(missing_answers)


def check_empty_context_ids(df: pd.DataFrame) -> int:
    """
    Check for empty context_ids values (warning only).
    
    Args:
        df: pandas DataFrame
        
    Returns:
        Number of rows with empty context_ids
    """
    # Find context_ids column (case-insensitive)
    context_col = None
    for col in df.columns:
        if col.lower().strip() == "context_ids":
            context_col = col
            break
    
    if context_col is None:
        return 0
    
    empty_count = df[context_col].isna().sum() + (df[context_col] == "").sum()
    return int(empty_count)


def check_encoding(content: bytes) -> str:
    """
    Check if file content is valid UTF-8.
    
    Args:
        content: Raw file bytes
        
    Returns:
        "utf-8 ok" if valid, error message otherwise
    """
    try:
        content.decode("utf-8")
        return "utf-8 ok"
    except UnicodeDecodeError as e:
        return f"Invalid UTF-8 at position {e.start}"


def generate_checksum(content: bytes) -> str:
    """
    Generate SHA256 checksum for file content.
    
    Args:
        content: File content as bytes
        
    Returns:
        Hex-encoded SHA256 hash string
    """
    return hashlib.sha256(content).hexdigest()


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """
    Normalize column names to lowercase with underscores.
    
    Args:
        df: pandas DataFrame
        
    Returns:
        DataFrame with normalized column names
    """
    df.columns = [col.lower().strip().replace(" ", "_") for col in df.columns]
    return df


def parse_tags_column(df: pd.DataFrame) -> pd.DataFrame:
    """
    Parse tags column from string to JSON if present.
    
    Args:
        df: pandas DataFrame
        
    Returns:
        DataFrame with parsed tags
    """
    if "tags" not in df.columns:
        return df
    
    def parse_tag(value):
        if pd.isna(value) or value == "":
            return {}
        if isinstance(value, dict):
            return value
        try:
            return json.loads(value)
        except (json.JSONDecodeError, TypeError):
            return {"raw": str(value)}
    
    df["tags"] = df["tags"].apply(parse_tag)
    return df
