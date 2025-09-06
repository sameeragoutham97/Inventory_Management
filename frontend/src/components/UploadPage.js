import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';

export default function UploadPage() {
  const navigate = useNavigate();
  const [dragOver, setDragOver] = useState(false);
  const [files, setFiles] = useState([]);

  const handleBackToHome = () => {
    navigate('/');
  };

  const handleDragOver = (e) => {
    e.preventDefault();
    setDragOver(true);
  };

  const handleDragLeave = (e) => {
    e.preventDefault();
    setDragOver(false);
  };

  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const droppedFiles = Array.from(e.dataTransfer.files);
    setFiles(droppedFiles);
  };

  const handleFileSelect = (e) => {
    const selectedFiles = Array.from(e.target.files);
    setFiles(selectedFiles);
  };

  return (
    <div className='font-sans text-gray-800'>
      {' '}
      {/* Header Section - Matching Homepage Hero Style */}{' '}
      <section className='relative bg-gradient-to-r from-blue-100 to-blue-50 py-16 px-6'>
        <div className='max-w-6xl mx-auto'>
          {' '}
          {/* Navigation */}{' '}
          <div className='flex items-center justify-between mb-8'>
            <h2 className='text-3xl font-bold text-blue-700'>
              {' '}
              Invoice Extractor{' '}
            </h2>{' '}
            <button
              onClick={handleBackToHome}
              className='flex items-center text-blue-600 hover:text-blue-800 transition font-semibold'
            >
              <svg
                className='w-5 h-5 mr-2'
                fill='none'
                stroke='currentColor'
                viewBox='0 0 24 24'
              >
                <path
                  strokeLinecap='round'
                  strokeLinejoin='round'
                  strokeWidth={2}
                  d='M15 19l-7-7 7-7'
                />
              </svg>
              Back to Home{' '}
            </button>{' '}
          </div>{' '}
          {/* Main Header */}{' '}
          <div className='text-center'>
            <h1 className='text-4xl md:text-5xl font-extrabold text-blue-700 mb-6'>
              Upload Your PDF Invoices{' '}
            </h1>{' '}
            <p className='text-xl md:text-2xl mb-6 max-w-2xl mx-auto'>
              Select your PDF invoice files and we 'll extract all the data
              automatically.The results will be formatted and ready for your
              inventory system.{' '}
            </p>{' '}
          </div>{' '}
        </div>{' '}
      </section>{' '}
      {/* Upload Section */}{' '}
      <section className='py-20 px-6 bg-white'>
        <div className='max-w-4xl mx-auto'>
          {' '}
          {/* Upload Area */}{' '}
          <div
            className={`border-2 border-dashed rounded-xl p-12 text-center transition-all ${
              dragOver
                ? 'border-blue-500 bg-blue-50'
                : 'border-gray-300 hover:border-gray-400'
            }`}
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
          >
            <div className='mx-auto mb-6 w-24 h-24 bg-blue-100 rounded-full flex items-center justify-center'>
              <svg
                className='w-12 h-12 text-blue-600'
                fill='none'
                stroke='currentColor'
                viewBox='0 0 24 24'
              >
                <path
                  strokeLinecap='round'
                  strokeLinejoin='round'
                  strokeWidth={1.5}
                  d='M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z'
                />
              </svg>{' '}
            </div>{' '}
            <h3 className='text-2xl font-semibold text-gray-700 mb-2'>
              Drop your PDF files here{' '}
            </h3>{' '}
            <p className='text-gray-500 mb-6'>
              Or click the button below to browse and select files{' '}
            </p>{' '}
            <label className='inline-block px-8 py-4 bg-blue-600 text-white font-bold rounded-lg shadow hover:bg-blue-700 transition cursor-pointer'>
              Choose PDF Files{' '}
              <input
                type='file'
                multiple
                accept='.pdf'
                onChange={handleFileSelect}
                className='hidden'
              />
            </label>{' '}
          </div>{' '}
          {/* Selected Files Display */}{' '}
          {files.length > 0 && (
            <div className='mt-8'>
              <h3 className='text-xl font-semibold mb-4'> Selected Files: </h3>{' '}
              <div className='space-y-2'>
                {' '}
                {files.map((file, index) => (
                  <div
                    key={index}
                    className='flex items-center justify-between p-3 bg-gray-50 rounded-lg'
                  >
                    <div className='flex items-center'>
                      <svg
                        className='w-6 h-6 text-red-600 mr-3'
                        fill='none'
                        stroke='currentColor'
                        viewBox='0 0 24 24'
                      >
                        <path
                          strokeLinecap='round'
                          strokeLinejoin='round'
                          strokeWidth={2}
                          d='M7 21h10a2 2 0 002-2V9.414a1 1 0 00-.293-.707l-5.414-5.414A1 1 0 0012.586 3H7a2 2 0 00-2 2v14a2 2 0 002 2z'
                        />
                      </svg>{' '}
                      <span className='font-medium'> {file.name} </span>{' '}
                    </div>{' '}
                    <span className='text-sm text-gray-500'>
                      {' '}
                      {(file.size / 1024 / 1024).toFixed(2)}
                      MB{' '}
                    </span>{' '}
                  </div>
                ))}{' '}
              </div>{' '}
              <div className='mt-6 text-center'>
                <button className='px-8 py-4 bg-green-600 text-white font-bold rounded-lg shadow hover:bg-green-700 transition'>
                  Process {files.length}
                  File {files.length > 1 ? 's' : ''}{' '}
                </button>{' '}
              </div>{' '}
            </div>
          )}{' '}
        </div>{' '}
      </section>{' '}
      {/* Features Section - Matching Homepage Style */}{' '}
      <section className='py-20 px-6 bg-gray-50'>
        <h2 className='text-4xl font-bold text-center mb-12'> How It Works </h2>{' '}
        <div className='grid md:grid-cols-3 gap-8 max-w-6xl mx-auto text-center'>
          <div className='p-6 bg-white border rounded-lg shadow hover:shadow-lg transition'>
            <div className='mx-auto mb-4 w-16 h-16 bg-blue-100 rounded-full flex items-center justify-center'>
              <svg
                className='w-8 h-8 text-blue-600'
                fill='none'
                stroke='currentColor'
                viewBox='0 0 24 24'
              >
                <path
                  strokeLinecap='round'
                  strokeLinejoin='round'
                  strokeWidth={2}
                  d='M7 16a4 4 0 01-.88-7.903A5 5 0 1115.9 6L16 6a5 5 0 011 9.9M15 13l-3-3m0 0l-3 3m3-3v12'
                />
              </svg>{' '}
            </div>{' '}
            <h3 className='text-2xl font-semibold mb-2'> 1. Upload Files </h3>{' '}
            <p>
              Drag and drop your PDF invoice files or click to browse and select
              multiple files at once.{' '}
            </p>{' '}
          </div>{' '}
          <div className='p-6 bg-white border rounded-lg shadow hover:shadow-lg transition'>
            <div className='mx-auto mb-4 w-16 h-16 bg-green-100 rounded-full flex items-center justify-center'>
              <svg
                className='w-8 h-8 text-green-600'
                fill='none'
                stroke='currentColor'
                viewBox='0 0 24 24'
              >
                <path
                  strokeLinecap='round'
                  strokeLinejoin='round'
                  strokeWidth={2}
                  d='M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z'
                />
              </svg>{' '}
            </div>{' '}
            <h3 className='text-2xl font-semibold mb-2'> 2. AI Processing </h3>{' '}
            <p>
              Our advanced OCR and AI technology extracts all invoice data with
              high accuracy in seconds.{' '}
            </p>{' '}
          </div>{' '}
          <div className='p-6 bg-white border rounded-lg shadow hover:shadow-lg transition'>
            <div className='mx-auto mb-4 w-16 h-16 bg-purple-100 rounded-full flex items-center justify-center'>
              <svg
                className='w-8 h-8 text-purple-600'
                fill='none'
                stroke='currentColor'
                viewBox='0 0 24 24'
              >
                <path
                  strokeLinecap='round'
                  strokeLinejoin='round'
                  strokeWidth={2}
                  d='M12 10v6m0 0l-3-3m3 3l3-3m2 8H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z'
                />
              </svg>{' '}
            </div>{' '}
            <h3 className='text-2xl font-semibold mb-2'>
              {' '}
              3. Get Structured Data{' '}
            </h3>{' '}
            <p>
              Receive clean, formatted Excel Sheet of all the invoices ready for
              ready to upload for your inventory management system.{' '}
            </p>{' '}
          </div>{' '}
        </div>{' '}
      </section>{' '}
      {/* Call to Action Section - Matching Homepage */}{' '}
      <section className='py-20 px-6 bg-blue-50 text-center'>
        <h2 className='text-3xl font-bold mb-6'> Need Help ? </h2>{' '}
        <p className='text-xl mb-8 max-w-2xl mx-auto text-gray-600'>
          Check out our documentation or contact support if you need assistance
          with file uploads or data extraction.{' '}
        </p>{' '}
        <div className='space-x-4'>
          <button className='inline-block px-6 py-3 bg-white text-blue-600 font-bold rounded-lg shadow hover:shadow-lg transition border-2 border-blue-600'>
            View Documentation{' '}
          </button>{' '}
          <button className='inline-block px-6 py-3 bg-blue-600 text-white font-bold rounded-lg shadow hover:bg-blue-700 transition'>
            Contact Support{' '}
          </button>{' '}
        </div>{' '}
      </section>{' '}
      {/* Footer - Matching Homepage */}{' '}
      <footer className='py-8 bg-blue-700 text-white text-center'>
        {' '}
        © 2025 Invoice Extractor.All rights reserved.{' '}
      </footer>{' '}
    </div>
  );
}
