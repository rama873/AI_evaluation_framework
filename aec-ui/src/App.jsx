import { BrowserRouter as Router, Routes, Route, useLocation } from 'react-router-dom';
import Header from './components/Header';
import Footer from './components/Footer';
import Home from './pages/Home';
import RAGPage from './pages/RAGPage';
import './index.css';

function AppContent() {
  const location = useLocation();
  const isRAGPage = location.pathname.startsWith('/rag');

  return (
    <div className="app-container">
      <Header />

      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/rag/*" element={<RAGPage />} />
      </Routes>

      {!isRAGPage && <Footer />}
    </div>
  );
}

function App() {
  return (
    <Router>
      <AppContent />
    </Router>
  );
}

export default App;
