"""
Synthetic Data Generation Service

Handles synthetic data generation using LLMs for RAG evaluation.
Supports multiple generation strategies: paraphrase, multihop, adversarial, unanswerable.
"""

import uuid
import json
import asyncio
from typing import Dict, Any, List, Optional, Tuple
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from langchain_groq import ChatGroq
from langchain_core.messages import HumanMessage, SystemMessage

from app.core.config import settings
from app.models import RAGDataset, RAGDatasetRow, RAGDatasetVersion


# ===== Generation Configuration =====

GENERATION_TYPES = ["paraphrase", "multihop", "adversarial", "unanswerable"]
DIFFICULTY_LEVELS = ["easy", "medium", "hard"]
MAX_VOLUME_MULTIPLIER = 10
DEFAULT_TEMPERATURE = 0.7


# ===== Prompt Templates =====

SYSTEM_PROMPT_BASE = """You are an expert at generating synthetic evaluation questions for RAG (Retrieval-Augmented Generation) systems.
Your task is to generate high-quality synthetic questions based on the provided source questions.
The generated questions will be used to evaluate RAG system performance.

IMPORTANT RULES:
1. Generate questions that are clear and unambiguous
2. Maintain factual consistency with the source material
3. Follow the specified generation type exactly
4. Match the requested difficulty level
5. Output valid JSON only, no other text

Output Format (JSON):
{
    "question": "The generated question",
    "expected_answer": "The expected answer (if answerable)",
    "expected_behavior": "answerable|unanswerable|multihop",
    "reasoning": "Brief explanation of how this tests the RAG system"
}"""

GENERATION_PROMPTS = {
    "paraphrase": """GENERATION TYPE: Paraphrase
Generate a semantically equivalent question with different wording.
The new question should:
- Have the same meaning and expected answer as the original
- Use different vocabulary, sentence structure, or phrasing
- Test if the RAG system handles question variations
- Difficulty {difficulty}: {"easy": "simple rephrasing", "medium": "moderate restructuring", "hard": "complex reformulation with different sentence structure"}

SOURCE QUESTION: {question}
SOURCE ANSWER: {answer}

Generate the paraphrased question:""",

    "multihop": """GENERATION TYPE: Multi-hop Reasoning
Generate a question that requires combining information from multiple facts or documents.
The new question should:
- Require at least 2 reasoning steps to answer
- Connect concepts from the source material
- Test the RAG system's ability to synthesize information
- Difficulty {difficulty}: {"easy": "2 simple steps", "medium": "2-3 steps with inference", "hard": "3+ steps with complex reasoning"}

SOURCE QUESTION: {question}
SOURCE ANSWER: {answer}
CONTEXT (if available): {context}

Generate the multi-hop question:""",

    "adversarial": """GENERATION TYPE: Adversarial
Generate a tricky or misleading question that could expose RAG system weaknesses.
The new question should:
- Include subtle misdirection or ambiguity
- Test the system's robustness to tricky wording
- Still have a correct, determinable answer
- Difficulty {difficulty}: {"easy": "slight ambiguity", "medium": "misleading framing", "hard": "complex misdirection or edge cases"}

SOURCE QUESTION: {question}
SOURCE ANSWER: {answer}

Generate the adversarial question:""",

    "unanswerable": """GENERATION TYPE: Unanswerable
Generate a question that CANNOT be answered from the available context.
The new question should:
- Be related to the source topic but ask about unavailable information
- Test if the RAG system correctly identifies unanswerable queries
- Have "unanswerable" as the expected behavior
- Difficulty {difficulty}: {"easy": "clearly out of scope", "medium": "subtly missing information", "hard": "appears answerable but isn't"}

SOURCE QUESTION: {question}
SOURCE ANSWER: {answer}
CONTEXT (if available): {context}

Generate the unanswerable question:"""
}


