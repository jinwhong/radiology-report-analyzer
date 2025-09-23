import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { getReport, getReportPdfUrl, RadiologyReport, exportPatientFriendlyPDF, getPDFExportInfo, PDFExportResponse, getReportMetadata, ReportMetadataResponse } from '../services/api';
import PDFExportModal from './PDFExportModal';
import ReportEntitiesViewer from './ReportEntitiesViewer';
import './ReportViewer.css';

const ReportViewer: React.FC = () => {
  const { reportId } = useParams<{ reportId: string }>();
  const [report, setReport] = useState<RadiologyReport | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [expandedSections, setExpandedSections] = useState({
    summary: true,
    findings: true,
    impressions: true,
    entities: false,
    raw: false
  });
  const [expandedRegions, setExpandedRegions] = useState<{ [key: string]: boolean }>({});
  const [pdfExportInfo, setPdfExportInfo] = useState<PDFExportResponse | null>(null);
  const [metadata, setMetadata] = useState<ReportMetadataResponse | null>(null);
  const [metadataError, setMetadataError] = useState<string | null>(null);
  const [exportingPDF, setExportingPDF] = useState(false);
  const [showExportModal, setShowExportModal] = useState(false);
  const [exportOptions, setExportOptions] = useState({
    anonymize_patient_info: false,
    include_original_findings: false
  });

  const formatDateTime = (value?: string | Date | null) => {
    if (!value) {
      return 'N/A';
    }

    if (typeof value === 'string') {
      const parsed = new Date(value);
      if (Number.isNaN(parsed.getTime())) {
        return value;
      }
      return parsed.toLocaleString();
    }

    if (Number.isNaN(value.getTime())) {
      return 'N/A';
    }

    return value.toLocaleString();
  };

  useEffect(() => {
    if (reportId) {
      loadReport(reportId);
    }
  }, [reportId]);

  const loadReport = async (id: string) => {
    try {
      setLoading(true);
      setError(null);
      setMetadata(null);
      setMetadataError(null);
      setPdfExportInfo(null);

      const [reportResult, metadataResult, pdfInfoResult] = await Promise.allSettled([
        getReport(id),
        getReportMetadata(id),
        getPDFExportInfo(id),
      ]);

      if (reportResult.status !== 'fulfilled') {
        throw reportResult.reason;
      }

      const data = reportResult.value;
      setReport(data);
      setExpandedRegions({});

      if (data.findings) {
        const regions: { [key: string]: boolean } = {};
        Object.keys(data.findings).forEach((region) => {
          regions[region] = true;
        });
        setExpandedRegions(regions);
      }

      if (metadataResult.status === 'fulfilled') {
        setMetadata(metadataResult.value);
      } else if (metadataResult.status === 'rejected') {
        const reason: any = metadataResult.reason;
        setMetadataError((reason?.response?.data?.detail) ?? (reason?.message) ?? 'Failed to load report metadata');
        setMetadata(null);
      }

      if (pdfInfoResult.status === 'fulfilled') {
        setPdfExportInfo(pdfInfoResult.value);
      } else if (pdfInfoResult.status === 'rejected') {
        console.warn('Failed to load PDF export info:', pdfInfoResult.reason);
        setPdfExportInfo(null);
      }
    } catch (err: any) {
      setError((err?.response?.data?.detail) ?? (err?.message) ?? 'Failed to load report');
    } finally {
      setLoading(false);
    }
  };

  const toggleSection = (section: keyof typeof expandedSections) => {
    setExpandedSections(prev => ({
      ...prev,
      [section]: !prev[section]
    }));
  };

  const toggleRegion = (region: string) => {
    setExpandedRegions(prev => ({
      ...prev,
      [region]: !prev[region]
    }));
  };

  const handleExportPDF = async () => {
    if (!reportId) return;
    
    try {
      setExportingPDF(true);
      await exportPatientFriendlyPDF(reportId, exportOptions);
      setShowExportModal(false);
    } catch (err: any) {
      console.error('Failed to export PDF:', err);
      setError('Failed to export patient-friendly PDF');
    } finally {
      setExportingPDF(false);
    }
  };

  const renderFindings = () => {
    if (!report?.findings) return null;

    return Object.entries(report.findings).map(([region, findings]) => (
      <div key={region} className="findings-section">
        <div 
          className="region-header collapsible-header"
          onClick={() => toggleRegion(region)}
        >
          <h3 className="region-title">
            <span className={`chevron ${expandedRegions[region] ? 'expanded' : ''}`}>▶</span>
            {region.toUpperCase()}
          </h3>
          <span className="finding-count">{findings.length} findings</span>
        </div>
        {expandedRegions[region] && (
          <div className="region-content">
            {(() => {
              // Group findings by sub_region (only for findings that have sub_region)
              const groupedFindings: { [key: string]: typeof findings } = {};
              const ungroupedFindings: typeof findings = [];
              
              findings.forEach(finding => {
                if (finding.sub_region) {
                  if (!groupedFindings[finding.sub_region]) {
                    groupedFindings[finding.sub_region] = [];
                  }
                  groupedFindings[finding.sub_region].push(finding);
                } else {
                  ungroupedFindings.push(finding);
                }
              });

              return (
                <>
                  {/* Render sub-region grouped findings */}
                  {Object.entries(groupedFindings).map(([subRegion, subFindings]) => (
                    <div key={subRegion} className="sub-region-section">
                      <div className="sub-region-header">
                        <h4 className="sub-region-title">{subRegion}</h4>
                        <span className="sub-finding-count">{subFindings.length} finding{subFindings.length !== 1 ? 's' : ''}</span>
                      </div>
                      <div className="sub-region-findings">
                        {subFindings.map((finding, index) => (
                          <div key={index} className="finding-card">
                            <div className="finding-content">
                              <p className="finding-description">{finding.description}</p>
                              <div className="finding-meta">
                                    {finding.measurements && finding.measurements.length > 0 && (
                                  <div className="measurements">
                                    <strong>Measurements:</strong> {finding.measurements.join(', ')}
                                  </div>
                                )}
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                  
                  {/* Render ungrouped findings directly without sub-region grouping */}
                  {ungroupedFindings.map((finding, index) => (
                    <div key={`ungrouped-${index}`} className="finding-card">
                      <div className="finding-content">
                        <p className="finding-description">{finding.description}</p>
                        <div className="finding-meta">
                          {finding.measurements && finding.measurements.length > 0 && (
                            <div className="measurements">
                              <strong>Measurements:</strong> {finding.measurements.join(', ')}
                            </div>
                          )}
                        </div>
                      </div>
                    </div>
                  ))}
                </>
              );
            })()}
          </div>
        )}
      </div>
    ));
  };

  const renderImpression = () => {
    // Handle both 'impression' and 'impressions' fields
    const impressions = report?.impression || report?.impressions || [];
    
    if (!impressions.length) {
      return (
        <div className="impression-section">
          <p className="no-impressions">No impression data available in this report.</p>
        </div>
      );
    }

    return (
      <div className="impression-section">
        {impressions.map((item, index) => (
          <div 
            key={item.number || index} 
            className="impression-item"
          >
            <div className="impression-number">{item.number || index + 1}</div>
            <div className="impression-content">
              <p>{item.text}</p>
            </div>
          </div>
        ))}
      </div>
    );
  };

  if (loading) {
    return (
      <div className="report-viewer-container">
        <div className="loading">Loading report...</div>
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="report-viewer-container">
        <div className="error">
          <h3>Error Loading Report</h3>
          <p>{error || 'Report not found'}</p>
          <Link to="/" className="back-button">← Back to Dashboard</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="report-viewer-container">
      <div className="report-header">
        <Link to="/" className="back-button">← Back to Dashboard</Link>
        <h2>{report._metadata.original_filename || report._metadata.source_file}</h2>
      </div>

      <div className="patient-info-bar">
        <div className="patient-details">
          <span><strong>Patient:</strong> {report.patient.name || 'Unknown'}</span>
          <span><strong>ID:</strong> {report.patient.id || 'N/A'}</span>
          <span><strong>DOB:</strong> {report.patient.dob || 'N/A'}</span>
          <span><strong>Exam:</strong> {report.exam.description || 'N/A'}</span>
          <span><strong>Date:</strong> {report.exam.date || 'N/A'}</span>
        </div>
      </div>

      {metadataError && (
        <div className="metadata-error">{metadataError}</div>
      )}
      {metadata && (
        <div className="metadata-panel">
          <div className="metadata-header">
            <h3>Report Metadata</h3>
            <div className="metadata-tags">
              {metadata.has_translation && <span className="metadata-tag success">Translated</span>}
              {metadata.has_analysis && <span className="metadata-tag info">Analysis</span>}
              {metadata.has_entities && <span className="metadata-tag info">Entities</span>}
              {!metadata.has_translation && !metadata.has_analysis && !metadata.has_entities && (
                <span className="metadata-tag muted">No Enhancements</span>
              )}
            </div>
          </div>
          <div className="metadata-grid">
            <div className="metadata-item">
              <span className="metadata-label">Report ID</span>
              <span className="metadata-value">{metadata.id}</span>
            </div>
            <div className="metadata-item">
              <span className="metadata-label">Uploaded</span>
              <span className="metadata-value">{formatDateTime(metadata.upload_timestamp)}</span>
            </div>
            <div className="metadata-item">
              <span className="metadata-label">Original Filename</span>
              <span className="metadata-value">{metadata.metadata.original_filename ?? metadata.filename}</span>
            </div>
            {metadata.metadata.processing_version && (
              <div className="metadata-item">
                <span className="metadata-label">Processing Version</span>
                <span className="metadata-value">{metadata.metadata.processing_version}</span>
              </div>
            )}
            {metadata.metadata.source_file && (
              <div className="metadata-item">
                <span className="metadata-label">Source File</span>
                <span className="metadata-value">{metadata.metadata.source_file}</span>
              </div>
            )}
            {metadata.metadata.entities_extracted_at && (
              <div className="metadata-item">
                <span className="metadata-label">Entities Extracted</span>
                <span className="metadata-value">{formatDateTime(metadata.metadata.entities_extracted_at)}</span>
              </div>
            )}
            {metadata.metadata.translation_timestamp && (
              <div className="metadata-item">
                <span className="metadata-label">Translated At</span>
                <span className="metadata-value">{formatDateTime(metadata.metadata.translation_timestamp)}</span>
              </div>
            )}
            {metadata.metadata.llm_provider_used && (
              <div className="metadata-item">
                <span className="metadata-label">LLM Provider</span>
                <span className="metadata-value">{metadata.metadata.llm_provider_used}</span>
              </div>
            )}
          </div>
        </div>
      )}

      <div className="multi-panel-content">
        <div className="pdf-panel">
          {reportId && (
            <>
              <iframe
                src={getReportPdfUrl(reportId)}
                className="pdf-viewer"
                title="PDF Report"
              />
              <p className="pdf-fallback">
                Can't see the PDF? <a href={getReportPdfUrl(reportId)} target="_blank" rel="noopener noreferrer">Open in new tab</a>
              </p>
            </>
          )}
        </div>

        <div className="content-panel">
          <div className="report-actions">
            <Link to={`/translation/${reportId}`} className="translation-link">
              View Patient-Friendly Translation →
            </Link>
            <Link to={`/ner/${reportId}`} className="ner-link">
              View Named Entities →
            </Link>
            <button 
              onClick={() => setShowExportModal(true)}
              disabled={exportingPDF}
              className="export-pdf-button"
              title={pdfExportInfo ? `Export as: ${pdfExportInfo.filename}` : 'Export patient-friendly PDF'}
            >
              📄 Export Patient PDF
              {pdfExportInfo && (
                <span className="export-info">
                  {pdfExportInfo.has_translations ? '✓ With translations' : '⚠ No translations'}
                </span>
              )}
            </button>
          </div>
          
          <div className="content-scroll">
            {/* Summary Section */}
            <section className="content-section collapsible-section">
              <div 
                className="section-header collapsible-header"
                onClick={() => toggleSection('summary')}
              >
                <h2>
                  <span className={`chevron ${expandedSections.summary ? 'expanded' : ''}`}>▶</span>
                  Summary
                </h2>
              </div>
              {expandedSections.summary && (
                <div className="section-content">
                <div className="summary-cards">
                  <div className="summary-card">
                    <h3>Overview</h3>
                    <div className="stat-grid">
                      <div className="stat">
                        <span className="stat-label">Total Findings:</span>
                        <span className="stat-value">{report.summary.total_findings}</span>
                      </div>
                      <div className="stat">
                        <span className="stat-label">Regions Examined:</span>
                        <span className="stat-value">{report.summary.regions_examined?.length || Object.keys(report.findings || {}).length}</span>
                      </div>
                    </div>
                  </div>

                  <div className="summary-card">
                    <h3>Regions Examined</h3>
                    <div className="regions-list">
                      {(report.summary.regions_examined || Object.keys(report.findings || {})).map((region) => (
                        <span key={region} className="region-tag">{region}</span>
                      ))}
                    </div>
                  </div>
                </div>
                </div>
              )}
            </section>

            {/* Findings Section */}
            <section className="content-section collapsible-section">
              <div 
                className="section-header collapsible-header"
                onClick={() => toggleSection('findings')}
              >
                <h2>
                  <span className={`chevron ${expandedSections.findings ? 'expanded' : ''}`}>▶</span>
                  Detailed Findings
                </h2>
              </div>
              {expandedSections.findings && (
                <div className="section-content">
                  {renderFindings()}
                </div>
              )}
            </section>

            {/* Impressions Section */}
            <section className="content-section collapsible-section">
              <div 
                className="section-header collapsible-header"
                onClick={() => toggleSection('impressions')}
              >
                <h2>
                  <span className={`chevron ${expandedSections.impressions ? 'expanded' : ''}`}>▶</span>
                  Impressions
                </h2>
              </div>
              {expandedSections.impressions && (
                <div className="section-content">
                  {renderImpression()}
                </div>
              )}
            </section>

            {/* Linked Entities Section */}
            <section className="content-section collapsible-section">
              <div 
                className="section-header collapsible-header"
                onClick={() => toggleSection('entities')}
              >
                <h2>
                  <span className={`chevron ${expandedSections.entities ? 'expanded' : ''}`}>▶</span>
                  Linked Entities
                </h2>
              </div>
              {expandedSections.entities && reportId && (
                <div className="section-content">
                  <ReportEntitiesViewer reportId={reportId} />
                </div>
              )}
            </section>

            {/* Raw Data Section */}
            <section className="content-section collapsible-section">
              <div 
                className="section-header collapsible-header"
                onClick={() => toggleSection('raw')}
              >
                <h2>
                  <span className={`chevron ${expandedSections.raw ? 'expanded' : ''}`}>▶</span>
                  Raw Data
                </h2>
              </div>
              {expandedSections.raw && (
                <div className="section-content">
                  <div className="raw-data-container">
                    <pre className="json-display">
                      {JSON.stringify(report, null, 2)}
                    </pre>
                  </div>
                </div>
              )}
            </section>
          </div>
        </div>
      </div>
      
      <PDFExportModal
        isOpen={showExportModal}
        onClose={() => setShowExportModal(false)}
        onExport={handleExportPDF}
        exportOptions={exportOptions}
        setExportOptions={setExportOptions}
        isExporting={exportingPDF}
      />
    </div>
  );
};

export default ReportViewer;