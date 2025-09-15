import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { useNavigate } from 'react-router-dom';
import { uploadPDF } from '../services/api';
import './UploadPDF.css';

const UploadPDF: React.FC = () => {
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const navigate = useNavigate();

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    const file = acceptedFiles[0];
    if (!file) return;

    setUploading(true);
    setError(null);
    setSuccess(null);

    try {
      const response = await uploadPDF(file);
      if (response.success) {
        setSuccess(`Successfully processed: ${response.filename}`);
        // Navigate to the report after a short delay
        setTimeout(() => {
          if (response.report_id) {
            navigate(`/report/${response.report_id}`);
          }
        }, 2000);
      } else {
        setError(response.message || 'Upload failed');
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Upload failed');
    } finally {
      setUploading(false);
    }
  }, [navigate]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf']
    },
    multiple: false,
    disabled: uploading
  });

  return (
    <div className="upload-container">
      <div className="upload-header">
        <button 
          className="back-button" 
          onClick={() => navigate('/')}
        >
          ← Back to Dashboard
        </button>
        <h2>Upload PDF Report</h2>
      </div>

      <div 
        {...getRootProps()} 
        className={`dropzone ${isDragActive ? 'active' : ''} ${uploading ? 'disabled' : ''}`}
      >
        <input {...getInputProps()} />
        
        <div className="dropzone-content">
          <div className="upload-icon">📄</div>
          
          {uploading ? (
            <div className="uploading">
              <div className="spinner"></div>
              <p>Processing PDF...</p>
            </div>
          ) : (
            <>
              {isDragActive ? (
                <p>Drop the PDF here...</p>
              ) : (
                <>
                  <p><strong>Drag & drop a PDF file here</strong></p>
                  <p>or click to select a file</p>
                  <p className="file-info">Only PDF files are accepted</p>
                </>
              )}
            </>
          )}
        </div>
      </div>

      {error && (
        <div className="message error">
          <strong>Error:</strong> {error}
        </div>
      )}

      {success && (
        <div className="message success">
          <strong>Success:</strong> {success}
          <p>Redirecting to report view...</p>
        </div>
      )}

      <div className="upload-info">
        <h3>What happens when you upload?</h3>
        <ul>
          <li>Your PDF will be processed to extract structured medical data</li>
          <li>Patient information, exam details, and findings will be parsed</li>
          <li>You'll be able to view the original PDF alongside the analyzed data</li>
          <li>The system will identify abnormal findings and follow-up requirements</li>
        </ul>
      </div>
    </div>
  );
};

export default UploadPDF;