import React from "react";
export default function Header({ onBack }) {
  return (
    <div className='flex items-center justify-between mb-8'>
      <h2 className='text-3xl font-bold text-blue-700'>Invoice Extractor</h2>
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
  );
}
