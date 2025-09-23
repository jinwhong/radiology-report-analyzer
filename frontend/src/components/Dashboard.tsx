import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { getReports, deleteReport, ReportListItem, translateReport } from '../services/api';
import './Dashboard.css';

const Dashboard: React.FC = () => {
  const [reports, setReports] = useState<ReportListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);
  const [selectedReports, setSelectedReports] = useState<string[]>([]);
  const [batchStatus, setBatchStatus] = useState({
    active: false,
    running: false,
    total: 0,
    completed: 0,
    failed: 0,
    current: [] as string[],
    errors: [] as { id: string; message: string }[],
  });

  useEffect(() => {
    loadReports();
  }, []);

  const loadReports = async () => {
    try {
      setLoading(true);
      const data = await getReports();
      setReports(data);
      setSelectedReports((prev) => prev.filter((id) => data.some((report) => report.id === id)));
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load reports');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (reportId: string) => {
    try {
      await deleteReport(reportId);
      setReports(reports.filter(r => r.id !== reportId));
      setDeleteConfirm(null);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to delete report');
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString();
  };

  const toggleReportSelection = (reportId: string) => {
    setSelectedReports((prev) =>
      prev.includes(reportId)
        ? prev.filter((id) => id !== reportId)
        : [...prev, reportId]
    );
  };

  const toggleSelectAll = () => {
    if (selectedReports.length === reports.length) {
      setSelectedReports([]);
    } else {
      setSelectedReports(reports.map((report) => report.id));
    }
  };

  const handleBatchTranslate = async () => {
    if (batchStatus.running || selectedReports.length === 0) {
      return;
    }

    const reportIds = [...selectedReports];
    setBatchStatus({
      active: true,
      running: true,
      total: reportIds.length,
      completed: 0,
      failed: 0,
      current: [],
      errors: [],
    });

    const translatePromises = reportIds.map(async (reportId) => {
      setBatchStatus((prev) => (
        prev.current.includes(reportId)
          ? prev
          : { ...prev, current: [...prev.current, reportId] }
      ));

      let success = true;
      let errorMessage: string | null = null;

      try {
        await translateReport(reportId);
      } catch (err: any) {
        success = false;
        errorMessage = err?.response?.data?.detail || err?.message || 'Translation failed';
      } finally {
        setBatchStatus((prev) => {
          const nextCurrent = prev.current.filter((id) => id !== reportId);
          const baseState = {
            ...prev,
            current: nextCurrent,
            completed: prev.completed + (success ? 1 : 0),
            failed: prev.failed + (success ? 0 : 1),
          };

          if (success) {
            return baseState;
          }

          return {
            ...baseState,
            errors: [...prev.errors, { id: reportId, message: errorMessage ?? 'Translation failed' }],
          };
        });
      }
    });

    await Promise.all(translatePromises);

    setBatchStatus((prev) => ({
      ...prev,
      running: false,
      current: [],
    }));

    await loadReports();
    setSelectedReports([]);
  };

  const clearSelection = () => {
    setSelectedReports([]);
  };

  if (loading) {
    return (
      <div className="dashboard-container">
        <div className="loading">Loading reports...</div>
      </div>
    );
  }

  return (
    <div className="dashboard-container">
      <div className="dashboard-header">
        <h2>Report Dashboard</h2>
        <div className="header-actions">
          <div className="selection-status">
            {selectedReports.length > 0 && (
              <span>{selectedReports.length} selected</span>
            )}
          </div>
          <button
            type="button"
            className="translate-selected-button"
            onClick={handleBatchTranslate}
            disabled={selectedReports.length === 0 || batchStatus.running}
          >
            {batchStatus.running ? 'Translating...' : 'Translate Selected'}
          </button>
          {selectedReports.length > 0 && (
            <button
              type="button"
              className="clear-selection-button"
              onClick={clearSelection}
              disabled={batchStatus.running}
            >
              Clear Selection
            </button>
          )}
          <Link to="/entities" className="entities-button">
            🧠 Entity Database
          </Link>
          <Link to="/upload" className="upload-button">
            + Upload New Report
          </Link>
        </div>
      </div>

      {error && (
        <div className="error-message">
          <strong>Error:</strong> {error}
          <button onClick={() => setError(null)}>×</button>
        </div>
      )}

      {reports.length === 0 ? (
        <div className="empty-state">
          <div className="empty-icon">📄</div>
          <h3>No reports uploaded yet</h3>
          <p>Upload your first PDF report to get started</p>
          <Link to="/upload" className="upload-button">
            Upload PDF Report
          </Link>
        </div>
      ) : (
        <div className="reports-table-container">
          {batchStatus.active && (
            <div className={`batch-status ${batchStatus.running ? 'running' : 'completed'}`}>
              <div className="batch-status-summary">
                <strong>Batch Translation:</strong>
                <span>
                  {batchStatus.completed} / {batchStatus.total} completed
                </span>
                {batchStatus.failed > 0 && (
                  <span className="batch-failed">{batchStatus.failed} failed</span>
                )}
                {batchStatus.running && batchStatus.current.length > 0 && (
                  <span className="batch-current">
                    Processing {batchStatus.current.length} report{batchStatus.current.length !== 1 ? 's' : ''}
                  </span>
                )}
              </div>
              {batchStatus.errors.length > 0 && (
                <ul className="batch-errors">
                  {batchStatus.errors.map((error) => (
                    <li key={error.id}>
                      <strong>{error.id}:</strong> {error.message}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}

          <table className="reports-table">
            <thead>
              <tr>
                <th className="select-column">
                  <input
                    type="checkbox"
                    onChange={toggleSelectAll}
                    checked={reports.length > 0 && selectedReports.length === reports.length}
                    aria-label="Select all reports"
                    disabled={batchStatus.running}
                  />
                </th>
                <th>Filename</th>
                <th>Patient</th>
                <th>DOB</th>
                <th>Gender</th>
                <th>Exam Date</th>
                <th>Uploaded</th>
                <th>Translation Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {reports.map((report) => (
                <tr key={report.id} className={deleteConfirm === report.id ? 'deleting' : ''}>
                  <td className="select-column">
                    <input
                      type="checkbox"
                      checked={selectedReports.includes(report.id)}
                      onChange={() => toggleReportSelection(report.id)}
                      aria-label={`Select report ${report.filename}`}
                      disabled={batchStatus.running}
                    />
                  </td>
                  <td className="filename-cell">
                    <div className="filename-content">
                      {report.filename}
                    </div>
                  </td>
                  <td>{report.patient_name || 'Unknown'}</td>
                  <td>{report.patient_dob || 'N/A'}</td>
                  <td>{report.patient_gender || 'N/A'}</td>
                  <td>{report.exam_date || 'N/A'}</td>
                  <td>{formatDate(report.upload_timestamp)}</td>
                  <td>
                    <div className="status-badges">
                      {report.has_translation && (
                        <span className="status-badge translated">Translated</span>
                      )}
                      {report.has_analysis && (
                        <span className="status-badge analyzed">Analyzed</span>
                      )}
                      {report.has_entities && (
                        <span className="status-badge entities">Entities</span>
                      )}
                      {!report.has_translation && !report.has_analysis && !report.has_entities && (
                        <span className="status-badge not-translated">Not Translated</span>
                      )}
                    </div>
                  </td>
                  <td>
                    <div className="table-actions">
                      <Link 
                        to={`/report/${report.id}`} 
                        className="view-button"
                        title="View Report"
                      >
                        👁️
                      </Link>
                      <button 
                        className="delete-button"
                        onClick={() => setDeleteConfirm(report.id)}
                        title="Delete Report"
                      >
                        🗑️
                      </button>
                    </div>
                    {deleteConfirm === report.id && (
                      <div className="delete-confirm-inline">
                        <div className="confirm-message">Delete this report?</div>
                        <div className="confirm-buttons">
                          <button 
                            className="confirm-delete"
                            onClick={() => handleDelete(report.id)}
                          >
                            Yes
                          </button>
                          <button 
                            className="cancel-delete"
                            onClick={() => setDeleteConfirm(null)}
                          >
                            Cancel
                          </button>
                        </div>
                      </div>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
};

export default Dashboard;
