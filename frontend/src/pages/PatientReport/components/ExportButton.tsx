import React, { useState } from 'react';
import { exportPatientFriendlyPDF } from '../../../services/api';

interface ExportButtonProps {
  reportId: string;
}

const ExportButton: React.FC<ExportButtonProps> = ({ reportId }) => {
  const [isExporting, setIsExporting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const handleExport = async () => {
    try {
      setIsExporting(true);
      setError(null);
      await exportPatientFriendlyPDF(reportId);
    } catch (err: any) {
      const message = err?.response?.data?.detail || err?.message || 'Export failed';
      setError(message);
      // Clear error after 5 seconds
      setTimeout(() => setError(null), 5000);
    } finally {
      setIsExporting(false);
    }
  };

  return (
    <div className="export-button-container">
      <button
        className="export-button"
        onClick={handleExport}
        disabled={isExporting}
        aria-busy={isExporting}
      >
        {isExporting ? (
          <>
            <span className="export-button__spinner" />
            Preparing PDF...
          </>
        ) : (
          <>
            <span className="export-button__icon">↓</span>
            Download PDF
          </>
        )}
      </button>
      {error && (
        <div className="export-button__error" role="alert">
          {error}
        </div>
      )}
    </div>
  );
};

export default ExportButton;
