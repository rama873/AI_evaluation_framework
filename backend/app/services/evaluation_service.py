import pandas as pd
import io
import uuid
import json
from typing import Dict, Any, List, Tuple
from datetime import datetime

# In-memory storage for temporary uploads (replace with Redis/Storage in prod)
TEMP_UPLOADS = {}

class EvaluationService:
    @staticmethod
    async def validate_model_output(file_content: bytes, filename: str) -> Tuple[Dict[str, Any], int, str]:
        """
        Validates the uploaded model output file.
        Returns: (validation_summary, row_count, status)
        """
        try:
            if filename.lower().endswith('.csv'):
                df = pd.read_csv(io.BytesIO(file_content))
            elif filename.lower().endswith(('.xlsx', '.xls')):
                df = pd.read_excel(io.BytesIO(file_content))
            else:
                return {"error": "Unsupported file format"}, 0, "invalid"

            # Normalize columns
            df.columns = [c.lower().strip().replace(' ', '_') for c in df.columns]
            
            required_columns = {'id', 'question', 'model_answer', 'retrieved_context'}
            missing_columns = required_columns - set(df.columns)
            
            if missing_columns:
                return {
                    "error": f"Missing required columns: {', '.join(missing_columns)}",
                    "columns_found": list(df.columns)
                }, len(df), "invalid"

            # Validation stats
            duplicates = df['id'].duplicated().sum()
            missing_answers = df['model_answer'].isna().sum()
            missing_context = df['retrieved_context'].isna().sum()
            
            summary = {
                "duplicates": int(duplicates),
                "missing_answers": int(missing_answers),
                "missing_context": int(missing_context),
                "encoding": "utf-8" # Assuming utf-8 for now
            }
            
            status = "valid" if missing_answers == 0 and missing_context == 0 else "invalid"
            
            return summary, len(df), status

        except Exception as e:
            return {"error": str(e)}, 0, "invalid"

    @staticmethod
    def store_temp_upload(file_content: bytes) -> uuid.UUID:
        """Stores file content temporarily and returns an ID."""
        upload_id = uuid.uuid4()
        TEMP_UPLOADS[str(upload_id)] = file_content
        return upload_id

    @staticmethod
    def get_temp_upload(upload_id: uuid.UUID) -> bytes:
        """Retrieves temporary file content."""
        return TEMP_UPLOADS.get(str(upload_id))

    @staticmethod
    async def run_evaluation(run_id: uuid.UUID, dataset_id: uuid.UUID, upload_id: uuid.UUID, config: Dict[str, Any], db_session):
        """
        Background task to run the evaluation pipeline.
        Mocks the actual LLM-as-Judge process for MVP.
        """
        from app.models import RAGEvaluationRun, RAGDataset
        from sqlalchemy import select
        import asyncio
        import random

        print(f"Starting evaluation run {run_id}...")
        
        # Simulate processing time
        await asyncio.sleep(5)
        
        # Fetch run record
        result = await db_session.execute(select(RAGEvaluationRun).where(RAGEvaluationRun.id == run_id))
        run = result.scalar_one_or_none()
        
        if not run:
            print(f"Run {run_id} not found!")
            return

        try:
            # Mock Results Generation
            # In real implementation: Load Golden Dataset, Load Model Output, Compare
            
            total_queries = 150 # Mock
            
            # Mock Metrics
            recall = 0.7 + (random.random() * 0.2)
            faithfulness = 0.8 + (random.random() * 0.15)
            relevancy = 0.75 + (random.random() * 0.2)
            
            aggregated_metrics = {
                "recall_5": round(recall, 2),
                "mrr": round(recall - 0.1, 2),
                "faithfulness_avg": round(faithfulness, 2),
                "relevancy_avg": round(relevancy, 2),
                "context_precision_avg": round(0.85, 2),
                "hallucination_rate": round(1.0 - faithfulness, 2)
            }
            
            # Mock Charts
            charts = {
                "recall_at_k": [0.5, 0.6, 0.7, 0.75, 0.8],
                "relevancy_histogram": [5, 15, 30, 60, 40],
                "faithfulness_vs_relevancy_scatter": [
                    {"x": 0.8, "y": 0.9}, {"x": 0.7, "y": 0.85}, {"x": 0.9, "y": 0.95}
                ]
            }
            
            # Check Thresholds
            thresholds = config.get("thresholds", {})
            passed = True
            fail_reasons = []
            
            if aggregated_metrics["recall_5"] < thresholds.get("recall_5", 0):
                passed = False
                fail_reasons.append("Recall below threshold")
            
            if aggregated_metrics["faithfulness_avg"] < thresholds.get("faithfulness", 0):
                passed = False
                fail_reasons.append("Faithfulness below threshold")

            # Update DB
            run.total_queries = total_queries
            run.aggregated_metrics = aggregated_metrics
            run.charts = charts
            run.production_ready = passed
            run.pass_fail_summary = "Passed all checks" if passed else f"Failed: {', '.join(fail_reasons)}"
            run.status = "completed"
            
            await db_session.commit()
            print(f"Evaluation run {run_id} completed.")

        except Exception as e:
            print(f"Evaluation failed: {e}")
            run.status = "failed"
            run.pass_fail_summary = f"Error: {str(e)}"
            await db_session.commit()
