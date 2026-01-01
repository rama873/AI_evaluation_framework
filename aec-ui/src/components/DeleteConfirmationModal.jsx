import React from 'react';

const DeleteConfirmationModal = ({ isOpen, onClose, onConfirm, datasetName, isDeleting }) => {
    if (!isOpen) return null;

    return (
        <div className="modal-overlay" onClick={onClose}>
            <div className="modal-content" onClick={e => e.stopPropagation()} style={{ maxWidth: '400px' }}>
                <div className="modal-header">
                    <h3 style={{ color: '#ef4444' }}>Delete Dataset</h3>
                    <button className="close-btn" onClick={onClose} disabled={isDeleting}>✕</button>
                </div>

                <div className="modal-body">
                    <p style={{ color: 'var(--text-secondary)', marginBottom: '1.5rem' }}>
                        Are you sure you want to delete <strong>{datasetName}</strong>?
                        This action cannot be undone and will remove all associated Q/A pairs and versions.
                    </p>

                    <div className="modal-footer">
                        <button
                            className="btn-secondary"
                            onClick={onClose}
                            disabled={isDeleting}
                        >
                            Cancel
                        </button>
                        <button
                            className="btn-primary"
                            onClick={onConfirm}
                            disabled={isDeleting}
                            style={{
                                background: '#ef4444',
                                boxShadow: '0 4px 12px rgba(239, 68, 68, 0.3)'
                            }}
                        >
                            {isDeleting ? 'Deleting...' : 'Delete Dataset'}
                        </button>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default DeleteConfirmationModal;
