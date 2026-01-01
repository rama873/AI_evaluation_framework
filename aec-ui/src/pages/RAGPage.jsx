import React from 'react';
import { Routes, Route, Link } from 'react-router-dom';
import Sidebar from '../components/Sidebar';
import Datasets from '../components/Datasets';
import Evaluation from '../components/Evaluation';

// Dashboard Sub-page
const Dashboard = () => (
    <div className="rag-content-card">
        <div className="welcome-section">
            <h2>Welcome to RAG Evaluation</h2>
            <p>Summary and analytics of your RAG pipeline evaluations.</p>
        </div>

        <div className="stats-grid">
            <div className="stat-card">
                <div className="stat-header">
                    <span className="stat-icon">📊</span>
                    <span className="stat-trend up">↗</span>
                </div>
                <div className="stat-value">24</div>
                <div className="stat-label">Total Evaluations</div>
                <div className="stat-change up">↑ 12% from last month</div>
            </div>

            <div className="stat-card">
                <div className="stat-header">
                    <span className="stat-icon">📁</span>
                    <span className="stat-trend up">↗</span>
                </div>
                <div className="stat-value">8</div>
                <div className="stat-label">Active Datasets</div>
                <div className="stat-change up">↑ 2 new datasets</div>
            </div>

            <div className="stat-card">
                <div className="stat-header">
                    <span className="stat-icon">✅</span>
                    <span className="stat-trend up">↗</span>
                </div>
                <div className="stat-value">92%</div>
                <div className="stat-label">Avg. Accuracy</div>
                <div className="stat-change up">↑ 3.5% improvement</div>
            </div>

            <div className="stat-card">
                <div className="stat-header">
                    <span className="stat-icon">🔄</span>
                    <span className="stat-trend down">↘</span>
                </div>
                <div className="stat-value">156</div>
                <div className="stat-label">Simulation Runs</div>
                <div className="stat-change down">↓ 5% from last week</div>
            </div>
        </div>

        <div className="dashboard-grid">
            <div className="chart-card">
                <div className="chart-header">
                    <h3>Evaluation Performance</h3>
                    <div className="chart-legend">
                        <span className="legend-item"><span className="dot primary"></span> Precision</span>
                        <span className="legend-item"><span className="dot secondary"></span> Recall</span>
                    </div>
                </div>
                <div className="chart-placeholder">
                    <p>📈 Chart visualization will appear here</p>
                </div>
            </div>

            <div className="activity-card">
                <div className="activity-header">
                    <h3>Recent Activity</h3>
                    <button className="see-all-btn">See all</button>
                </div>
                <ul className="activity-list">
                    <li className="activity-item">
                        <span className="activity-icon">✅</span>
                        <div className="activity-content">
                            <span className="activity-title">Evaluation completed</span>
                            <span className="activity-time">2 hours ago</span>
                        </div>
                    </li>
                    <li className="activity-item">
                        <span className="activity-icon">📁</span>
                        <div className="activity-content">
                            <span className="activity-title">Dataset uploaded</span>
                            <span className="activity-time">5 hours ago</span>
                        </div>
                    </li>
                    <li className="activity-item">
                        <span className="activity-icon">🧪</span>
                        <div className="activity-content">
                            <span className="activity-title">Synthetic data generated</span>
                            <span className="activity-time">1 day ago</span>
                        </div>
                    </li>
                </ul>
            </div>
        </div>
    </div>
);

// Datasets component is now imported from ../components/Datasets

const Simulation = () => (
    <div className="rag-content-card">
        <h2>Simulation</h2>
        <p>Simulate RAG pipeline scenarios.</p>
        <div className="placeholder-content">
            <span>🔄</span>
            <p>Simulation features coming soon...</p>
        </div>
    </div>
);

const SyntheticData = () => (
    <div className="rag-content-card">
        <h2>Synthetic Data Generation</h2>
        <p>Generate synthetic test data for evaluations.</p>
        <div className="placeholder-content">
            <span>🧪</span>
            <p>Synthetic data generation coming soon...</p>
        </div>
    </div>
);

const CompareRuns = () => (
    <div className="rag-content-card">
        <h2>Compare Runs</h2>
        <p>Compare different evaluation runs side by side.</p>
        <div className="placeholder-content">
            <span>📈</span>
            <p>Run comparison coming soon...</p>
        </div>
    </div>
);

const RAGPage = () => {
    return (
        <div className="rag-layout">
            <Sidebar />

            <main className="rag-main">
                <header className="rag-header">
                    <nav className="page-breadcrumb">
                        <Link to="/">Home</Link>
                        <span>/</span>
                        <span>RAG</span>
                    </nav>
                </header>

                <div className="rag-content">
                    <Routes>
                        <Route index element={<Dashboard />} />
                        <Route path="evaluation" element={<Evaluation />} />
                        <Route path="datasets" element={<Datasets />} />
                        <Route path="simulation" element={<Simulation />} />
                        <Route path="synthetic" element={<SyntheticData />} />
                        <Route path="compare" element={<CompareRuns />} />
                    </Routes>
                </div>
            </main>
        </div>
    );
};

export default RAGPage;
