import React from 'react';
import FileUpload from './components/FileUpload';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import HomePage from './pages/HomePage';
import UploadPage from './pages/UploadPage';

function App() {
  return (
    <Router>
      <div className='App'>
        <Routes>
          <Route path='/' element={<HomePage />} />{' '}
          <Route path='/upload' element={<UploadPage />} />{' '}
        </Routes>{' '}
      </div>{' '}
    </Router>
  );
}

export default App;
