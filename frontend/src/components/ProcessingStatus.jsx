import React from "react";
export default function ProcessingStatus({ status }) {
  return (
    <div className='mt-4 p-3 bg-blue-50 border-l-4 border-blue-400 rounded'>
      <p className='text-blue-800'>{status}</p>
    </div>
  );
}
