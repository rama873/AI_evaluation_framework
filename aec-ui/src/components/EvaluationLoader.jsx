import React from 'react';

const EvaluationLoader = () => {
    return (
        <div className="evaluation-loader-overlay">
            <div className="evaluation-loader-container">
                {/* Animated Orb */}
                <div className="loader-orb">
                    <div className="orb-core"></div>
                    <div className="orb-ring orb-ring-1"></div>
                    <div className="orb-ring orb-ring-2"></div>
                    <div className="orb-ring orb-ring-3"></div>
                </div>
                
                {/* Pulsing Circles */}
                <div className="loader-pulses">
                    <div className="pulse pulse-1"></div>
                    <div className="pulse pulse-2"></div>
                    <div className="pulse pulse-3"></div>
                </div>
                
                {/* Loading Text */}
                <div className="loader-text">
                    <h3>Evaluating RAG Pipeline</h3>
                    <div className="loader-dots">
                        <span className="dot dot-1">.</span>
                        <span className="dot dot-2">.</span>
                        <span className="dot dot-3">.</span>
                    </div>
                    <p className="loader-subtext">Processing queries and computing metrics</p>
                </div>
                
                {/* Progress Bar */}
                <div className="loader-progress">
                    <div className="progress-bar">
                        <div className="progress-fill"></div>
                    </div>
                </div>
            </div>
        </div>
    );
};

export default EvaluationLoader;

