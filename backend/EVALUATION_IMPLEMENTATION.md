# RAG Evaluation Implementation with DeepEval

## Overview

The evaluation service has been upgraded from mock implementation to actual LLM-as-Judge evaluation using DeepEval and LangChain with Groq.

## Implementation Details

### Dependencies Added

- `deepeval>=2.0.0` - LLM evaluation framework
- `langchain>=0.1.0` - LLM orchestration
- `langchain-groq>=0.1.0` - Groq model integration
- `langchain-openai>=0.1.0` - OpenAI compatibility

### Environment Variables

Add to your `.env` file:

```bash
# Get your API key from: https://console.groq.com/
GROQ_API_KEY=your_groq_api_key_here
GROQ_MODEL=openai/gpt-oss-120b
```

### Metrics Implemented

1. **Answer Relevancy** - Measures how relevant the answer is to the question
2. **Faithfulness** - Measures if the answer is supported by the retrieved context
3. **Contextual Precision** - Measures precision of retrieved context
4. **Context Overlap** - Percentage of answer tokens present in retrieved context
5. **Recall@K** - Percentage of queries where at least one relevant doc was retrieved at rank K
6. **MRR (Mean Reciprocal Rank)** - Reciprocal rank of first relevant result

### Evaluation Flow

1. **Load Golden Dataset** - Fetches Q/A pairs from database
2. **Load Model Output** - Parses uploaded CSV/Excel file
3. **Match Queries** - Matches model outputs to golden dataset by row ID
4. **Evaluate Each Query** - Uses DeepEval metrics with Groq LLM-as-Judge
5. **Aggregate Results** - Calculates average scores across all queries
6. **Generate Charts** - Creates data for visualization
7. **Check Thresholds** - Determines production-readiness

### Key Features

- **LLM-as-Judge**: Uses Groq's GPT-OSS-120B model for semantic evaluation
- **Real Metrics**: Actual DeepEval metrics, not mocked
- **Error Handling**: Graceful fallbacks if LLM unavailable
- **Performance**: Processes queries efficiently with async operations
- **Chart Data**: Generates Recall@K, histogram, and scatter plot data

### Usage

The evaluation runs automatically when:
1. User uploads model output file
2. User selects golden dataset
3. User clicks "Start Evaluation"

The evaluation runs in the background and updates the database with results.

### Troubleshooting

**If evaluation fails:**
- Check that `GROQ_API_KEY` is set in `.env`
- Verify API key is valid at https://console.groq.com/
- Check logs for specific error messages
- Ensure model output file has correct format (id, question, model_answer, retrieved_context)

**If metrics are 0:**
- Verify LLM model is accessible
- Check that retrieved_context is not empty
- Ensure golden dataset has context_ids if using Recall/MRR

