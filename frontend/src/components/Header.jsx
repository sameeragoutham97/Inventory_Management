import React from "react";
import { useNavigate } from "react-router-dom";

export default function Header({ onBack }) {
  const navigate = useNavigate();

  return (
    <div className='flex items-center justify-between mb-8'>
      <h2 className='text-3xl font-bold text-blue-700'>Invoice Extractor</h2>
      <div className='flex items-center gap-4'>
        <button
          onClick={() => navigate('/invoices')}
          className='flex items-center text-gray-600 hover:text-blue-700 transition font-semibold'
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
              d='M19 11H5m14 0a2 2 0 012 2v6a2 2 0 01-2 2H5a2 2 0 01-2-2v-6a2 2 0 012-2m14 0V9a2 2 0 00-2-2M5 11V9a2 2 0 012-2m0 0V5a2 2 0 012-2h6a2 2 0 012 2v2M7 7h10'
            />
          </svg>
          Invoices
        </button>
        <button
          onClick={() => navigate('/logs')}
          className='flex items-center text-gray-600 hover:text-blue-700 transition font-semibold'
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
              d='M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z'
            />
          </svg>
          Logs
        </button>
        <button
          onClick={() => navigate('/profile')}
          className='flex items-center text-gray-600 hover:text-blue-700 transition font-semibold'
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
              d='M16 7a4 4 0 11-8 0 4 4 0 018 0zM12 14a7 7 0 00-7 7h14a7 7 0 00-7-7z'
            />
          </svg>
          Profile
        </button>
        {onBack && (
          <button
            onClick={onBack}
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
            Back to Home
          </button>
        )}
      </div>
    </div>
  );
}
