import React, { useState, useEffect } from 'react';
import UploadModal from './UploadModal';
import DeleteConfirmationModal from './DeleteConfirmationModal';

// Status Badge Component
const StatusBadge = ({ status }) => {
    const statusConfig = {
        valid: { label: 'Valid', className: 'status-valid' },
        invalid: { label: 'Invalid', className: 'status-invalid' },
        processing: { label: 'Processing', className: 'status-processing' },
    };

    const config = statusConfig[status] || statusConfig.valid;

    return (
        <span className={`status-badge ${config.className}`}>
            {config.label}
        </span>
    );
};

// Domain Tag Component
const DomainTag = ({ domain }) => {
    return <span className="domain-tag">{domain}</span>;
};

// Dataset Card Component
const DatasetCard = ({ dataset, onPreview, onDelete }) => {
    const formatDate = (dateStr) => {
        if (!dateStr) return 'N/A';
        const date = new Date(dateStr);
        return date.toLocaleDateString('en-US', {
            month: 'short',
            day: 'numeric',
            year: 'numeric'
        });
    };

    return (
        <div className={`dataset-card ${dataset.is_synthetic ? 'synthetic' : ''}`}>
            <div className="dataset-card-header">
                <h3 className="dataset-name">{dataset.name}</h3>
                <div className="dataset-badges">
                    {dataset.is_synthetic && (
                        <span className="synthetic-badge" title="Synthetic Dataset">
                            🧪 Synthetic
                        </span>
                    )}
                    <StatusBadge status={dataset.status} />
                </div>
            </div>

            <div className="dataset-meta">
                <DomainTag domain={dataset.domain_tag} />
                <span className="version-label">{dataset.current_version || 'v1'}</span>
            </div>

            <div className="dataset-stats">
                <div className="stat-item">
                    <span className="stat-value">{dataset.row_count?.toLocaleString() || 0}</span>
                    <span className="stat-label">Q/A Pairs</span>
                </div>
                <div className="stat-item">
                    <span className="stat-value">{formatDate(dataset.upload_ts)}</span>
                    <span className="stat-label">Uploaded</span>
                </div>
            </div>

            <div className="dataset-actions">
                <button
                    className="action-btn primary"
                    onClick={() => onPreview(dataset)}
                    title="Preview Dataset"
                >
                    <span className="action-icon">👁️</span>
                    <span>Preview</span>
                </button>
                <button className="action-btn" title="Re-Validate">
                    <span className="action-icon">🔄</span>
                </button>
                <button className="action-btn" title="Use in Evaluation">
                    <span className="action-icon">✅</span>
                </button>
                <button
                    className="action-btn delete-btn"
                    title="Delete Dataset"
                    onClick={(e) => {
                        e.stopPropagation();
                        onDelete(dataset);
                    }}
                >
                    <span className="action-icon" style={{ color: '#ef4444' }}>🗑️</span>
                </button>
            </div>
        </div>
    );
};

// Validation Summary Component
const ValidationSummary = ({ datasets }) => {
    const totalRows = datasets.reduce((sum, d) => sum + (d.row_count || 0), 0);
    const validDatasets = datasets.filter(d => d.status === 'valid').length;
    const validPercent = datasets.length > 0 ? Math.round((validDatasets / datasets.length) * 100) : 0;

    // Placeholder for avg lengths until backend provides them
    const avgQLength = 0;
    const avgALength = 0;

    // Get domain distribution
    const domains = {};
    datasets.forEach(d => {
        const domain = d.domain_tag || 'Uncategorized';
        domains[domain] = (domains[domain] || 0) + 1;
    });

    return (
        <div className="validation-summary">
            <div className="summary-item">
                <span className="summary-icon">📊</span>
                <div className="summary-content">
                    <span className="summary-value">{totalRows.toLocaleString()}</span>
                    <span className="summary-label">Total Rows</span>
                </div>
            </div>
            <div className="summary-divider"></div>
            <div className="summary-item">
                <span className="summary-icon">✓</span>
                <div className="summary-content">
                    <span className="summary-value">{validPercent}%</span>
                    <span className="summary-label">Valid Datasets</span>
                </div>
            </div>
            <div className="summary-divider"></div>
            <div className="summary-item">
                <span className="summary-icon">📝</span>
                <div className="summary-content">
                    <span className="summary-value">{avgQLength} / {avgALength}</span>
                    <span className="summary-label">Avg Q/A Length</span>
                </div>
            </div>
            <div className="summary-divider"></div>
            <div className="summary-item domain-distribution">
                <span className="summary-icon">🏷️</span>
                <div className="summary-content">
                    <div className="domain-chips">
                        {Object.entries(domains).slice(0, 4).map(([domain, count]) => (
                            <span key={domain} className="domain-chip-small">
                                {domain} ({count})
                            </span>
                        ))}
                    </div>
                    <span className="summary-label">Domain Distribution</span>
                </div>
            </div>
        </div>
    );
};

