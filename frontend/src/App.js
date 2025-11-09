import React from 'react';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import HomePage from './pages/HomePage';
import UploadPage from './pages/UploadPage';
import LogsPage from './pages/LogsPage';
import InvoicesPage from './pages/InvoicesPage';

function App() {
  return (
    <Router>
      <div className='App'>
        <Routes>
          <Route path='/' element={<HomePage />} />
          <Route path='/upload' element={<UploadPage />} />
          <Route path='/logs' element={<LogsPage />} />
          <Route path='/invoices' element={<InvoicesPage />} />
        </Routes>
      </div>
    </Router>
  );
}

export default App;
