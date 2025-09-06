import React from 'react';
import { Link } from 'react-router-dom';
import FileUpload from './FileUpload';

export default function UploadPage() {
  return (
    <div className='font-sans text-gray-800 min-h-screen bg-gray-50'>
      {' '}
      {/* Header/Navigation */}{' '}
      <header className='bg-white shadow-sm py-4 px-6'>
        <div className='max-w-6xl mx-auto flex items-center justify-between'>
          <Link to='/' className='text-2xl font-bold text-blue-700'>
            Invoice Extractor{' '}
          </Link>{' '}
          <Link to='/' className='text-blue-600 hover:text-blue-800 transition'>
            ←Back to Home{' '}
          </Link>{' '}
        </div>{' '}
      </header>
      {/* Main Upload Section */}{' '}
      <main className='py-16 px-6'>
        <div className='max-w-4xl mx-auto text-center'>
          <h1 className='text-4xl md:text-5xl font-bold text-gray-800 mb-6'>
            Upload Your PDF Invoices{' '}
          </h1>{' '}
          <p className='text-xl text-gray-600 mb-12 max-w-2xl mx-auto'>
            Select your PDF invoice files and we 'll extract all the data
            automatically. The results will be formatted and ready for your
            inventory system.{' '}
          </p>
          {/* Upload Component */}{' '}
          <div className='bg-white rounded-xl shadow-lg p-8'>
            <FileUpload />
          </div>
          {/* Features List */}{' '}
          <div className='mt-16 grid md:grid-cols-3 gap-8 text-left'>
            <div className='bg-white p-6 rounded-lg shadow'>
              <div className='w-12 h-12 bg-blue-100 rounded-lg flex items-center justify-center mb-4'>
                <svg
                  className='w-6 h-6 text-blue-600'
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
              <h3 className='text-lg font-semibold mb-2'> Drag & Drop </h3>{' '}
              <p className='text-gray-600'>
                {' '}
                Simply drag your PDF files or click to browse and select
                multiple files at once.{' '}
              </p>{' '}
            </div>
            <div className='bg-white p-6 rounded-lg shadow'>
              <div className='w-12 h-12 bg-green-100 rounded-lg flex items-center justify-center mb-4'>
                <svg
                  className='w-6 h-6 text-green-600'
                  fill='none'
                  stroke='currentColor'
                  viewBox='0 0 24 24'
                >
                  <path
                    strokeLinecap='round'
                    strokeLinejoin='round'
                    strokeWidth={2}
                    d='M13 10V3L4 14h7v7l9-11h-7z'
                  />
                </svg>{' '}
              </div>{' '}
              <h3 className='text-lg font-semibold mb-2'>
                {' '}
                Instant Processing{' '}
              </h3>{' '}
              <p className='text-gray-600'>
                {' '}
                Advanced OCR technology extracts invoice data in seconds with
                high accuracy.{' '}
              </p>{' '}
            </div>
            <div className='bg-white p-6 rounded-lg shadow'>
              <div className='w-12 h-12 bg-purple-100 rounded-lg flex items-center justify-center mb-4'>
                <svg
                  className='w-6 h-6 text-purple-600'
                  fill='none'
                  stroke='currentColor'
                  viewBox='0 0 24 24'
                >
                  <path
                    strokeLinecap='round'
                    strokeLinejoin='round'
                    strokeWidth={2}
                    d='M8 7H5a2 2 0 00-2 2v9a2 2 0 002 2h14a2 2 0 002-2V9a2 2 0 00-2-2h-3m-1 4l-3-3m0 0l-3 3m3-3v12'
                  />
                </svg>{' '}
              </div>{' '}
              <h3 className='text-lg font-semibold mb-2'> Export Ready </h3>{' '}
              <p className='text-gray-600'>
                {' '}
                Get clean JSON data ready for direct integration with your
                inventory system.{' '}
              </p>{' '}
            </div>{' '}
          </div>{' '}
        </div>{' '}
      </main>
      {/* Footer */}{' '}
      <footer className='py-8 bg-blue-700 text-white text-center mt-16'>
        {' '}
        ©2025 Invoice Extractor.All rights reserved.{' '}
      </footer>{' '}
    </div>
  );
}
