import React, { useState, useEffect, useRef } from 'react';
import {
    BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
    ScatterChart, Scatter, Cell
} from 'recharts';
import EvaluationLoader from './EvaluationLoader';

const Evaluation = () => {
    // Step Management
    const [currentStep, setCurrentStep] = useState(1);
    const totalSteps = 4;
    
    // State Management
    const [datasets, setDatasets] = useState([]);
    const [selectedDataset, setSelectedDataset] = useState(null);
    const [selectedVersion, setSelectedVersion] = useState(null);
    const [uploadedFile, setUploadedFile] = useState(null);
    const [uploadId, setUploadId] = useState(null);
    const [validationSummary, setValidationSummary] = useState(null);
    const [isUploading, setIsUploading] = useState(false);
    
    // Config State
    const [retrieverTopK, setRetrieverTopK] = useState(5);
    const [selectedMetrics, setSelectedMetrics] = useState({
        recall: true,
        mrr: true,
        answer_relevancy: true,
        faithfulness: true,
        context_precision: true,
        context_overlap: true
    });
    const [normalization, setNormalization] = useState({
        trimWhitespace: true,
        lowercase: false,
        removePunctuation: false
    });
    const [thresholds, setThresholds] = useState({
        recall_5: 0.7,
        faithfulness: 0.8,
        relevancy: 0.75
    });
    
    // Evaluation State
    const [isEvaluating, setIsEvaluating] = useState(false);
    const [runId, setRunId] = useState(null);
    const [evaluationResults, setEvaluationResults] = useState(null);
    const [pollingInterval, setPollingInterval] = useState(null);
    const [error, setError] = useState(null);
    
    // Table State
    const [sortConfig, setSortConfig] = useState({ key: null, direction: 'asc' });
    const [perQueryResults, setPerQueryResults] = useState([]);
    
    const fileInputRef = useRef(null);

    // Fetch datasets on mount
    useEffect(() => {
        fetchDatasets();
    }, []);

    // Cleanup polling on unmount
    useEffect(() => {
        return () => {
            if (pollingInterval) {
                clearInterval(pollingInterval);
            }
        };
    }, [pollingInterval]);

    const fetchDatasets = async () => {
        try {
            const response = await fetch('http://localhost:8000/api/v1/datasets/');
            if (!response.ok) throw new Error('Failed to fetch datasets');
            const data = await response.json();
            setDatasets(data.datasets || []);
        } catch (error) {
            console.error('Error fetching datasets:', error);
        }
    };

    const fetchDatasetVersions = async (datasetId) => {
        try {
            const response = await fetch(`http://localhost:8000/api/v1/datasets/${datasetId}/versions`);
            if (!response.ok) throw new Error('Failed to fetch versions');
            const versions = await response.json();
            return versions;
        } catch (error) {
            console.error('Error fetching versions:', error);
            return [];
        }
    };

    const handleDatasetChange = async (datasetId) => {
        const dataset = datasets.find(d => d.id === datasetId);
        setSelectedDataset(dataset);
        
        if (datasetId) {
            const versions = await fetchDatasetVersions(datasetId);
            if (versions.length > 0) {
                setSelectedVersion(versions[0].version);
            }
        }
    };

    const handleFileUpload = async (e) => {
        const file = e.target.files[0];
        if (!file) return;

        setIsUploading(true);
        setError(null);
        const formData = new FormData();
        formData.append('file', file);

        try {
            const response = await fetch('http://localhost:8000/api/v1/rag/evaluation/upload', {
                method: 'POST',
                body: formData,
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Upload failed');
            }

            const data = await response.json();
            setUploadedFile(file);
            setUploadId(data.evaluation_upload_id);
            setValidationSummary(data.validation_summary);
        } catch (error) {
            console.error('Upload error:', error);
            setError('Failed to upload file: ' + error.message);
        } finally {
            setIsUploading(false);
        }
    };

    const handleStartEvaluation = async () => {
        if (!selectedDataset || !uploadId) {
            setError('Please select a dataset and upload a model output file');
            return;
        }

        setIsEvaluating(true);
        setEvaluationResults(null);
        setError(null);

        try {
            const requestBody = {
                dataset_id: selectedDataset.id,
                dataset_version: selectedVersion || selectedDataset.current_version,
                evaluation_upload_id: uploadId,
                retriever_top_k: retrieverTopK,
                metrics: Object.keys(selectedMetrics).filter(k => selectedMetrics[k]),
                thresholds: thresholds
            };

            const response = await fetch('http://localhost:8000/api/v1/rag/evaluation/start', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(requestBody),
            });

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Failed to start evaluation');
            }

            const data = await response.json();
            setRunId(data.run_id);

            // Start polling for results
            const interval = setInterval(async () => {
                try {
                    const resultsResponse = await fetch(
                        `http://localhost:8000/api/v1/rag/evaluation/${data.run_id}/results`
                    );
                    if (resultsResponse.ok) {
                        const results = await resultsResponse.json();
                        setEvaluationResults(results);
                        
                        if (results.status === 'completed' || results.status === 'failed') {
                            clearInterval(interval);
                            setIsEvaluating(false);
                            setPollingInterval(null);
                            
                            // Generate mock per-query results for table
                            if (results.status === 'completed') {
                                generateMockPerQueryResults(results);
                            }
                        }
                    }
                } catch (error) {
                    console.error('Error polling results:', error);
                }
            }, 2000);

            setPollingInterval(interval);
        } catch (error) {
            console.error('Evaluation error:', error);
            setError('Failed to start evaluation: ' + error.message);
            setIsEvaluating(false);
        }
    };

    const generateMockPerQueryResults = (results) => {
        const mockResults = Array.from({ length: results.total_queries || 50 }, (_, i) => ({
            id: `query_${i + 1}`,
            question: `Sample question ${i + 1} about RAG evaluation`,
            model_answer: `This is a sample model answer for query ${i + 1}. It demonstrates how the model responds to the question.`,
            retrieved_context: `Retrieved context chunk ${i + 1} with relevant information.`,
            recall_5: (0.5 + Math.random() * 0.5).toFixed(2),
            relevancy_score: (0.6 + Math.random() * 0.4).toFixed(2),
            faithfulness_score: (0.7 + Math.random() * 0.3).toFixed(2),
            context_overlap: (0.65 + Math.random() * 0.35).toFixed(2),
            status: Math.random() > 0.3 ? 'Pass' : 'Fail'
        }));
        setPerQueryResults(mockResults);
    };

    const handleSort = (key) => {
        let direction = 'asc';
        if (sortConfig.key === key && sortConfig.direction === 'asc') {
            direction = 'desc';
        }
        setSortConfig({ key, direction });

        const sorted = [...perQueryResults].sort((a, b) => {
            const aVal = parseFloat(a[key]) || a[key];
            const bVal = parseFloat(b[key]) || b[key];
            
            if (direction === 'asc') {
                return aVal > bVal ? 1 : -1;
            } else {
                return aVal < bVal ? 1 : -1;
            }
        });
        setPerQueryResults(sorted);
    };

    // Step validation
    const canProceedToNextStep = () => {
        switch (currentStep) {
            case 1:
                return selectedDataset !== null;
            case 2:
                return uploadedFile !== null && uploadId !== null;
            case 3:
                return true; // Config always has defaults
            case 4:
                return true;
            default:
                return false;
        }
    };

    const handleNext = () => {
        if (canProceedToNextStep() && currentStep < totalSteps) {
            setCurrentStep(currentStep + 1);
            setError(null);
        }
    };

    const handlePrevious = () => {
        if (currentStep > 1) {
            setCurrentStep(currentStep - 1);
            setError(null);
        }
    };

    const handleStepClick = (step) => {
        // Only allow clicking on completed steps or current step
        const completedSteps = [];
        if (selectedDataset) completedSteps.push(1);
        if (uploadedFile) completedSteps.push(2);
        if (selectedDataset && uploadedFile) completedSteps.push(3);
        
        if (step <= currentStep || completedSteps.includes(step)) {
            setCurrentStep(step);
            setError(null);
        }
    };

    // Stepper Component
    const Stepper = () => {
        const steps = [
            { number: 1, label: 'Select Dataset' },
            { number: 2, label: 'Upload Output' },
            { number: 3, label: 'Configure' },
            { number: 4, label: 'Review & Start' }
        ];

        const getStepStatus = (stepNum) => {
            if (stepNum < currentStep) return 'completed';
            if (stepNum === currentStep) return 'active';
            return 'disabled';
        };

        return (
            <div className="evaluation-stepper">
                {steps.map((step, index) => {
                    const status = getStepStatus(step.number);
                    const isCompleted = status === 'completed';
                    const isActive = status === 'active';
                    const isClickable = step.number <= currentStep || isCompleted;

                    return (
                        <React.Fragment key={step.number}>
                            <div
                                className={`stepper-step ${status} ${isClickable ? 'clickable' : ''}`}
                                onClick={() => isClickable && handleStepClick(step.number)}
                            >
                                <div className="stepper-step-circle">
                                    {isCompleted ? (
                                        <span className="stepper-checkmark">✓</span>
                                    ) : (
                                        <span className="stepper-number">{step.number}</span>
                                    )}
                                </div>
                                <div className="stepper-step-label">{step.label}</div>
                            </div>
                            {index < steps.length - 1 && (
                                <div className={`stepper-connector ${isCompleted ? 'completed' : ''}`}></div>
                            )}
                        </React.Fragment>
                    );
                })}
            </div>
        );
    };

    // Prepare chart data
    const recallAtKData = evaluationResults?.charts?.recall_at_k?.map((val, idx) => ({
        k: `K=${idx + 1}`,
        recall: val
    })) || [];

    const relevancyHistogramData = evaluationResults?.charts?.relevancy_histogram?.map((val, idx) => ({
        range: `${idx * 0.2}-${(idx + 1) * 0.2}`,
        count: val
    })) || [];

    const scatterData = evaluationResults?.charts?.faithfulness_vs_relevancy_scatter?.map((point, idx) => ({
        x: point.x || point[0] || Math.random(),
        y: point.y || point[1] || Math.random()
    })) || [];

    // Don't show stepper if evaluation has started
    const showStepper = !isEvaluating && !evaluationResults;

    return (
        <div className="evaluation-page">
            {/* Futuristic Loader - Shows when evaluating */}
            {isEvaluating && <EvaluationLoader />}

            {/* Header */}
            <div className="evaluation-header">
                <div>
                    <h2>RAG Evaluation</h2>
                    <p>Evaluate your RAG pipeline against golden datasets</p>
                </div>
            </div>

            {/* Stepper Navigation */}
            {showStepper && <Stepper />}

            {/* Error Display */}
            {error && (
                <div className="evaluation-section error-section">
                    <div className="error-alert">
                        <span className="error-icon">⚠️</span>
                        <span>{error}</span>
                        <button className="error-close" onClick={() => setError(null)}>✕</button>
                    </div>
                </div>
            )}

            {/* Step Content Area */}
            {showStepper && (
                <div className="step-content-area">
                    {/* Step 1: Select Dataset */}
                    {currentStep === 1 && (
                        <div className="step-content">
                            <div className="step-header">
                                <h3>Select Golden Dataset</h3>
                                <p>Choose the dataset you want to evaluate against</p>
                            </div>
                            <div className="step-body">
                                <div className="evaluation-section">
                                    <label className="section-label">Dataset</label>
                                    <select
                                        className="dataset-selector"
                                        value={selectedDataset?.id || ''}
                                        onChange={(e) => handleDatasetChange(e.target.value)}
                                        disabled={isEvaluating}
                                    >
                                        <option value="">-- Select a dataset --</option>
                                        {datasets.map((ds) => (
                                            <option key={ds.id} value={ds.id}>
                                                {ds.name} {ds.current_version}
                                            </option>
                                        ))}
                                    </select>
                                    {selectedDataset && (
                                        <div className="dataset-info">
                                            <span className="info-badge">{selectedDataset.domain_tag}</span>
                                            <span className="info-text">{selectedDataset.row_count} Q/A pairs</span>
                                        </div>
                                    )}
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Step 2: Upload File */}
                    {currentStep === 2 && (
                        <div className="step-content">
                            <div className="step-header">
                                <h3>Upload Model Output File</h3>
                                <p>Upload your model's output file (CSV or Excel format)</p>
                            </div>
                            <div className="step-body">
                                <div className="evaluation-section">
                                    <div className="upload-zone">
                                        <input
                                            type="file"
                                            ref={fileInputRef}
                                            onChange={handleFileUpload}
                                            accept=".csv,.xlsx"
                                            style={{ display: 'none' }}
                                            disabled={isUploading || isEvaluating}
                                        />
                                        {uploadedFile ? (
                                            <div className="uploaded-file-info">
                                                <span className="file-icon">📄</span>
                                                <div className="file-details">
                                                    <span className="file-name">{uploadedFile.name}</span>
                                                    {validationSummary && (
                                                        <div className="validation-details">
                                                            <span>Rows: {validationSummary.row_count || 'N/A'}</span>
                                                            <span>Duplicates: {validationSummary.duplicates || 0}</span>
                                                            <span>Missing: {validationSummary.missing_answers || 0}</span>
                                                        </div>
                                                    )}
                                                </div>
                                                <button
                                                    className="remove-file-btn"
                                                    onClick={() => {
                                                        setUploadedFile(null);
                                                        setUploadId(null);
                                                        setValidationSummary(null);
                                                    }}
                                                    disabled={isEvaluating}
                                                >
                                                    ✕
                                                </button>
                                            </div>
                                        ) : (
                                            <button
                                                className="upload-btn-large"
                                                onClick={() => fileInputRef.current?.click()}
                                                disabled={isUploading || isEvaluating}
                                            >
                                                <span className="upload-icon">☁️</span>
                                                <span>{isUploading ? 'Uploading...' : 'Upload CSV or Excel File'}</span>
                                            </button>
                                        )}
                                    </div>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Step 3: Configuration */}
                    {currentStep === 3 && (
                        <div className="step-content">
                            <div className="step-header">
                                <h3>Configure Evaluation</h3>
                                <p>Set up evaluation parameters and thresholds</p>
                            </div>
                            <div className="step-body">
                                <div className="evaluation-section config-panel">
                                    <div className="config-grid">
                                        {/* Retriever Top-K */}
                                        <div className="config-item">
                                            <label>Retriever Top-K</label>
                                            <input
                                                type="number"
                                                min="1"
                                                max="20"
                                                value={retrieverTopK}
                                                onChange={(e) => setRetrieverTopK(parseInt(e.target.value))}
                                                className="config-input"
                                                disabled={isEvaluating}
                                            />
                                        </div>

                                        {/* Metrics Selection */}
                                        <div className="config-item metrics-selection">
                                            <label>Metrics to Evaluate</label>
                                            <div className="checkbox-group">
                                                {Object.entries({
                                                    recall: 'Recall@K',
                                                    mrr: 'MRR',
                                                    answer_relevancy: 'Answer Relevancy',
                                                    faithfulness: 'Faithfulness',
                                                    context_precision: 'Context Precision',
                                                    context_overlap: 'Context Overlap %'
                                                }).map(([key, label]) => (
                                                    <label key={key} className="checkbox-label">
                                                        <input
                                                            type="checkbox"
                                                            checked={selectedMetrics[key]}
                                                            onChange={(e) => setSelectedMetrics({
                                                                ...selectedMetrics,
                                                                [key]: e.target.checked
                                                            })}
                                                            disabled={isEvaluating}
                                                        />
                                                        <span>{label}</span>
                                                    </label>
                                                ))}
                                            </div>
                                        </div>

                                        {/* Normalization Options */}
                                        <div className="config-item">
                                            <label>Normalization Options</label>
                                            <div className="checkbox-group">
                                                <label className="checkbox-label">
                                                    <input
                                                        type="checkbox"
                                                        checked={normalization.trimWhitespace}
                                                        onChange={(e) => setNormalization({
                                                            ...normalization,
                                                            trimWhitespace: e.target.checked
                                                        })}
                                                        disabled={isEvaluating}
                                                    />
                                                    <span>Trim Whitespace</span>
                                                </label>
                                                <label className="checkbox-label">
                                                    <input
                                                        type="checkbox"
                                                        checked={normalization.lowercase}
                                                        onChange={(e) => setNormalization({
                                                            ...normalization,
                                                            lowercase: e.target.checked
                                                        })}
                                                        disabled={isEvaluating}
                                                    />
                                                    <span>Lowercase</span>
                                                </label>
                                                <label className="checkbox-label">
                                                    <input
                                                        type="checkbox"
                                                        checked={normalization.removePunctuation}
                                                        onChange={(e) => setNormalization({
                                                            ...normalization,
                                                            removePunctuation: e.target.checked
                                                        })}
                                                        disabled={isEvaluating}
                                                    />
                                                    <span>Remove Punctuation</span>
                                                </label>
                                            </div>
                                        </div>

                                        {/* Thresholds */}
                                        <div className="config-item thresholds">
                                            <label>Thresholds</label>
                                            <div className="threshold-inputs">
                                                <div className="threshold-item">
                                                    <label>Recall@5</label>
                                                    <input
                                                        type="number"
                                                        step="0.1"
                                                        min="0"
                                                        max="1"
                                                        value={thresholds.recall_5}
                                                        onChange={(e) => setThresholds({
                                                            ...thresholds,
                                                            recall_5: parseFloat(e.target.value)
                                                        })}
                                                        className="threshold-input"
                                                        disabled={isEvaluating}
                                                    />
                                                </div>
                                                <div className="threshold-item">
                                                    <label>Faithfulness</label>
                                                    <input
                                                        type="number"
                                                        step="0.1"
                                                        min="0"
                                                        max="1"
                                                        value={thresholds.faithfulness}
                                                        onChange={(e) => setThresholds({
                                                            ...thresholds,
                                                            faithfulness: parseFloat(e.target.value)
                                                        })}
                                                        className="threshold-input"
                                                        disabled={isEvaluating}
                                                    />
                                                </div>
                                                <div className="threshold-item">
                                                    <label>Relevancy</label>
                                                    <input
                                                        type="number"
                                                        step="0.1"
                                                        min="0"
                                                        max="1"
                                                        value={thresholds.relevancy}
                                                        onChange={(e) => setThresholds({
                                                            ...thresholds,
                                                            relevancy: parseFloat(e.target.value)
                                                        })}
                                                        className="threshold-input"
                                                        disabled={isEvaluating}
                                                    />
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Step 4: Review & Start */}
                    {currentStep === 4 && (
                        <div className="step-content">
                            <div className="step-header">
                                <h3>Review & Start Evaluation</h3>
                                <p>Review your configuration and start the evaluation</p>
                            </div>
                            <div className="step-body">
                                <div className="evaluation-section review-section">
                                    <div className="review-card">
                                        <h4>Evaluation Summary</h4>
                                        <div className="review-details">
                                            <div className="review-item">
                                                <span className="review-label">Dataset:</span>
                                                <span className="review-value">
                                                    {selectedDataset?.name} ({selectedVersion || selectedDataset?.current_version})
                                                </span>
                                            </div>
                                            <div className="review-item">
                                                <span className="review-label">File:</span>
                                                <span className="review-value">{uploadedFile?.name || 'N/A'}</span>
                                            </div>
                                            <div className="review-item">
                                                <span className="review-label">Retriever Top-K:</span>
                                                <span className="review-value">{retrieverTopK}</span>
                                            </div>
                                            <div className="review-item">
                                                <span className="review-label">Metrics Selected:</span>
                                                <span className="review-value">
                                                    {Object.keys(selectedMetrics).filter(k => selectedMetrics[k]).length} metrics
                                                </span>
                                            </div>
                                            <div className="review-item">
                                                <span className="review-label">Thresholds:</span>
                                                <span className="review-value">
                                                    Recall@{retrieverTopK}: {thresholds.recall_5}, 
                                                    Faithfulness: {thresholds.faithfulness}, 
                                                    Relevancy: {thresholds.relevancy}
                                                </span>
                                            </div>
                                        </div>
                                    </div>
                                    <button
                                        className="start-evaluation-btn"
                                        onClick={handleStartEvaluation}
                                        disabled={!selectedDataset || !uploadId || isEvaluating}
                                    >
                                        {isEvaluating ? (
                                            <>
                                                <span className="spinner-small"></span>
                                                <span>Evaluating...</span>
                                            </>
                                        ) : (
                                            <>
                                                <span>▶</span>
                                                <span>Start Evaluation</span>
                                            </>
                                        )}
                                    </button>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Navigation Buttons */}
                    <div className="step-navigation">
                        <button
                            className="btn-nav btn-previous"
                            onClick={handlePrevious}
                            disabled={currentStep === 1}
                        >
                            ← Previous
                        </button>
                        {currentStep < totalSteps ? (
                            <button
                                className="btn-nav btn-next"
                                onClick={handleNext}
                                disabled={!canProceedToNextStep()}
                            >
                                Next →
                            </button>
                        ) : null}
                    </div>
                </div>
            )}

            {/* Results Section - Appears after evaluation starts */}
            {evaluationResults && (
                <div className="results-section">
                    {/* Run Summary Card */}
                    <div className="evaluation-section">
                        <div className="run-summary-card">
                            <div className="run-summary-header">
                                <div>
                                    <h3>Evaluation Run Summary</h3>
                                    <div className="run-meta">
                                        <span className="run-id">Run ID: {evaluationResults.run_id?.slice(0, 8)}...</span>
                                        <span className="dataset-used">{evaluationResults.dataset_used}</span>
                                        <span className="total-queries">{evaluationResults.total_queries} queries</span>
                                    </div>
                                </div>
                                <div className={`production-badge ${evaluationResults.production_ready ? 'ready' : 'not-ready'}`}>
                                    {evaluationResults.production_ready ? '✓ Production-Ready' : '✗ Not Production-Ready'}
                                </div>
                            </div>
                            
                            {evaluationResults.aggregated_metrics && (
                                <div className="metrics-summary">
                                    <div className="metric-item">
                                        <span className="metric-label">Recall@5</span>
                                        <span className="metric-value">
                                            {(evaluationResults.aggregated_metrics.recall_5 * 100).toFixed(1)}%
                                        </span>
                                    </div>
                                    <div className="metric-item">
                                        <span className="metric-label">MRR</span>
                                        <span className="metric-value">
                                            {evaluationResults.aggregated_metrics.mrr?.toFixed(3) || 'N/A'}
                                        </span>
                                    </div>
                                    <div className="metric-item">
                                        <span className="metric-label">Faithfulness Avg</span>
                                        <span className="metric-value">
                                            {(evaluationResults.aggregated_metrics.faithfulness_avg * 100).toFixed(1)}%
                                        </span>
                                    </div>
                                    <div className="metric-item">
                                        <span className="metric-label">Relevancy Avg</span>
                                        <span className="metric-value">
                                            {(evaluationResults.aggregated_metrics.relevancy_avg * 100).toFixed(1)}%
                                        </span>
                                    </div>
                                    <div className="metric-item">
                                        <span className="metric-label">Context Precision</span>
                                        <span className="metric-value">
                                            {(evaluationResults.aggregated_metrics.context_precision_avg * 100).toFixed(1)}%
                                        </span>
                                    </div>
                                    <div className="metric-item">
                                        <span className="metric-label">Hallucination Rate</span>
                                        <span className="metric-value">
                                            {(evaluationResults.aggregated_metrics.hallucination_rate * 100).toFixed(1)}%
                                        </span>
                                    </div>
                                </div>
                            )}
                        </div>
                    </div>

                    {/* KPI Cards */}
                    {evaluationResults?.aggregated_metrics && (
                        <div className="evaluation-section">
                            <div className="kpi-grid">
                                <div className="kpi-card">
                                    <div className="kpi-icon">📊</div>
                                    <div className="kpi-value">
                                        {(evaluationResults.aggregated_metrics.recall_5 * 100).toFixed(1)}%
                                    </div>
                                    <div className="kpi-label">Recall@K</div>
                                </div>
                                <div className="kpi-card">
                                    <div className="kpi-icon">🎯</div>
                                    <div className="kpi-value">
                                        {evaluationResults.aggregated_metrics.mrr?.toFixed(3) || 'N/A'}
                                    </div>
                                    <div className="kpi-label">MRR</div>
                                </div>
                                <div className="kpi-card">
                                    <div className="kpi-icon">⭐</div>
                                    <div className="kpi-value">
                                        {(evaluationResults.aggregated_metrics.relevancy_avg * 100).toFixed(1)}%
                                    </div>
                                    <div className="kpi-label">Answer Relevancy Avg</div>
                                </div>
                                <div className="kpi-card">
                                    <div className="kpi-icon">✓</div>
                                    <div className="kpi-value">
                                        {(evaluationResults.aggregated_metrics.faithfulness_avg * 100).toFixed(1)}%
                                    </div>
                                    <div className="kpi-label">Faithfulness Avg</div>
                                </div>
                                <div className="kpi-card">
                                    <div className="kpi-icon">🔗</div>
                                    <div className="kpi-value">
                                        {(evaluationResults.aggregated_metrics.context_precision_avg * 100).toFixed(1)}%
                                    </div>
                                    <div className="kpi-label">Context Overlap %</div>
                                </div>
                            </div>
                        </div>
                    )}

                    {/* Charts Section */}
                    <div className="evaluation-section">
                        <div className="charts-grid">
                            {/* Recall@K Bar Chart */}
                            <div className="chart-card">
                                <h4 className="chart-title">Recall@K</h4>
                                <ResponsiveContainer width="100%" height={300}>
                                    <BarChart data={recallAtKData}>
                                        <CartesianGrid strokeDasharray="3 3" />
                                        <XAxis dataKey="k" />
                                        <YAxis />
                                        <Tooltip />
                                        <Legend />
                                        <Bar dataKey="recall" fill="#0891b2" />
                                    </BarChart>
                                </ResponsiveContainer>
                            </div>

                            {/* Relevancy Histogram */}
                            <div className="chart-card">
                                <h4 className="chart-title">Answer Relevancy Distribution</h4>
                                <ResponsiveContainer width="100%" height={300}>
                                    <BarChart data={relevancyHistogramData}>
                                        <CartesianGrid strokeDasharray="3 3" />
                                        <XAxis dataKey="range" />
                                        <YAxis />
                                        <Tooltip />
                                        <Bar dataKey="count" fill="#6366f1" />
                                    </BarChart>
                                </ResponsiveContainer>
                            </div>

                            {/* Faithfulness vs Relevancy Scatter */}
                            <div className="chart-card">
                                <h4 className="chart-title">Faithfulness vs Relevancy</h4>
                                <ResponsiveContainer width="100%" height={300}>
                                    <ScatterChart>
                                        <CartesianGrid strokeDasharray="3 3" />
                                        <XAxis type="number" dataKey="x" name="Relevancy" domain={[0, 1]} />
                                        <YAxis type="number" dataKey="y" name="Faithfulness" domain={[0, 1]} />
                                        <Tooltip cursor={{ strokeDasharray: '3 3' }} />
                                        <Scatter name="Queries" data={scatterData} fill="#8b5cf6">
                                            {scatterData.map((entry, index) => (
                                                <Cell key={`cell-${index}`} fill="#8b5cf6" />
                                            ))}
                                        </Scatter>
                                    </ScatterChart>
                                </ResponsiveContainer>
                            </div>
                        </div>
                    </div>

                    {/* Per-Query Results Table */}
                    {perQueryResults.length > 0 && (
                        <div className="evaluation-section">
                            <h3 className="section-title">Per-Query Results</h3>
                            <div className="table-container">
                                <table className="results-table">
                                    <thead>
                                        <tr>
                                            <th onClick={() => handleSort('id')}>
                                                ID {sortConfig.key === 'id' && (sortConfig.direction === 'asc' ? '↑' : '↓')}
                                            </th>
                                            <th>Question</th>
                                            <th>Model Answer</th>
                                            <th>Retrieved Context</th>
                                            <th onClick={() => handleSort('recall_5')}>
                                                Recall@5 {sortConfig.key === 'recall_5' && (sortConfig.direction === 'asc' ? '↑' : '↓')}
                                            </th>
                                            <th onClick={() => handleSort('relevancy_score')}>
                                                Relevancy {sortConfig.key === 'relevancy_score' && (sortConfig.direction === 'asc' ? '↑' : '↓')}
                                            </th>
                                            <th onClick={() => handleSort('faithfulness_score')}>
                                                Faithfulness {sortConfig.key === 'faithfulness_score' && (sortConfig.direction === 'asc' ? '↑' : '↓')}
                                            </th>
                                            <th onClick={() => handleSort('context_overlap')}>
                                                Context Overlap {sortConfig.key === 'context_overlap' && (sortConfig.direction === 'asc' ? '↑' : '↓')}
                                            </th>
                                            <th>Status</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {perQueryResults.map((row) => (
                                            <tr key={row.id}>
                                                <td className="cell-id">{row.id}</td>
                                                <td className="cell-question">{row.question}</td>
                                                <td className="cell-answer">{row.model_answer.substring(0, 100)}...</td>
                                                <td className="cell-context">{row.retrieved_context.substring(0, 80)}...</td>
                                                <td className="cell-numeric">{row.recall_5}</td>
                                                <td className="cell-numeric">{row.relevancy_score}</td>
                                                <td className="cell-numeric">{row.faithfulness_score}</td>
                                                <td className="cell-numeric">{row.context_overlap}</td>
                                                <td>
                                                    <span className={`status-badge ${row.status.toLowerCase()}`}>
                                                        {row.status}
                                                    </span>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
};

export default Evaluation;
