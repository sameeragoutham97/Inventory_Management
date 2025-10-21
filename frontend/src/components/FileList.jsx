import React from "react";

export default function FileList({ files, onClear }) {
  return (
    <div className='mt-8'>
      <div className='flex items-center justify-between mb-4'>
        <h3 className='text-xl font-semibold'>Selected Files:</h3>
        <button
          onClick={onClear}
          className='text-red-600 hover:text-red-800 font-medium'
        >
          Clear All
        </button>
      </div>
      <div className='space-y-2'>
        {files.map((file, index) => (
          <div
            key={index}
            className='flex items-center justify-between p-3 bg-gray-50 rounded-lg'
          >
            <span className='font-medium'>{file.name}</span>
            <span className='text-sm text-gray-500'>
              {(file.size / 1024 / 1024).toFixed(2)} MB
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
