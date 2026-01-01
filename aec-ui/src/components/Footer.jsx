import React from 'react';

const Footer = () => {
    const currentYear = new Date().getFullYear();

    return (
        <footer className="footer">
            <div className="footer-content">
                <span>© {currentYear} AI Evaluation Console</span>
                <span>•</span>
                <span>Built with <span className="footer-heart">♥</span> for AI Excellence</span>
            </div>
        </footer>
    );
};

export default Footer;