// Preview Panel Component
const PreviewPanel = ({ dataset, rows, isLoading, onClose }) => {
    if (!dataset) return null;

    return (
        <div className="preview-overlay" onClick={onClose}>
            <div className="preview-panel" onClick={(e) => e.stopPropagation()}>
                <div className="preview-header">
                    <div className="preview-title-section">
                        <h2>{dataset.name}</h2>
                        <div className="preview-meta">
                            <DomainTag domain={dataset.domain_tag} />
                            <span className="version-label">{dataset.current_version}</span>
                            <StatusBadge status={dataset.status} />
                        </div>
                    </div>
                    <button className="close-btn" onClick={onClose}>✕</button>
                </div>

                <div className="preview-content">
                    <div className="preview-stats">
                        <span>Showing {rows.length} of {dataset.row_count} Q/A pairs</span>
                    </div>

                    <div className="preview-table-container">
                        {isLoading ? (
                            <div className="loading-state">
                                <div className="spinner"></div>
                                <p>Loading preview data...</p>
                            </div>
                        ) : (
                            <table className="preview-table">
                                <thead>
                                    <tr>
                                        <th>ID</th>
                                        <th>Question</th>
                                        <th>Gold Answer</th>
                                        <th>Context IDs</th>
                                        <th>Tags</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {rows.map((row) => (
                                        <tr key={row.id}>
                                            <td className="cell-id">{row.row_id}</td>
                                            <td className="cell-question">{row.question}</td>
                                            <td className="cell-answer">{row.gold_answer}</td>
                                            <td className="cell-context">
                                                {row.context_ids ? (
                                                    <span className="context-chip">{row.context_ids}</span>
                                                ) : '-'}
                                            </td>
                                            <td className="cell-tags">
                                                {row.tags && Object.entries(row.tags).map(([key, val]) => (
                                                    <span key={key} className="tag-chip">{key}: {val}</span>
                                                ))}
                                            </td>
                                        </tr>
                                    ))}
                                    {rows.length === 0 && (
                                        <tr>
                                            <td colSpan="5" style={{ textAlign: 'center', padding: '2rem' }}>
                                                No rows available for preview
                                            </td>
                                        </tr>
                                    )}
                                </tbody>
                            </table>
                        )}
                    </div>
                </div>

                <div className="preview-footer">
                    <button className="btn-secondary" onClick={onClose}>Close</button>
                    <button className="btn-primary">Use in Evaluation</button>
                </div>
            </div>
        </div>
    );
};

