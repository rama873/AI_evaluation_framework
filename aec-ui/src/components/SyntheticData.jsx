import React, { useState, useEffect } from 'react';

// API Base URL
const API_BASE = 'http://localhost:8000/api/v1';

// Strategy Card Component
const StrategyCard = ({ strategy, selected, onClick }) => {
    const strategyInfo = {
        paraphrase: {
            icon: '🔄',
            title: 'Paraphrase',
            description: 'Generate semantically equivalent questions with different wording',
            color: '#3b82f6'
        },
        multihop: {
            icon: '🔗',
            title: 'Multi-hop',
            description: 'Create questions requiring multiple reasoning steps',
            color: '#8b5cf6'
        },
        adversarial: {
            icon: '⚡',
            title: 'Adversarial',
            description: 'Generate tricky or misleading questions to test robustness',
            color: '#f59e0b'
        },
        unanswerable: {
            icon: '❓',
            title: 'Unanswerable',
            description: 'Create questions that cannot be answered from available context',
            color: '#ef4444'
        }
    };

    const info = strategyInfo[strategy];

    return (
        <div
            className={`strategy-card ${selected ? 'selected' : ''}`}
            onClick={onClick}
            style={{ '--strategy-color': info.color }}
        >
            <div className="strategy-icon">{info.icon}</div>
            <div className="strategy-content">
                <h4>{info.title}</h4>
                <p>{info.description}</p>
            </div>
            {selected && <div className="strategy-check">✓</div>}
        </div>
    );
};

// Difficulty Slider Component
const DifficultySlider = ({ value, onChange }) => {
    const levels = ['easy', 'medium', 'hard'];
    const levelLabels = { easy: 'Easy', medium: 'Medium', hard: 'Hard' };
    const levelColors = { easy: '#22c55e', medium: '#f59e0b', hard: '#ef4444' };

    return (
        <div className="difficulty-slider">
            <label>Difficulty Level</label>
            <div className="slider-container">
                <input
                    type="range"
                    min="0"
                    max="2"
                    value={levels.indexOf(value)}
                    onChange={(e) => onChange(levels[e.target.value])}
                    className="slider"
                    style={{ '--slider-color': levelColors[value] }}
                />
                <div className="slider-labels">
                    {levels.map((level) => (
                        <span
                            key={level}
                            className={`slider-label ${value === level ? 'active' : ''}`}
                            style={{ color: value === level ? levelColors[level] : undefined }}
                        >
                            {levelLabels[level]}
                        </span>
                    ))}
                </div>
            </div>
        </div>
    );
};

// Volume Selector Component
const VolumeSelector = ({ value, onChange, max }) => {
    const volumes = [2, 5, 10].filter(v => v <= max);

    return (
        <div className="volume-selector">
            <label>Volume Multiplier</label>
            <div className="volume-options">
                {volumes.map((vol) => (
                    <button
                        key={vol}
                        className={`volume-option ${value === vol ? 'selected' : ''}`}
                        onClick={() => onChange(vol)}
                    >
                        {vol}×
                    </button>
                ))}
            </div>
            <p className="volume-hint">
                Generates {value} synthetic questions per source question
            </p>
        </div>
    );
};

// Dataset Multi-Select Component
const DatasetSelector = ({ datasets, selected, onChange, loading }) => {
    const toggleDataset = (id) => {
        if (selected.includes(id)) {
            onChange(selected.filter(d => d !== id));
        } else {
            onChange([...selected, id]);
        }
    };

    // Filter for non-synthetic (golden) datasets only
    const goldenDatasets = datasets.filter(d => !d.is_synthetic);

    return (
        <div className="dataset-selector">
            <label>Source Datasets</label>
            {loading ? (
                <div className="selector-loading">
                    <div className="spinner-small"></div>
                    <span>Loading datasets...</span>
                </div>
            ) : goldenDatasets.length === 0 ? (
                <div className="selector-empty">
                    <span>No valid golden datasets available. Upload a dataset first.</span>
                </div>
            ) : (
                <div className="dataset-options">
                    {goldenDatasets.map((dataset) => (
                        <div
                            key={dataset.id}
                            className={`dataset-option ${selected.includes(dataset.id) ? 'selected' : ''}`}
                            onClick={() => toggleDataset(dataset.id)}
                        >
                            <div className="dataset-checkbox">
                                {selected.includes(dataset.id) && '✓'}
                            </div>
                            <div className="dataset-info">
                                <span className="dataset-name">{dataset.name}</span>
                                <span className="dataset-meta">
                                    {dataset.current_version} • {dataset.row_count} rows • {dataset.domain_tag}
                                </span>
                            </div>
                        </div>
                    ))}
                </div>
            )}
        </div>
    );
};

