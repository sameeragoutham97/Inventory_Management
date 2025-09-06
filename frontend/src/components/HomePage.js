import React from 'react';
import FileUpload from './FileUpload';

export default function HomePage() {
  return (
    <div className='font-sans text-gray-800'>
      {' '}
      {/* Hero Section */}{' '}
      <section className='relative bg-gradient-to-r from-blue-100 to-blue-50 py-32 px-6 text-center'>
        <img
          src='https://source.unsplash.com/800x400/?invoice,document'
          alt='Invoices'
          className='absolute right-0 top-0 w-1/3 opacity-20 hidden md:block'
        />
        <h1 className='text-5xl md:text-6xl font-extrabold text-blue-700 mb-6'>
          Upload PDF Invoices, Auto - Sync Your Inventory{' '}
        </h1>{' '}
        <p className='text-xl md:text-2xl mb-6 max-w-2xl mx-auto'>
          Transform PDF Invoices into Inventory Data Automatically.Save time,
          reduce errors, and streamline your workflow.{' '}
        </p>{' '}
        <a
          href='#upload'
          className='inline-block px-8 py-4 bg-blue-600 text-white font-bold rounded-lg shadow hover:bg-blue-700 transition'
        >
          Get Started{' '}
        </a>{' '}
      </section>
      {/* Features Section */}{' '}
      <section className='py-20 px-6 bg-white'>
        <h2 className='text-4xl font-bold text-center mb-12'>
          Why Choose Us ?
        </h2>{' '}
        <div className='grid md:grid-cols-3 gap-8 max-w-6xl mx-auto text-center'>
          <div className='p-6 border rounded-lg shadow hover:shadow-lg transition'>
            {' '}
            {/* Lightning bolt icon */}{' '}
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
                  d='M13 10V3L4 14h7v7l9-11h-7z'
                />
              </svg>{' '}
            </div>{' '}
            <h3 className='text-2xl font-semibold mb-2'> Lightning Fast </h3>{' '}
            <p>
              Process hundreds of invoices in minutes with 99.9 % accuracy,
              backed by enterprise - grade infrastructure.{' '}
            </p>{' '}
          </div>
          <div className='p-6 border rounded-lg shadow hover:shadow-lg transition'>
            {' '}
            {/* Database/Chart icon */}{' '}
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
                  d='M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z'
                />
              </svg>{' '}
            </div>{' '}
            <h3 className='text-2xl font-semibold mb-2'>
              {' '}
              Clean, Ready - to - Use Data{' '}
            </h3>{' '}
            <p>
              Get perfectly formatted JSON data that integrates seamlessly with
              any inventory management system.{' '}
            </p>{' '}
          </div>
          <div className='p-6 border rounded-lg shadow hover:shadow-lg transition'>
            {' '}
            {/* User-friendly icon */}{' '}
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
                  d='M14.828 14.828a4 4 0 01-5.656 0M9 10h1.5a2.5 2.5 0 110 5H9V10zm0 5V7a1 1 0 011-1h.5a2.5 2.5 0 110 5H10v3a1 1 0 01-1 1H9z'
                />
              </svg>{' '}
            </div>{' '}
            <h3 className='text-2xl font-semibold mb-2'>
              {' '}
              Zero Learning Curve{' '}
            </h3>{' '}
            <p>
              Drag, drop, done.No technical knowledge required– your team will
              be up and running in minutes.{' '}
            </p>{' '}
          </div>{' '}
        </div>{' '}
      </section>
      {/* Call to Action Section */}{' '}
      <section className='py-20 px-6 bg-blue-50 text-center'>
        <h2 className='text-3xl font-bold mb-6'> Ready to Get Started ? </h2>{' '}
        <p className='text-xl mb-8 max-w-2xl mx-auto text-gray-600'>
          Join thousands of businesses already using our platform to streamline
          their invoice processing.{' '}
        </p>{' '}
        <Link
          to='/upload'
          className='inline-block px-8 py-4 bg-blue-600 text-white font-bold rounded-lg shadow hover:bg-blue-700 transition text-lg'
        >
          Start Processing Invoices{' '}
        </Link>{' '}
      </section>
      {/* Footer */}{' '}
      <footer className='py-8 bg-blue-700 text-white text-center'>
        {' '}
        ©2025 Invoice Extractor.All rights reserved.{' '}
      </footer>{' '}
    </div>
  );
}
