import React from 'react';
import FeatureCards from '../components/FeatureCards';

const Home = () => {
    return (
        <main className="main-content">
            <section className="hero-section">
                <h1 className="hero-title">
                    AI <span>Evaluation</span> Framework
                </h1>
                <p className="hero-subtitle">
                    Comprehensive tools for evaluating and benchmarking AI systems,
                    RAG pipelines, and intelligent agents.
                </p>
            </section>

            <FeatureCards />
        </main>
    );
};

export default Home;
