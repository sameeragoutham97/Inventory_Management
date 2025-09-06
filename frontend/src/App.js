import React from 'react';
import FileUpload from './components/FileUpload';
import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import HomePage from './components/HomePage';

function App() {
  return (
    <Router>
      <div className='App'>
        <Routes>
          <Route path='/' element={<HomePage />} />{' '}
          <Route path='/upload' element={<FileUpload />} />{' '}
        </Routes>{' '}
      </div>{' '}
    </Router>
  );
}

export default App;
