import React from 'react';
import { Link } from 'react-router-dom';

const Header = () => {
  return (
    <header className="header">
      <Link to="/" className="header-logo">
        <div className="logo-icon">
          🧠
        </div>
        <span className="logo-text">
          <span>AEC</span>
        </span>
      </Link>

      <nav className="header-nav">
        <div className="profile-icon" title="Profile">
          <svg
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
          >
            <path d="M20 21v-2a4 4 0 0 0-4-4H8a4 4 0 0 0-4 4v2" />
            <circle cx="12" cy="7" r="4" />
          </svg>
        </div>
      </nav>
    </header>
  );
};

export default Header;
