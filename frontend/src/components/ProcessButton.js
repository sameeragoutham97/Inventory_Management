import React from 'react';

const ProcessButton = ({ files, processing, onProcess }) => {
  if (files.length === 0 || processing) return null;

  return (
    <div className="mt-6 text-center">
      <button
        onClick={onProcess}
        className="px-6 py-3 bg-green-600 text-white font-bold rounded-lg shadow hover:bg-green-700 transition"
      >
        Process Files
      </button>
    </div>
  );
};

export default ProcessButton;