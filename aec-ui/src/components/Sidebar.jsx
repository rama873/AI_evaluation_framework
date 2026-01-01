import React from 'react';
import { NavLink, useLocation } from 'react-router-dom';

const menuItems = [
    { id: 'dashboard', label: 'Dashboard', icon: '📊', path: '/rag' },
    { id: 'evaluation', label: 'Evaluation', icon: '✅', path: '/rag/evaluation' },
    { id: 'datasets', label: 'Datasets', icon: '📁', path: '/rag/datasets' },
    { id: 'simulation', label: 'Simulation', icon: '🔄', path: '/rag/simulation' },
    { id: 'synthetic', label: 'Synthetic Data Generation', icon: '🧪', path: '/rag/synthetic' },
    { id: 'compare', label: 'Compare Runs', icon: '📈', path: '/rag/compare' },
];

const Sidebar = () => {
    const location = useLocation();

    const isActive = (path) => {
        if (path === '/rag') {
            return location.pathname === '/rag';
        }
        return location.pathname.startsWith(path);
    };

    return (
        <aside className="sidebar">
            <div className="sidebar-header">
                <span className="sidebar-title">MENU</span>
            </div>

            <nav className="sidebar-nav">
                <ul className="sidebar-menu">
                    {menuItems.map((item) => (
                        <li key={item.id}>
                            <NavLink
                                to={item.path}
                                className={`sidebar-menu-item ${isActive(item.path) ? 'active' : ''}`}
                                end={item.path === '/rag'}
                            >
                                <span className="sidebar-menu-icon">{item.icon}</span>
                                <span className="sidebar-menu-label">{item.label}</span>
                            </NavLink>
                        </li>
                    ))}
                </ul>
            </nav>

            <div className="sidebar-footer">
                <div className="sidebar-section-title">SUPPORT</div>
                <ul className="sidebar-menu">
                    <li>
                        <a href="#" className="sidebar-menu-item">
                            <span className="sidebar-menu-icon">❓</span>
                            <span className="sidebar-menu-label">Help</span>
                        </a>
                    </li>
                    <li>
                        <a href="#" className="sidebar-menu-item">
                            <span className="sidebar-menu-icon">⚙️</span>
                            <span className="sidebar-menu-label">Settings</span>
                        </a>
                    </li>
                </ul>
            </div>
        </aside>
    );
};

export default Sidebar;
