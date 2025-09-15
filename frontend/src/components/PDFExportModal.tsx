import React from 'react';
import './PDFExportModal.css';

interface PDFExportModalProps {
  isOpen: boolean;
  onClose: () => void;
  onExport: () => void;
  exportOptions: {
    anonymize_patient_info: boolean;
    include_original_findings: boolean;
  };
  setExportOptions: (options: any) => void;
  isExporting: boolean;
}

const PDFExportModal: React.FC<PDFExportModalProps> = ({
  isOpen,
  onClose,
  onExport,
  exportOptions,
  setExportOptions,
  isExporting
}) => {
  if (!isOpen) return null;

  const handleBackdropClick = (e: React.MouseEvent) => {
    if (e.target === e.currentTarget && !isExporting) {
      onClose();
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Escape' && !isExporting) {
      onClose();
    }
  };

  return (
    <div 
      className="modal-backdrop" 
      onClick={handleBackdropClick}
      onKeyDown={handleKeyDown}
      tabIndex={-1}
    >
      <div className="modal-content">
        <div className="modal-header">
          <h2>Export PDF Options</h2>
          {!isExporting && (
            <button className="modal-close" onClick={onClose} aria-label="Close">
              ×
            </button>
          )}
        </div>

        <div className="modal-body">
          <p className="modal-description">
            Customize how your patient-friendly report PDF will be generated:
          </p>

          <div className="export-options">
            <div className="option-item">
              <label className="option-label">
                <input
                  type="checkbox"
                  checked={exportOptions.anonymize_patient_info}
                  onChange={(e) => setExportOptions({
                    ...exportOptions,
                    anonymize_patient_info: e.target.checked
                  })}
                  disabled={isExporting}
                />
                <div className="option-content">
                  <span className="option-title">Anonymize patient information</span>
                  <span className="option-description">
                    Replace all patient names, dates of birth, medical record numbers, 
                    and hospital information with "Anonymized" for privacy protection
                  </span>
                </div>
              </label>
            </div>

            <div className="option-item">
              <label className="option-label">
                <input
                  type="checkbox"
                  checked={exportOptions.include_original_findings}
                  onChange={(e) => setExportOptions({
                    ...exportOptions,
                    include_original_findings: e.target.checked
                  })}
                  disabled={isExporting}
                />
                <div className="option-content">
                  <span className="option-title">Include original medical text</span>
                  <span className="option-description">
                    Show the original medical terminology below each patient-friendly 
                    translation for reference or verification by healthcare providers
                  </span>
                </div>
              </label>
            </div>
          </div>

          {(exportOptions.anonymize_patient_info || exportOptions.include_original_findings) && (
            <div className="preview-note">
              <strong>Preview:</strong>
              {exportOptions.anonymize_patient_info && (
                <div className="preview-item">
                  • Patient name will show as: <span className="preview-example">Anonymized</span>
                </div>
              )}
              {exportOptions.include_original_findings && (
                <div className="preview-item">
                  • Medical terms will appear in gray text below translations
                </div>
              )}
            </div>
          )}
        </div>

        <div className="modal-footer">
          <button 
            className="modal-button modal-button-primary"
            onClick={onExport}
            disabled={isExporting}
          >
            {isExporting ? (
              <>
                <span className="spinner-small"></span>
                Generating PDF...
              </>
            ) : (
              'Export PDF'
            )}
          </button>
          <button 
            className="modal-button modal-button-secondary"
            onClick={onClose}
            disabled={isExporting}
          >
            Cancel
          </button>
        </div>
      </div>
    </div>
  );
};

export default PDFExportModal;