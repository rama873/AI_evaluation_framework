import React from 'react';
import { Link } from 'react-router-dom';

const features = [
    {
        id: 'rag',
        title: 'RAG',
        icon: '📚',
        description: 'Retrieval-Augmented Generation evaluation',
        path: '/rag',
        enabled: true
    },
    {
        id: 'mcp',
        title: 'MCP',
        icon: '🔌',
        description: 'Model Context Protocol integrations',
        path: '/mcp',
        enabled: false
    },
    {
        id: 'agents',
        title: 'Agents',
        icon: '🤖',
        description: 'AI Agent performance analysis',
        path: '/agents',
        enabled: false
    },
    {
        id: 'inprogress',
        title: 'Coming Soon',
        icon: '🚧',
        description: 'More features in development',
        path: '/coming-soon',
        enabled: false
    },
];

const FeatureCards = () => {
    return (
        <div className="features-grid">
            {features.map((feature) => (
                feature.enabled ? (
                    <Link
                        key={feature.id}
                        to={feature.path}
                        className="feature-card"
                    >
                        <div className="feature-icon">{feature.icon}</div>
                        <h3 className="feature-title">{feature.title}</h3>
                        <p className="feature-description">{feature.description}</p>
                    </Link>
                ) : (
                    <div
                        key={feature.id}
                        className="feature-card disabled"
                        onClick={(e) => e.preventDefault()}
                    >
                        <span className="feature-badge">Coming Soon</span>
                        <div className="feature-icon">{feature.icon}</div>
                        <h3 className="feature-title">{feature.title}</h3>
                        <p className="feature-description">{feature.description}</p>
                    </div>
                )
            ))}
        </div>
    );
};

export default FeatureCards;
