import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { getReports, deleteReport, ReportListItem } from '../services/api';
import './Dashboard.css';

const Dashboard: React.FC = () => {
  const [reports, setReports] = useState<ReportListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);

  useEffect(() => {
    loadReports();
  }, []);

  const loadReports = async () => {
    try {
      setLoading(true);
      const data = await getReports();
      setReports(data);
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
          <table className="reports-table">
            <thead>
              <tr>
                <th>Filename</th>
                <th>Patient</th>
                <th>Exam Date</th>
                <th>Uploaded</th>
                <th>Translation Status</th>
                <th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {reports.map((report) => (
                <tr key={report.id} className={deleteConfirm === report.id ? 'deleting' : ''}>
                  <td className="filename-cell">
                    <div className="filename-content">
                      {report.filename}
                    </div>
                  </td>
                  <td>{report.patient_name || 'Unknown'}</td>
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