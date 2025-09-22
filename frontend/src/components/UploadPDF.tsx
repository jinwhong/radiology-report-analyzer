import React, { useState, useCallback } from 'react';
import { useDropzone } from 'react-dropzone';
import { useNavigate } from 'react-router-dom';
import { uploadPDFBatch, BatchUploadResponse, BatchUploadItem } from '../services/api';
import './UploadPDF.css';

const MAX_FILES_PER_BATCH = 10;

const UploadPDF: React.FC = () => {
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [batchResult, setBatchResult] = useState<BatchUploadResponse | null>(null);
  const [pendingCount, setPendingCount] = useState<number>(0);
  const navigate = useNavigate();

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    if (!acceptedFiles.length) return;

    if (acceptedFiles.length > MAX_FILES_PER_BATCH) {
      setError(`You can upload up to ${MAX_FILES_PER_BATCH} PDF files at once.`);
      return;
    }

    setUploading(true);
    setError(null);
    setBatchResult(null);
    setPendingCount(acceptedFiles.length);

    try {
      const response = await uploadPDFBatch(acceptedFiles);
      setBatchResult(response);

      if (acceptedFiles.length === 1) {
        const firstSuccess = response.results.find(
          (item: BatchUploadItem) => item.success && item.report_id
        );
        if (firstSuccess?.report_id) {
          setTimeout(() => {
            navigate(`/report/${firstSuccess.report_id}`);
          }, 2000);
        }
      }
    } catch (err: any) {
      const detail = err.response?.data?.detail ?? err.message ?? 'Upload failed';
      setError(typeof detail === 'string' ? detail : 'Upload failed');
    } finally {
      setUploading(false);
      setPendingCount(0);
    }
  }, [navigate]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf']
    },
    multiple: true,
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
              <p>
                Processing {pendingCount || 'selected'} PDF
                {pendingCount > 1 ? ' files' : pendingCount === 1 ? ' file' : 's'}...
              </p>
            </div>
          ) : (
            <>
              {isDragActive ? (
                <p>Drop the PDF here...</p>
              ) : (
                <>
                  <p><strong>Drag & drop a PDF file here</strong></p>
                  <p>or click to select a file</p>
                  <p className="file-info">
                    Only PDF files are accepted (up to {MAX_FILES_PER_BATCH} per batch)
                  </p>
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

      {batchResult && (
        <div className="batch-result-container">
          <div className={`message ${batchResult.success ? 'success' : batchResult.failure_count ? 'error' : 'success'}`}>
            <strong>{batchResult.message}</strong>
            <p>
              {batchResult.total_files} file{batchResult.total_files !== 1 ? 's' : ''} submitted •
              {' '}Success: {batchResult.success_count} • Failures: {batchResult.failure_count}
            </p>
          </div>

          <ul className="batch-results">
            {batchResult.results.map((item: BatchUploadItem, index: number) => (
              <li
                key={`${item.filename}-${index}`}
                className={`batch-result ${item.success ? 'success' : 'error'}`}
              >
                <div className="batch-result-primary">
                  <span className="batch-result-name">{item.filename}</span>
                  <span className="batch-result-message">{item.message}</span>
                </div>
                <div className="batch-result-secondary">
                  {item.success && item.report_id ? (
                    <button
                      type="button"
                      className="view-report-button"
                      onClick={() => navigate(`/report/${item.report_id}`)}
                    >
                      View report
                    </button>
                  ) : (
                    item.error && <span className="batch-result-error">{item.error}</span>
                  )}
                </div>
              </li>
            ))}
          </ul>
        </div>
      )}

      <div className="upload-info">
        <h3>What happens when you upload?</h3>
        <ul>
          <li>Upload multiple PDF reports at once, each processed independently</li>
          <li>Patient information, exam details, and findings will be parsed</li>
          <li>You'll be able to view each processed PDF alongside the analyzed data</li>
          <li>The system will identify abnormal findings and follow-up requirements</li>
        </ul>
      </div>
    </div>
  );
};

export default UploadPDF;