// Preview Table Component
const PreviewTable = ({ rows, loading, onRegenerate }) => {
    if (loading) {
        return (
            <div className="preview-loading">
                <div className="spinner"></div>
                <p>Generating preview...</p>
            </div>
        );
    }

    if (!rows || rows.length === 0) {
        return (
            <div className="preview-empty">
                <span className="preview-empty-icon">🧪</span>
                <p>Configure your generation settings and click "Preview" to see sample synthetic questions</p>
            </div>
        );
    }

    return (
        <div className="preview-table-wrapper">
            <div className="preview-header-actions">
                <span className="preview-count">{rows.length} preview rows</span>
                <button className="btn-icon" onClick={onRegenerate} title="Regenerate Preview">
                    🔄
                </button>
            </div>
            <table className="synthetic-preview-table">
                <thead>
                    <tr>
                        <th>Synthetic Question</th>
                        <th>Expected Answer</th>
                        <th>Type</th>
                        <th>Difficulty</th>
                        <th>Behavior</th>
                    </tr>
                </thead>
                <tbody>
                    {rows.map((row, idx) => (
                        <tr key={idx}>
                            <td className="cell-question">{row.question}</td>
                            <td className="cell-answer">{row.expected_answer || '-'}</td>
                            <td>
                                <span className={`type-badge type-${row.generation_type}`}>
                                    {row.generation_type}
                                </span>
                            </td>
                            <td>
                                <span className={`difficulty-badge difficulty-${row.difficulty}`}>
                                    {row.difficulty}
                                </span>
                            </td>
                            <td>
                                <span className={`behavior-badge behavior-${row.expected_behavior}`}>
                                    {row.expected_behavior}
                                </span>
                            </td>
                        </tr>
                    ))}
                </tbody>
            </table>
        </div>
    );
};

