import React from 'react';
import { useNavigate } from 'react-router-dom';
import Header from "../components/Header";
import UploadArea from "../components/UploadArea";
import FileList from "../components/FileList";
import ProcessingStatus from "../components/ProcessingStatus";
import ResultsList from "../components/ResultsList";
import ProcessButton from "../components/ProcessButton";
import DownloadButton from "../components/DownloadButton";
import Features from "../components/Features";
import ContactUs from "../components/ContactUs";
import Footer from "../components/Footer";
import { useFileUpload } from "../hooks/useFileUpload";

export default function UploadPage() {
  const navigate = useNavigate();
  const {
    files,
    dragOver,
    processing,
    status,
    results,
    setDragOver,
    handleFileSelect,
    handleDrop,
    clearFiles,
    processFiles
  } = useFileUpload();

  return (
    <div className="min-h-screen flex flex-col">
      <main className="flex-grow container mx-auto px-6 py-12">
        <Header onBack={() => navigate("/")} />

        <UploadArea
          dragOver={dragOver}
          setDragOver={setDragOver}
          onDrop={handleDrop}
          onFileSelect={handleFileSelect}
        />

        {files.length > 0 && (
          <FileList files={files} onClear={clearFiles} />
        )}

        <ProcessButton 
          files={files} 
          processing={processing} 
          onProcess={processFiles} 
        />

        {status && <ProcessingStatus status={status} />}

        {results.length > 0 && (
          <>
            <ResultsList results={results} />
            <div className="mt-4 text-center">
              <DownloadButton results={results} />
            </div>
          </>
        )}
      </main>

      <Features />
      <ContactUs />
      <Footer />
    </div>
  );
}