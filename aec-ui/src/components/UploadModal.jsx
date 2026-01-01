import React, { useState, useRef } from 'react';

const UploadModal = ({ isOpen, onClose, onUploadSuccess }) => {
    const [file, setFile] = useState(null);
    const [name, setName] = useState('');
    const [domain, setDomain] = useState('General');
    const [isDragging, setIsDragging] = useState(false);
    const [isUploading, setIsUploading] = useState(false);
    const [error, setError] = useState(null);
    const [uploadProgress, setUploadProgress] = useState(0);

    const fileInputRef = useRef(null);

    if (!isOpen) return null;

    const handleDragOver = (e) => {
        e.preventDefault();
        setIsDragging(true);
    };

    const handleDragLeave = (e) => {
        e.preventDefault();
        setIsDragging(false);
    };

    const handleDrop = (e) => {
        e.preventDefault();
        setIsDragging(false);
        const droppedFile = e.dataTransfer.files[0];
        validateAndSetFile(droppedFile);
    };

    const handleFileSelect = (e) => {
        const selectedFile = e.target.files[0];
        validateAndSetFile(selectedFile);
    };

    const validateAndSetFile = (file) => {
        if (!file) return;

        const validTypes = ['text/csv', 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'];
        if (!validTypes.includes(file.type) && !file.name.endsWith('.csv') && !file.name.endsWith('.xlsx')) {
            setError('Invalid file type. Please upload a CSV or Excel file.');
            return;
        }

        setFile(file);
        setError(null);
        // Auto-fill name if empty
        if (!name) {
            setName(file.name.split('.')[0].replace(/[-_]/g, ' '));
        }
    };

    const handleSubmit = async (e) => {
        e.preventDefault();
        if (!file || !name) {
            setError('Please select a file and provide a dataset name.');
            return;
        }

        setIsUploading(true);
        setError(null);
        setUploadProgress(10); // Start progress

        const formData = new FormData();
        formData.append('file', file);
        formData.append('name', name);
        formData.append('domain_tag', domain);

        try {
            // Simulate progress
            const progressInterval = setInterval(() => {
                setUploadProgress(prev => Math.min(prev + 10, 90));
            }, 200);

            const response = await fetch('http://localhost:8000/api/v1/datasets/upload', {
                method: 'POST',
                body: formData,
            });

            clearInterval(progressInterval);

            if (!response.ok) {
                const errorData = await response.json();
                throw new Error(errorData.detail || 'Upload failed');
            }

            setUploadProgress(100);
            const data = await response.json();

            // Short delay to show 100%
            setTimeout(() => {
                onUploadSuccess(data);
                resetForm();
                onClose();
            }, 500);

        } catch (err) {
            setError(err.message);
            setUploadProgress(0);
        } finally {
            setIsUploading(false);
        }
    };

    const resetForm = () => {
        setFile(null);
        setName('');
        setDomain('General');
        setError(null);
        setUploadProgress(0);
    };

    return (
        <div className="modal-overlay" onClick={onClose}>
            <div className="modal-content" onClick={e => e.stopPropagation()}>
                <div className="modal-header">
                    <h3>Upload Dataset</h3>
                    <button className="close-btn" onClick={onClose}>✕</button>
                </div>

                <form onSubmit={handleSubmit} className="modal-body">
                    {error && (
                        <div className="error-alert">
                            <span className="error-icon">⚠️</span>
                            {error}
                        </div>
                    )}

                    <div className="form-group">
                        <label>Dataset Name</label>
                        <input
                            type="text"
                            value={name}
                            onChange={(e) => setName(e.target.value)}
                            placeholder="e.g., Customer Support FAQ"
                            className="form-input"
                            disabled={isUploading}
                        />
                    </div>

                    <div className="form-group">
                        <label>Domain / Category</label>
                        <select
                            value={domain}
                            onChange={(e) => setDomain(e.target.value)}
                            className="form-select"
                            disabled={isUploading}
                        >
                            <option value="General">General</option>
                            <option value="Finance">Finance</option>
                            <option value="Healthcare">Healthcare</option>
                            <option value="Legal">Legal</option>
                            <option value="Technical">Technical</option>
                            <option value="Customer Service">Customer Service</option>
                        </select>
                    </div>

                    <div
                        className={`drop-zone ${isDragging ? 'dragging' : ''} ${file ? 'has-file' : ''}`}
                        onDragOver={handleDragOver}
                        onDragLeave={handleDragLeave}
                        onDrop={handleDrop}
                        onClick={() => fileInputRef.current?.click()}
                    >
                        <input
                            type="file"
                            ref={fileInputRef}
                            onChange={handleFileSelect}
                            accept=".csv,.xlsx"
                            style={{ display: 'none' }}
                        />

                        {file ? (
                            <div className="file-info">
                                <span className="file-icon">📄</span>
                                <div className="file-details">
                                    <span className="file-name">{file.name}</span>
                                    <span className="file-size">{(file.size / 1024).toFixed(1)} KB</span>
                                </div>
                                <button
                                    type="button"
                                    className="remove-file-btn"
                                    onClick={(e) => {
                                        e.stopPropagation();
                                        setFile(null);
                                    }}
                                >
                                    ✕
                                </button>
                            </div>
                        ) : (
                            <div className="drop-prompt">
                                <span className="upload-icon-large">☁️</span>
                                <p>Drag & drop your CSV/Excel file here</p>
                                <span className="browse-link">or click to browse</span>
                            </div>
                        )}
                    </div>

                    {isUploading && (
                        <div className="upload-progress-container">
                            <div className="progress-bar">
                                <div
                                    className="progress-fill"
                                    style={{ width: `${uploadProgress}%` }}
                                ></div>
                            </div>
                            <span className="progress-text">Uploading... {uploadProgress}%</span>
                        </div>
                    )}

                    <div className="modal-footer">
                        <button
                            type="button"
                            className="btn-secondary"
                            onClick={onClose}
                            disabled={isUploading}
                        >
                            Cancel
                        </button>
                        <button
                            type="submit"
                            className="btn-primary"
                            disabled={!file || !name || isUploading}
                        >
                            {isUploading ? 'Uploading...' : 'Upload Dataset'}
                        </button>
                    </div>
                </form>
            </div>
        </div>
    );
};

export default UploadModal;
