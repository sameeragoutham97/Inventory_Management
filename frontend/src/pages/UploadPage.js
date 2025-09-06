import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import Header from "../components/Header";
import UploadArea from "../components/UploadArea";
import FileList from "../components/FileList";
import ProcessingStatus from "../components/ProcessingStatus";
import ResultsList from "../components/ResultsList";
import Features from "../components/Features";
import ContactUs from "../components/ContactUs";
import Footer from "../components/Footer";

export default function UploadPage() {
  const [files, setFiles] = useState([]);
  const [dragOver, setDragOver] = useState(false);
  const [processing, setIsProcessing] = useState(false);
  const [status, setProcessingStatus] = useState('');
  const [results, setProcessedResults] = useState([]);
  const navigate = useNavigate();

  // Handle file selection
  const handleFileSelect = (e) => {
    const selected = Array.from(e.target.files);
    setFiles((prev) => [...prev, ...selected]);
  };

  // Handle drag & drop
  const handleDrop = (e) => {
    e.preventDefault();
    setDragOver(false);
    const dropped = Array.from(e.dataTransfer.files).filter(
      (file) => file.type === "application/pdf"
    );
    setFiles((prev) => [...prev, ...dropped]);
  };

  // Clear file list
  const clearFiles = () => {
    setFiles([]);
  };

  const processFiles = async () => {
    setIsProcessing(true);
    setProcessedResults([]);
    setProcessingStatus('Starting processing...');

    const results = [];

    for (let i = 0; i < files.length; i++) {
      const file = files[i];
      setProcessingStatus(
        `Processing ${file.name} (${i + 1} of ${files.length})`
      );

      try {
        const formData = new FormData();
        formData.append('file', file);

        const response = await axios.post(
          'http://localhost:8000/upload/pdf',
          formData,
          {
            headers: { 'Content-Type': 'multipart/form-data' },
          }
        );

        results.push({
          fileName: file.name,
          status: 'success',
          data: response.data,
        });

        console.log(`Processed ${file.name}:`, response.data);
      } catch (error) {
        console.error(`Error processing ${file.name}:`, error);
        results.push({
          fileName: file.name,
          status: 'error',
          error:
            error.response && error.response.data && error.response.data.message
              ? error.response.data.message
              : error.message,
        });
      }
    }

    setProcessedResults(results);
    setIsProcessing(false);
    setProcessingStatus('Processing complete!');
  };

  // Download results as JSON
  const downloadResults = () => {
    const blob = new Blob([JSON.stringify(results, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "invoice_results.json";
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="min-h-screen flex flex-col">
      <main className="flex-grow container mx-auto px-6 py-12">
        <Header onBack={() => navigate("/")} />

        {/* Upload Area */}
        <UploadArea
          dragOver={dragOver}
          setDragOver={setDragOver}
          onDrop={handleDrop}
          onFileSelect={handleFileSelect}
        />

        {/* File List */}
        {files.length > 0 && (
          <FileList files={files} onClear={clearFiles} />
        )}

        {/* Process Button */}
        {files.length > 0 && !processing && (
          <div className="mt-6 text-center">
            <button
              onClick={processFiles}
              className="px-6 py-3 bg-green-600 text-white font-bold rounded-lg shadow hover:bg-green-700 transition"
            >
              Process Files
            </button>
          </div>
        )}

        {/* Processing Status */}
        {status && <ProcessingStatus status={status} />}

        {/* Results */}
        {results.length > 0 && (
          <ResultsList results={results} onDownload={downloadResults} />
        )}
      </main>

      {/* Static Sections */}
      <Features />
      <ContactUs />
      <Footer />
    </div>
  );
}