// Main SyntheticData Component
const SyntheticData = () => {
    // State
    const [datasets, setDatasets] = useState([]);
    const [datasetsLoading, setDatasetsLoading] = useState(true);
    const [config, setConfig] = useState(null);

    // Form state
    const [selectedDatasets, setSelectedDatasets] = useState([]);
    const [generationType, setGenerationType] = useState('paraphrase');
    const [difficulty, setDifficulty] = useState('medium');
    const [volumeMultiplier, setVolumeMultiplier] = useState(2);
    const [datasetName, setDatasetName] = useState('');

    // Preview state
    const [previewRows, setPreviewRows] = useState([]);
    const [previewLoading, setPreviewLoading] = useState(false);

    // Generation state
    const [generating, setGenerating] = useState(false);
    const [generationResult, setGenerationResult] = useState(null);
    const [error, setError] = useState(null);

    // Fetch datasets and config on mount
    useEffect(() => {
        fetchDatasets();
        fetchConfig();
    }, []);

    const fetchDatasets = async () => {
        try {
            setDatasetsLoading(true);
            setError(null);
            const response = await fetch(`${API_BASE}/datasets/`);
            if (!response.ok) {
                const errText = await response.text();
                throw new Error(`Failed to fetch datasets: ${response.status} - ${errText}`);
            }
            const data = await response.json();
            console.log('Fetched datasets:', data);
            setDatasets(data.datasets || []);
        } catch (err) {
            console.error('Error fetching datasets:', err);
            setError(`Failed to load datasets: ${err.message}`);
        } finally {
            setDatasetsLoading(false);
        }
    };

    const fetchConfig = async () => {
        try {
            const response = await fetch(`${API_BASE}/rag/synthetic/config`);
            if (!response.ok) throw new Error('Failed to fetch config');
            const data = await response.json();
            setConfig(data);
        } catch (err) {
            console.error('Error fetching config:', err);
        }
    };

    const handlePreview = async () => {
        if (selectedDatasets.length === 0) {
            setError('Please select at least one source dataset');
            return;
        }

        try {
            setPreviewLoading(true);
            setError(null);

            const response = await fetch(`${API_BASE}/rag/synthetic/preview`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    source_dataset_ids: selectedDatasets,
                    generation_type: generationType,
                    difficulty: difficulty,
                    sample_size: 5,
                }),
            });

            if (!response.ok) {
                const errData = await response.json();
                throw new Error(errData.detail || 'Preview generation failed');
            }

            const data = await response.json();
            setPreviewRows(data.preview_rows || []);
        } catch (err) {
            console.error('Error generating preview:', err);
            setError(err.message);
        } finally {
            setPreviewLoading(false);
        }
    };

    const handleGenerate = async () => {
        if (selectedDatasets.length === 0) {
            setError('Please select at least one source dataset');
            return;
        }
        if (!datasetName.trim()) {
            setError('Please enter a name for the synthetic dataset');
            return;
        }

        try {
            setGenerating(true);
            setError(null);
            setGenerationResult(null);

            const response = await fetch(`${API_BASE}/rag/synthetic/generate`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({
                    source_dataset_ids: selectedDatasets,
                    generation_type: generationType,
                    difficulty: difficulty,
                    volume_multiplier: volumeMultiplier,
                    dataset_name: datasetName.trim(),
                }),
            });

            if (!response.ok) {
                const errData = await response.json();
                throw new Error(errData.detail || 'Generation failed');
            }

            const data = await response.json();
            setGenerationResult(data);

            // Reset form
            setDatasetName('');
            setPreviewRows([]);
            setSelectedDatasets([]);

            // Refresh datasets list
            fetchDatasets();
        } catch (err) {
            console.error('Error generating dataset:', err);
            setError(err.message);
        } finally {
            setGenerating(false);
        }
    };

    const canGenerate = selectedDatasets.length > 0 && datasetName.trim().length > 0;
    const canPreview = selectedDatasets.length > 0;

    return (
        <div className="synthetic-data-page">
            {/* Header Section */}
            <div className="synthetic-header">
                <div className="header-content">
                    <div className="header-text">
                        <h2>Synthetic Data Generation</h2>
                        <p>Generate synthetic evaluation questions using AI to expand coverage, stress-test your RAG system, and expose potential failures.</p>
                    </div>
                </div>
            </div>

            {/* Error Display */}
            {error && (
                <div className="error-banner">
                    <span className="error-icon">⚠️</span>
                    <span>{error}</span>
                    <button className="error-close" onClick={() => setError(null)}>×</button>
                </div>
            )}

            {/* Success Display */}
            {generationResult && (
                <div className="success-banner">
                    <span className="success-icon">✅</span>
                    <div className="success-content">
                        <strong>Synthetic dataset created successfully!</strong>
                        <p>{generationResult.message}</p>
                    </div>
                    <button className="success-close" onClick={() => setGenerationResult(null)}>×</button>
                </div>
            )}

            {/* Main Content Grid */}
            <div className="synthetic-grid">
                {/* Left Column - Configuration */}
                <div className="synthetic-config-panel">
                    {/* Source Dataset Selector */}
                    <div className="config-section">
                        <DatasetSelector
                            datasets={datasets}
                            selected={selectedDatasets}
                            onChange={setSelectedDatasets}
                            loading={datasetsLoading}
                        />
                    </div>

                    {/* Generation Strategy */}
                    <div className="config-section">
                        <label>Generation Strategy</label>
                        <div className="strategy-grid">
                            {['paraphrase', 'multihop', 'adversarial', 'unanswerable'].map((strategy) => (
                                <StrategyCard
                                    key={strategy}
                                    strategy={strategy}
                                    selected={generationType === strategy}
                                    onClick={() => setGenerationType(strategy)}
                                />
                            ))}
                        </div>
                    </div>

                    {/* Controls */}
                    <div className="config-section controls-row">
                        <DifficultySlider
                            value={difficulty}
                            onChange={setDifficulty}
                        />
                        <VolumeSelector
                            value={volumeMultiplier}
                            onChange={setVolumeMultiplier}
                            max={config?.max_volume || 10}
                        />
                    </div>

                    {/* Dataset Name */}
                    <div className="config-section">
                        <label htmlFor="datasetName">Synthetic Dataset Name</label>
                        <input
                            id="datasetName"
                            type="text"
                            className="dataset-name-input"
                            placeholder="e.g., Cardiology-Adversarial-Synthetic"
                            value={datasetName}
                            onChange={(e) => setDatasetName(e.target.value)}
                        />
                    </div>

                    {/* Action Buttons */}
                    <div className="config-actions">
                        <button
                            className="btn-secondary"
                            onClick={handlePreview}
                            disabled={!canPreview || previewLoading}
                        >
                            {previewLoading ? 'Generating...' : '👁️ Preview'}
                        </button>
                        <button
                            className="btn-primary generate-btn"
                            onClick={handleGenerate}
                            disabled={!canGenerate || generating}
                        >
                            {generating ? (
                                <>
                                    <span className="spinner-small"></span>
                                    Generating...
                                </>
                            ) : (
                                '🧪 Generate Synthetic Dataset'
                            )}
                        </button>
                    </div>
                </div>

                {/* Right Column - Preview */}
                <div className="synthetic-preview-panel">
                    <div className="preview-panel-header">
                        <h3>Preview</h3>
                        <span className="preview-hint">Sample synthetic questions before full generation</span>
                    </div>
                    <PreviewTable
                        rows={previewRows}
                        loading={previewLoading}
                        onRegenerate={handlePreview}
                    />
                </div>
            </div>
        </div>
    );
};

export default SyntheticData;
