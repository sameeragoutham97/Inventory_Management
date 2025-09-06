import React from "react";
export default function UploadArea({
  dragOver,
  setDragOver,
  onDrop,
  onFileSelect,
}) {
  return (
    <div
      className={`border-2 border-dashed rounded-xl p-12 text-center transition-all ${
        dragOver
          ? 'border-blue-500 bg-blue-50'
          : 'border-gray-300 hover:border-gray-400'
      }`}
      onDragOver={(e) => {
        e.preventDefault();
        setDragOver(true);
      }}
      onDragLeave={(e) => {
        e.preventDefault();
        setDragOver(false);
      }}
      onDrop={onDrop}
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
        </svg>
      </div>
      <h3 className='text-2xl font-semibold text-gray-700 mb-2'>
        Drop your PDF files here
      </h3>
      <p className='text-gray-500 mb-6'>Or click below to select files</p>
      <label className='inline-block px-8 py-4 bg-blue-600 text-white font-bold rounded-lg shadow hover:bg-blue-700 transition cursor-pointer'>
        Choose PDF Files
        <input
          type='file'
          multiple
          accept='.pdf'
          onChange={onFileSelect}
          className='hidden'
        />
      </label>
    </div>
  );
}