// Main Datasets Component
const Datasets = () => {
    const [datasets, setDatasets] = useState([]);
    const [isLoading, setIsLoading] = useState(true);
    const [searchTerm, setSearchTerm] = useState('');

    // Modal States
    const [isUploadModalOpen, setIsUploadModalOpen] = useState(false);
    const [previewDataset, setPreviewDataset] = useState(null);
    const [previewRows, setPreviewRows] = useState([]);
    const [isPreviewLoading, setIsPreviewLoading] = useState(false);

    // Delete States
    const [deleteModalOpen, setDeleteModalOpen] = useState(false);
    const [datasetToDelete, setDatasetToDelete] = useState(null);
    const [isDeleting, setIsDeleting] = useState(false);

    // Fetch datasets on mount
    useEffect(() => {
        fetchDatasets();
    }, []);

    const fetchDatasets = async () => {
        try {
            setIsLoading(true);
            const response = await fetch('http://localhost:8000/api/v1/datasets/');
            if (!response.ok) throw new Error('Failed to fetch datasets');
            const data = await response.json();
            setDatasets(data.datasets || []);
        } catch (error) {
            console.error('Error fetching datasets:', error);
        } finally {
            setIsLoading(false);
        }
    };

    const handlePreview = async (dataset) => {
        setPreviewDataset(dataset);
        setPreviewRows([]);
        setIsPreviewLoading(true);

        try {
            const response = await fetch(`http://localhost:8000/api/v1/datasets/${dataset.id}/preview`);
            if (!response.ok) throw new Error('Failed to fetch preview');
            const data = await response.json();
            setPreviewRows(data.rows || []);
        } catch (error) {
            console.error('Error fetching preview:', error);
        } finally {
            setIsPreviewLoading(false);
        }
    };

    const handleDeleteClick = (dataset) => {
        setDatasetToDelete(dataset);
        setDeleteModalOpen(true);
    };

    const handleConfirmDelete = async () => {
        if (!datasetToDelete) return;

        setIsDeleting(true);
        try {
            const response = await fetch(`http://localhost:8000/api/v1/datasets/${datasetToDelete.id}`, {
                method: 'DELETE',
            });

            if (!response.ok) throw new Error('Failed to delete dataset');

            // Remove from list
            setDatasets(datasets.filter(d => d.id !== datasetToDelete.id));
            setDeleteModalOpen(false);
            setDatasetToDelete(null);
        } catch (error) {
            console.error('Error deleting dataset:', error);
            alert('Failed to delete dataset');
        } finally {
            setIsDeleting(false);
        }
    };

    const handleUploadSuccess = (newDataset) => {
        // Refresh list to get full details
        fetchDatasets();
    };

    const filteredDatasets = datasets.filter(d =>
        d.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
        d.domain_tag.toLowerCase().includes(searchTerm.toLowerCase())
    );

    return (
        <div className="datasets-page">
            {/* Upload Section */}
            <div className="datasets-header">
                <div className="header-content">
                    <div className="header-text">
                        <h2>Golden Datasets</h2>
                        <p>Manage your RAG evaluation datasets. Upload Q/A pairs to create golden test sets for evaluating retrieval and generation quality.</p>
                    </div>
                    <button className="upload-btn" onClick={() => setIsUploadModalOpen(true)}>
                        <span className="upload-icon">⬆️</span>
                        <span>Upload Dataset</span>
                    </button>
                </div>

                {/* Search Bar */}
                <div className="search-bar">
                    <span className="search-icon">🔍</span>
                    <input
                        type="text"
                        placeholder="Search datasets by name or domain..."
                        value={searchTerm}
                        onChange={(e) => setSearchTerm(e.target.value)}
                    />
                </div>
            </div>

            {/* Validation Summary */}
            <ValidationSummary datasets={datasets} />

            {/* Dataset Cards Grid */}
            {isLoading ? (
                <div className="loading-state" style={{ padding: '3rem', textAlign: 'center' }}>
                    <div className="spinner" style={{ margin: '0 auto 1rem' }}></div>
                    <p>Loading datasets...</p>
                </div>
            ) : (
                <div className="datasets-grid">
                    {filteredDatasets.map((dataset) => (
                        <DatasetCard
                            key={dataset.id}
                            dataset={dataset}
                            onPreview={handlePreview}
                            onDelete={handleDeleteClick}
                        />
                    ))}
                </div>
            )}

            {/* Empty State */}
            {!isLoading && filteredDatasets.length === 0 && (
                <div className="empty-state">
                    <span className="empty-icon">📁</span>
                    <h3>No datasets found</h3>
                    <p>Try adjusting your search or upload a new dataset.</p>
                </div>
            )}

            {/* Preview Panel */}
            <PreviewPanel
                dataset={previewDataset}
                rows={previewRows}
                isLoading={isPreviewLoading}
                onClose={() => setPreviewDataset(null)}
            />

            {/* Upload Modal */}
            <UploadModal
                isOpen={isUploadModalOpen}
                onClose={() => setIsUploadModalOpen(false)}
                onUploadSuccess={handleUploadSuccess}
            />

            {/* Delete Confirmation Modal */}
            <DeleteConfirmationModal
                isOpen={deleteModalOpen}
                onClose={() => setDeleteModalOpen(false)}
                onConfirm={handleConfirmDelete}
                datasetName={datasetToDelete?.name}
                isDeleting={isDeleting}
            />
        </div>
    );
};

export default Datasets;
