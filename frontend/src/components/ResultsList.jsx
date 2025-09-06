import React from "react";
export default function ResultsList({ results, onDownload }) {
  return (
    <div className='mt-8 p-6 bg-gray-50 rounded-lg'>
      <div className='flex items-center justify-between mb-4'>
        <h3 className='text-xl font-semibold'>Processing Results</h3>
        <button
          onClick={onDownload}
          className='px-4 py-2 bg-blue-600 text-white font-medium rounded-lg hover:bg-blue-700 transition'
        >
          Download Results
        </button>
      </div>
      <div className='space-y-3'>
        {results.map((result, index) => (
          <div
            key={index}
            className={`p-4 rounded-lg border-l-4 ${
              result.status === 'success'
                ? 'bg-green-50 border-green-400'
                : 'bg-red-50 border-red-400'
            }`}
          >
            <div className='flex items-center justify-between'>
              <span className='font-medium'>{result.fileName}</span>
              <span
                className={`px-2 py-1 text-sm font-medium rounded ${
                  result.status === 'success'
                    ? 'bg-green-100 text-green-800'
                    : 'bg-red-100 text-red-800'
                }`}
              >
                {result.status === 'success' ? 'Success' : 'Error'}
              </span>
            </div>
            {result.status === 'error' && (
              <p className='text-red-700 text-sm mt-2'>{result.error}</p>
            )}
            {result.status === 'success' && result.data && (
              <details className='text-sm mt-2'>
                <summary className='cursor-pointer text-gray-600 hover:text-gray-800'>
                  View extracted data
                </summary>
                <pre className='mt-2 p-2 bg-white rounded text-xs overflow-auto max-h-32'>
                  {JSON.stringify(result.data, null, 2)}
                </pre>
              </details>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
