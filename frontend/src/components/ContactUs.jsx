import React from "react";

export default function ContactUs() {
  return (
    <section className="py-20 px-6 bg-blue-50 text-center">
      <h2 className="text-3xl font-bold mb-6">Need Help?</h2>
      <p className="text-xl mb-8 max-w-2xl mx-auto text-gray-600">
        Check out our documentation or contact support if you need assistance with file uploads or data extraction.
      </p>
      <div className="space-x-4">
        <button className="inline-block px-6 py-3 bg-white text-blue-600 font-bold rounded-lg shadow hover:shadow-lg transition border-2 border-blue-600">
          View Documentation
        </button>
        <button className="inline-block px-6 py-3 bg-blue-600 text-white font-bold rounded-lg shadow hover:bg-blue-700 transition">
          Contact Support
        </button>
      </div>
    </section>
  );
}
