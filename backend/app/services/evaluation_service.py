import pandas as pd
import io
import uuid
import json
import asyncio
from typing import Dict, Any, List, Tuple, Optional
from datetime import datetime

# DeepEval imports
from deepeval.test_case import LLMTestCase
from deepeval.metrics import (
    AnswerRelevancyMetric,
    FaithfulnessMetric,
    ContextualPrecisionMetric
)

# LangChain imports
from langchain_groq import ChatGroq
from langchain_core.language_models import BaseChatModel

from app.core.config import settings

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
                "row_count": len(df),
                "encoding": "utf-8"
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
    def _get_llm_model() -> BaseChatModel:
        """Initialize LangChain Groq model for DeepEval."""
        if not settings.groq_api_key:
            raise ValueError("GROQ_API_KEY not set in environment variables")
        
        return ChatGroq(
            model=settings.groq_model,
            groq_api_key=settings.groq_api_key,
            temperature=0
        )

    @staticmethod
    def _calculate_recall_at_k(gold_context_ids: List[str], retrieved_context_ids: List[str], k: int) -> float:
        """Calculate Recall@K metric."""
        if not gold_context_ids:
            return 0.0
        
        # Parse context IDs - handle both string and list inputs
        if isinstance(gold_context_ids, str):
            gold_list = [cid.strip() for cid in gold_context_ids.split(',') if cid.strip()]
        else:
            gold_list = gold_context_ids if isinstance(gold_context_ids, list) else []
        
        if isinstance(retrieved_context_ids, str):
            retrieved_list = [cid.strip() for cid in retrieved_context_ids.split(',') if cid.strip()][:k]
        else:
            retrieved_list = retrieved_context_ids[:k] if isinstance(retrieved_context_ids, list) else []
        
        gold_set = set(gold_list)
        retrieved_set = set(retrieved_list)
        
        if not gold_set:
            return 0.0
        
        intersection = gold_set.intersection(retrieved_set)
        return len(intersection) / len(gold_set)

    @staticmethod
    def _calculate_mrr(gold_context_ids: List[str], retrieved_context_ids: List[str]) -> float:
        """Calculate Mean Reciprocal Rank (MRR)."""
        if not gold_context_ids:
            return 0.0
        
        # Parse context IDs
        if isinstance(gold_context_ids, str):
            gold_list = [cid.strip() for cid in gold_context_ids.split(',') if cid.strip()]
        else:
            gold_list = gold_context_ids if isinstance(gold_context_ids, list) else []
        
        if isinstance(retrieved_context_ids, str):
            retrieved_list = [cid.strip() for cid in retrieved_context_ids.split(',') if cid.strip()]
        else:
            retrieved_list = retrieved_context_ids if isinstance(retrieved_context_ids, list) else []
        
        gold_set = set(gold_list)
        
        for rank, retrieved_id in enumerate(retrieved_list, start=1):
            if retrieved_id in gold_set:
                return 1.0 / rank
        
        return 0.0

    @staticmethod
    async def _evaluate_single_query(
        question: str,
        model_answer: str,
        retrieved_context: str,
        gold_answer: str,
        gold_context_ids: Optional[str],
        metrics_to_evaluate: List[str],
        llm_model: BaseChatModel
    ) -> Dict[str, float]:
        """Evaluate a single query using DeepEval metrics."""
        results = {}
        
        # Prepare retrieval context as list
        context_list = [retrieved_context] if retrieved_context else []
        
        # Create test case
        test_case = LLMTestCase(
            input=question,
            actual_output=model_answer,
            expected_output=gold_answer,
            retrieval_context=context_list
        )
        
        # Evaluate metrics (only if LLM model is available)
        if llm_model:
            if "answer_relevancy" in metrics_to_evaluate:
                try:
                    relevancy_metric = AnswerRelevancyMetric(threshold=0.5, model=llm_model)
                    relevancy_metric.measure(test_case)
                    results["relevancy_score"] = relevancy_metric.score
                except Exception as e:
                    print(f"Error calculating relevancy: {e}")
                    results["relevancy_score"] = 0.0
            
            if "faithfulness" in metrics_to_evaluate:
                try:
                    faithfulness_metric = FaithfulnessMetric(threshold=0.5, model=llm_model)
                    faithfulness_metric.measure(test_case)
                    results["faithfulness_score"] = faithfulness_metric.score
                except Exception as e:
                    print(f"Error calculating faithfulness: {e}")
                    results["faithfulness_score"] = 0.0
            
            if "context_precision" in metrics_to_evaluate:
                try:
                    precision_metric = ContextualPrecisionMetric(threshold=0.5, model=llm_model)
                    precision_metric.measure(test_case)
                    results["context_precision"] = precision_metric.score
                except Exception as e:
                    print(f"Error calculating context precision: {e}")
                    results["context_precision"] = 0.0
        else:
            # If LLM not available, set metrics to 0
            if "answer_relevancy" in metrics_to_evaluate:
                results["relevancy_score"] = 0.0
            if "faithfulness" in metrics_to_evaluate:
                results["faithfulness_score"] = 0.0
            if "context_precision" in metrics_to_evaluate:
                results["context_precision"] = 0.0
        
        if "context_overlap" in metrics_to_evaluate:
            # Calculate context overlap as percentage of answer tokens in context
            answer_tokens = set(model_answer.lower().split())
            context_tokens = set(retrieved_context.lower().split()) if retrieved_context else set()
            if answer_tokens:
                overlap = len(answer_tokens.intersection(context_tokens)) / len(answer_tokens)
                results["context_overlap"] = overlap
            else:
                results["context_overlap"] = 0.0
        
        # Calculate Recall@K and MRR if we have gold context IDs
        if gold_context_ids:
            if "recall" in metrics_to_evaluate:
                k = 5  # Default to Recall@5
                results["recall_5"] = EvaluationService._calculate_recall_at_k(
                    gold_context_ids, retrieved_context, k
                )
            
            if "mrr" in metrics_to_evaluate:
                results["mrr"] = EvaluationService._calculate_mrr(
                    gold_context_ids, retrieved_context
                )
        
        return results

    @staticmethod
    async def run_evaluation(
        run_id: uuid.UUID,
        dataset_id: uuid.UUID,
        upload_id: uuid.UUID,
        config: Dict[str, Any],
        db_session
    ):
        """
        Run actual RAG evaluation using DeepEval and LLM-as-Judge.
        """
        from app.models import RAGEvaluationRun, RAGDataset, RAGDatasetRow
        from sqlalchemy import select
        
        print(f"Starting evaluation run {run_id}...")
        
        # Update status to running
        result = await db_session.execute(select(RAGEvaluationRun).where(RAGEvaluationRun.id == run_id))
        run = result.scalar_one_or_none()
        
        if not run:
            print(f"Run {run_id} not found!")
            return
        
        try:
            run.status = "running"
            await db_session.commit()
            
            # Load golden dataset from DB
            dataset_result = await db_session.execute(
                select(RAGDatasetRow).where(RAGDatasetRow.dataset_id == dataset_id)
            )
            golden_rows = dataset_result.scalars().all()
            
            if not golden_rows:
                raise ValueError(f"No rows found for dataset {dataset_id}")
            
            # Load model output file
            model_output_content = EvaluationService.get_temp_upload(upload_id)
            if not model_output_content:
                raise ValueError(f"Model output file not found for upload_id {upload_id}")
            
            # Parse model output CSV
            df_model = pd.read_csv(io.BytesIO(model_output_content))
            df_model.columns = [c.lower().strip().replace(' ', '_') for c in df_model.columns]
            
            # Create lookup dictionary for model outputs
            model_outputs = {}
            for _, row in df_model.iterrows():
                row_id = str(row.get('id', ''))
                model_outputs[row_id] = {
                    'question': str(row.get('question', '')),
                    'model_answer': str(row.get('model_answer', '')),
                    'retrieved_context': str(row.get('retrieved_context', ''))
                }
            
            # Initialize LLM model
            try:
                llm_model = EvaluationService._get_llm_model()
            except Exception as e:
                print(f"Warning: Could not initialize LLM model: {e}. Using default.")
                llm_model = None
            
            # Get configuration
            metrics_to_evaluate = config.get("metrics", [])
            retriever_top_k = config.get("retriever_top_k", 5)
            thresholds = config.get("thresholds", {})
            
            # Evaluate each query
            all_results = []
            per_query_metrics = []
            
            total_queries = 0
            for golden_row in golden_rows:
                row_id = str(golden_row.row_id)
                
                if row_id not in model_outputs:
                    print(f"Warning: No model output found for row_id {row_id}")
                    continue
                
                model_output = model_outputs[row_id]
                total_queries += 1
                
                # Evaluate this query
                query_results = await EvaluationService._evaluate_single_query(
                    question=model_output['question'],
                    model_answer=model_output['model_answer'],
                    retrieved_context=model_output['retrieved_context'],
                    gold_answer=golden_row.gold_answer,
                    gold_context_ids=golden_row.context_ids,
                    metrics_to_evaluate=metrics_to_evaluate,
                    llm_model=llm_model
                )
                
                per_query_metrics.append({
                    'row_id': row_id,
                    'question': model_output['question'],
                    'model_answer': model_output['model_answer'],
                    'retrieved_context': model_output['retrieved_context'],
                    **query_results
                })
                
                all_results.append(query_results)
            
            if total_queries == 0:
                raise ValueError("No matching queries found between dataset and model output")
            
            # Calculate aggregated metrics
            aggregated_metrics = {}
            
            if all_results:
                # Average scores
                if any('relevancy_score' in r for r in all_results):
                    relevancy_scores = [r.get('relevancy_score', 0) for r in all_results if 'relevancy_score' in r]
                    aggregated_metrics['relevancy_avg'] = sum(relevancy_scores) / len(relevancy_scores) if relevancy_scores else 0.0
                
                if any('faithfulness_score' in r for r in all_results):
                    faithfulness_scores = [r.get('faithfulness_score', 0) for r in all_results if 'faithfulness_score' in r]
                    aggregated_metrics['faithfulness_avg'] = sum(faithfulness_scores) / len(faithfulness_scores) if faithfulness_scores else 0.0
                
                if any('context_precision' in r for r in all_results):
                    precision_scores = [r.get('context_precision', 0) for r in all_results if 'context_precision' in r]
                    aggregated_metrics['context_precision_avg'] = sum(precision_scores) / len(precision_scores) if precision_scores else 0.0
                
                if any('context_overlap' in r for r in all_results):
                    overlap_scores = [r.get('context_overlap', 0) for r in all_results if 'context_overlap' in r]
                    aggregated_metrics['context_overlap_avg'] = sum(overlap_scores) / len(overlap_scores) if overlap_scores else 0.0
                
                # Recall@K and MRR
                if any('recall_5' in r for r in all_results):
                    recall_scores = [r.get('recall_5', 0) for r in all_results if 'recall_5' in r]
                    aggregated_metrics['recall_5'] = sum(recall_scores) / len(recall_scores) if recall_scores else 0.0
                
                if any('mrr' in r for r in all_results):
                    mrr_scores = [r.get('mrr', 0) for r in all_results if 'mrr' in r]
                    aggregated_metrics['mrr'] = sum(mrr_scores) / len(mrr_scores) if mrr_scores else 0.0
                
                # Hallucination rate (1 - faithfulness)
                if 'faithfulness_avg' in aggregated_metrics:
                    aggregated_metrics['hallucination_rate'] = 1.0 - aggregated_metrics['faithfulness_avg']
            
            # Generate chart data
            charts = {}
            
            # Recall@K chart (for different K values)
            if any('recall_5' in r for r in all_results):
                # Calculate Recall@1, @3, @5, @10
                recall_at_k_values = []
                for k in [1, 3, 5, 10]:
                    recall_scores = []
                for golden_row in golden_rows:
                    row_id = str(golden_row.row_id)
                    if row_id in model_outputs:
                        model_output = model_outputs[row_id]
                        gold_ids = golden_row.context_ids or ""
                        retrieved_ids = model_output.get('retrieved_context', '') or ""
                        recall = EvaluationService._calculate_recall_at_k(gold_ids, retrieved_ids, k)
                        recall_scores.append(recall)
                    recall_at_k_values.append(sum(recall_scores) / len(recall_scores) if recall_scores else 0.0)
                charts['recall_at_k'] = recall_at_k_values
            
            # Relevancy histogram (buckets: 0-0.2, 0.2-0.4, 0.4-0.6, 0.6-0.8, 0.8-1.0)
            if any('relevancy_score' in r for r in all_results):
                relevancy_scores = [r.get('relevancy_score', 0) for r in all_results if 'relevancy_score' in r]
                histogram = [0, 0, 0, 0, 0]
                for score in relevancy_scores:
                    if score < 0.2:
                        histogram[0] += 1
                    elif score < 0.4:
                        histogram[1] += 1
                    elif score < 0.6:
                        histogram[2] += 1
                    elif score < 0.8:
                        histogram[3] += 1
                    else:
                        histogram[4] += 1
                charts['relevancy_histogram'] = histogram
            
            # Faithfulness vs Relevancy scatter plot (sample of points)
            if any('faithfulness_score' in r for r in all_results) and any('relevancy_score' in r for r in all_results):
                scatter_data = []
                for r in all_results[:50]:  # Sample first 50 for performance
                    if 'faithfulness_score' in r and 'relevancy_score' in r:
                        scatter_data.append({
                            'x': r['relevancy_score'],
                            'y': r['faithfulness_score']
                        })
                charts['faithfulness_vs_relevancy_scatter'] = scatter_data
            
            # Check thresholds
            passed = True
            fail_reasons = []
            
            if aggregated_metrics.get("recall_5", 0) < thresholds.get("recall_5", 0):
                passed = False
                fail_reasons.append("Recall@5 below threshold")
            
            if aggregated_metrics.get("faithfulness_avg", 0) < thresholds.get("faithfulness", 0):
                passed = False
                fail_reasons.append("Faithfulness below threshold")
            
            if aggregated_metrics.get("relevancy_avg", 0) < thresholds.get("relevancy", 0):
                passed = False
                fail_reasons.append("Relevancy below threshold")
            
            # Round metrics for display
            for key in aggregated_metrics:
                aggregated_metrics[key] = round(aggregated_metrics[key], 3)
            
            # Update DB
            run.total_queries = total_queries
            run.aggregated_metrics = aggregated_metrics
            run.charts = charts
            run.production_ready = passed
            run.pass_fail_summary = "Passed all checks" if passed else f"Failed: {', '.join(fail_reasons)}"
            run.status = "completed"
            
            await db_session.commit()
            print(f"Evaluation run {run_id} completed. Processed {total_queries} queries.")

        except Exception as e:
            print(f"Evaluation failed: {e}")
            import traceback
            traceback.print_exc()
            run.status = "failed"
            run.pass_fail_summary = f"Error: {str(e)}"
            await db_session.commit()