class SyntheticService:
    """
    Service for generating synthetic evaluation data using LLMs.
    """
    
    @staticmethod
    def get_config() -> Dict[str, Any]:
        """
        Get synthetic generation configuration.
        
        Returns:
            Configuration with supported generation types, difficulty levels, and limits.
        """
        return {
            "generation_types": GENERATION_TYPES,
            "difficulty_levels": DIFFICULTY_LEVELS,
            "max_volume": MAX_VOLUME_MULTIPLIER,
            "default_temperature": DEFAULT_TEMPERATURE,
        }
    
    @staticmethod
    def _get_llm_model(temperature: float = DEFAULT_TEMPERATURE) -> ChatGroq:
        """
        Initialize LangChain Groq model for synthetic generation.
        
        Args:
            temperature: LLM temperature for generation variety
            
        Returns:
            Configured ChatGroq instance
        """
        if not settings.groq_api_key:
            raise ValueError("GROQ_API_KEY not configured. Please set it in .env file.")
        
        return ChatGroq(
            api_key=settings.groq_api_key,
            model_name=settings.groq_model,
            temperature=temperature,
        )
    
    @staticmethod
    def _build_prompt(
        generation_type: str,
        difficulty: str,
        question: str,
        answer: str,
        context: Optional[str] = None
    ) -> str:
        """
        Build the generation prompt based on type and source data.
        
        Args:
            generation_type: Type of generation (paraphrase, multihop, etc.)
            difficulty: Difficulty level (easy, medium, hard)
            question: Source question
            answer: Source answer
            context: Optional context IDs/content
            
        Returns:
            Formatted prompt string
        """
        template = GENERATION_PROMPTS.get(generation_type)
        if not template:
            raise ValueError(f"Unknown generation type: {generation_type}")
        
        return template.format(
            difficulty=difficulty,
            question=question,
            answer=answer,
            context=context or "Not provided"
        )
    
    @staticmethod
    async def _call_llm(
        llm: ChatGroq,
        prompt: str,
        retries: int = 3
    ) -> Optional[Dict[str, Any]]:
        """
        Call LLM with structured output parsing.
        
        Args:
            llm: LangChain LLM instance
            prompt: Generation prompt
            retries: Number of retry attempts
            
        Returns:
            Parsed JSON response or None if failed
        """
        messages = [
            SystemMessage(content=SYSTEM_PROMPT_BASE),
            HumanMessage(content=prompt)
        ]
        
        for attempt in range(retries):
            try:
                response = await asyncio.to_thread(
                    lambda: llm.invoke(messages)
                )
                content = response.content.strip()
                
                # Try to extract JSON from response
                if "```json" in content:
                    content = content.split("```json")[1].split("```")[0].strip()
                elif "```" in content:
                    content = content.split("```")[1].split("```")[0].strip()
                
                result = json.loads(content)
                
                # Validate required fields
                if "question" in result and "expected_behavior" in result:
                    return result
                    
            except json.JSONDecodeError:
                if attempt < retries - 1:
                    await asyncio.sleep(0.5)
                continue
            except Exception as e:
                if attempt < retries - 1:
                    await asyncio.sleep(1)
                continue
        
        return None
    
    @staticmethod
    def _validate_output(result: Dict[str, Any]) -> bool:
        """
        Validate LLM output meets requirements.
        
        Args:
            result: Parsed LLM response
            
        Returns:
            True if valid, False otherwise
        """
        if not result:
            return False
        
        # Must have question
        if not result.get("question") or len(result["question"].strip()) < 10:
            return False
        
        # Must have expected_behavior
        valid_behaviors = ["answerable", "unanswerable", "multihop"]
        if result.get("expected_behavior") not in valid_behaviors:
            # Default to answerable if not specified correctly
            result["expected_behavior"] = "answerable"
        
        return True
    
    @classmethod
    async def generate_preview(
        cls,
        db: AsyncSession,
        source_dataset_ids: List[uuid.UUID],
        generation_type: str,
        difficulty: str,
        sample_size: int = 5,
        temperature: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """
        Generate preview synthetic rows (not persisted).
        
        Args:
            db: Database session
            source_dataset_ids: List of source dataset IDs
            generation_type: Type of generation
            difficulty: Difficulty level
            sample_size: Number of samples to generate
            temperature: Optional LLM temperature
            
        Returns:
            List of preview row dictionaries
        """
        # Validate inputs
        if generation_type not in GENERATION_TYPES:
            raise ValueError(f"Invalid generation type: {generation_type}")
        if difficulty not in DIFFICULTY_LEVELS:
            raise ValueError(f"Invalid difficulty: {difficulty}")
        
        # Get source rows from datasets
        source_rows = []
        for dataset_id in source_dataset_ids:
            result = await db.execute(
                select(RAGDatasetRow)
                .where(RAGDatasetRow.dataset_id == dataset_id)
                .limit(sample_size * 2)  # Get extra for variety
            )
            source_rows.extend(result.scalars().all())
        
        if not source_rows:
            raise ValueError("No source rows found in specified datasets")
        
        # Limit to sample_size source rows
        import random
        source_rows = random.sample(source_rows, min(len(source_rows), sample_size))
        
        # Initialize LLM
        temp = temperature if temperature is not None else DEFAULT_TEMPERATURE
        llm = cls._get_llm_model(temp)
        
        # Generate synthetic questions
        preview_rows = []
        for row in source_rows:
            prompt = cls._build_prompt(
                generation_type=generation_type,
                difficulty=difficulty,
                question=row.question,
                answer=row.gold_answer,
                context=row.context_ids
            )
            
            result = await cls._call_llm(llm, prompt)
            
            if result and cls._validate_output(result):
                preview_rows.append({
                    "question": result.get("question", ""),
                    "expected_answer": result.get("expected_answer"),
                    "expected_behavior": result.get("expected_behavior", "answerable"),
                    "generation_type": generation_type,
                    "difficulty": difficulty,
                    "source_question": row.question,
                    "source_row_id": row.row_id,
                })
        
        return preview_rows
    
    @classmethod
    async def generate_dataset(
        cls,
        db: AsyncSession,
        source_dataset_ids: List[uuid.UUID],
        generation_type: str,
        difficulty: str,
        volume_multiplier: int,
        dataset_name: str,
        domain_tag: Optional[str] = None,
        temperature: Optional[float] = None,
        max_answer_length: int = 500
    ) -> Tuple[uuid.UUID, int, Dict[str, Any]]:
        """
        Generate and store a full synthetic dataset.
        
        Args:
            db: Database session
            source_dataset_ids: List of source dataset IDs
            generation_type: Type of generation
            difficulty: Difficulty level
            volume_multiplier: How many synthetic rows per source row
            dataset_name: Name for the new dataset
            domain_tag: Optional domain tag
            temperature: Optional LLM temperature
            max_answer_length: Maximum answer length
            
        Returns:
            Tuple of (dataset_id, row_count, generation_config)
        """
        # Validate inputs
        if generation_type not in GENERATION_TYPES:
            raise ValueError(f"Invalid generation type: {generation_type}")
        if difficulty not in DIFFICULTY_LEVELS:
            raise ValueError(f"Invalid difficulty: {difficulty}")
        if volume_multiplier < 1 or volume_multiplier > MAX_VOLUME_MULTIPLIER:
            raise ValueError(f"Volume multiplier must be between 1 and {MAX_VOLUME_MULTIPLIER}")
        
        # Get all source rows
        source_rows = []
        source_domain = None
        for dataset_id in source_dataset_ids:
            # Get dataset info
            result = await db.execute(
                select(RAGDataset).where(RAGDataset.id == dataset_id)
            )
            dataset = result.scalar_one_or_none()
            if dataset and not source_domain:
                source_domain = dataset.domain_tag
            
            # Get rows
            result = await db.execute(
                select(RAGDatasetRow).where(RAGDatasetRow.dataset_id == dataset_id)
            )
            source_rows.extend(result.scalars().all())
        
        if not source_rows:
            raise ValueError("No source rows found in specified datasets")
        
        # Initialize LLM
        temp = temperature if temperature is not None else DEFAULT_TEMPERATURE
        llm = cls._get_llm_model(temp)
        
        # Build generation config for traceability
        generation_config = {
            "source_dataset_ids": [str(did) for did in source_dataset_ids],
            "generation_type": generation_type,
            "difficulty": difficulty,
            "volume_multiplier": volume_multiplier,
            "temperature": temp,
            "max_answer_length": max_answer_length,
            "generated_at": datetime.utcnow().isoformat(),
            "llm_model": settings.groq_model,
        }
        
        # Create synthetic dataset
        synthetic_dataset = RAGDataset(
            name=dataset_name,
            domain_tag=domain_tag or source_domain or "Synthetic",
            current_version="v1",
            row_count=0,
            status="processing",
            is_synthetic=True,
            source_dataset_ids={"ids": [str(did) for did in source_dataset_ids]},
            generation_config=generation_config,
        )
        db.add(synthetic_dataset)
        await db.flush()
        
        dataset_id = synthetic_dataset.id
        
        # Create version record
        version = RAGDatasetVersion(
            dataset_id=dataset_id,
            version="v1",
            file_path=f"synthetic/{dataset_id}/v1",
            row_count=0,
            status="processing",
        )
        db.add(version)
        
        # Generate synthetic rows
        synthetic_rows = []
        row_counter = 0
        
        for source_row in source_rows:
            for _ in range(volume_multiplier):
                prompt = cls._build_prompt(
                    generation_type=generation_type,
                    difficulty=difficulty,
                    question=source_row.question,
                    answer=source_row.gold_answer,
                    context=source_row.context_ids
                )
                
                result = await cls._call_llm(llm, prompt)
                
                if result and cls._validate_output(result):
                    row_counter += 1
                    
                    # Truncate answer if needed
                    expected_answer = result.get("expected_answer", "")
                    if expected_answer and len(expected_answer) > max_answer_length:
                        expected_answer = expected_answer[:max_answer_length] + "..."
                    
                    # Determine expected behavior based on generation type
                    expected_behavior = result.get("expected_behavior", "answerable")
                    if generation_type == "unanswerable":
                        expected_behavior = "unanswerable"
                    elif generation_type == "multihop":
                        expected_behavior = "multihop"
                    
                    synthetic_row = RAGDatasetRow(
                        dataset_id=dataset_id,
                        row_id=f"syn_{row_counter}",
                        question=result.get("question", ""),
                        gold_answer=expected_answer or source_row.gold_answer,
                        context_ids=source_row.context_ids,
                        tags={
                            "synthetic": True,
                            "reasoning": result.get("reasoning", ""),
                        },
                        source_row_id=source_row.row_id,
                        generation_type=generation_type,
                        difficulty=difficulty,
                        expected_behavior=expected_behavior,
                    )
                    synthetic_rows.append(synthetic_row)
        
        # Deduplicate (simple string matching for now)
        seen_questions = set()
        unique_rows = []
        for row in synthetic_rows:
            q_normalized = row.question.lower().strip()
            if q_normalized not in seen_questions:
                seen_questions.add(q_normalized)
                unique_rows.append(row)
        
        # Save rows
        db.add_all(unique_rows)
        
        # Update counts
        final_count = len(unique_rows)
        synthetic_dataset.row_count = final_count
        synthetic_dataset.status = "valid"
        version.row_count = final_count
        version.status = "valid"
        
        await db.commit()
        await db.refresh(synthetic_dataset)
        
        return dataset_id, final_count, generation_config


# Export service instance
synthetic_service = SyntheticService()
