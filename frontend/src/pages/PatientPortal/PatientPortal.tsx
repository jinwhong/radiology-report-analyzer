import React, { useCallback, useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  getReports,
  exportPatientFriendlyPDF,
  ReportListItem,
} from '../../services/api';
import './PatientPortal.css';

const PatientPortal: React.FC = () => {
  const [reports, setReports] = useState<ReportListItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [downloading, setDownloading] = useState<string | null>(null);

  const loadReports = useCallback(async () => {
    try {
      setLoading(true);
      const data = await getReports();
      setReports(data);
      setError(null);
    } catch (err: any) {
      const detail = err?.response?.data?.detail || err?.message || 'Failed to load reports';
      setError(detail);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  const translatedReports = useMemo(() => {
    const term = search.trim().toLowerCase();
    return reports
      .filter((report) => report.has_translation)
      .filter((report) => {
        if (!term) {
          return true;
        }
        return [
          report.patient_name,
          report.filename,
          report.exam_date,
        ]
          .filter(Boolean)
          .some((value) => value!.toLowerCase().includes(term));
      })
      .sort((a, b) => {
        const dateA = new Date(a.upload_timestamp).getTime();
        const dateB = new Date(b.upload_timestamp).getTime();
        return dateB - dateA;
      });
  }, [reports, search]);

  const handleDownload = async (reportId: string) => {
    try {
      setDownloading(reportId);
      await exportPatientFriendlyPDF(reportId);
    } catch (err: any) {
      const detail = err?.response?.data?.detail || err?.message || 'Download failed';
      setError(detail);
    } finally {
      setDownloading(null);
    }
  };

  return (
    <div className="patient-portal">
      <header className="patient-portal__header">
        <div>
          <h2>Patient Report Library</h2>
          <p className="patient-portal__subtitle">
            Access translated reports shared by your radiology team.
          </p>
        </div>
        <nav className="patient-portal__nav">
          <Link to="/">Dashboard</Link>
          <Link to="/doctor">Switch to Doctor View</Link>
        </nav>
      </header>

      <section className="patient-portal__controls">
        <div className="patient-portal__search">
          <label htmlFor="patient-portal-search">Search reports</label>
          <input
            id="patient-portal-search"
            type="search"
            placeholder="Search by name, file, or exam date"
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </div>
        <button
          type="button"
          className="patient-portal__refresh"
          onClick={loadReports}
          disabled={loading}
        >
          Refresh
        </button>
      </section>

      {error && <div className="patient-portal__alert patient-portal__alert--error">{error}</div>}

      {loading ? (
        <div className="patient-portal__loading">Loading translated reports...</div>
      ) : translatedReports.length === 0 ? (
        <div className="patient-portal__empty">
          No translated reports yet. Check back after your radiologist completes a translation.
        </div>
      ) : (
        <section className="patient-portal__grid">
          {translatedReports.map((report) => (
            <article key={report.id} className="patient-portal__card">
              <header>
                <h3>{report.patient_name || 'Unnamed patient'}</h3>
                <span className="patient-portal__tag">Ready to download</span>
              </header>
              <dl>
                <div>
                  <dt>Report</dt>
                  <dd>{report.filename}</dd>
                </div>
                <div>
                  <dt>Exam date</dt>
                  <dd>{report.exam_date || 'Not provided'}</dd>
                </div>
                <div>
                  <dt>Uploaded</dt>
                  <dd>{new Date(report.upload_timestamp).toLocaleString()}</dd>
                </div>
              </dl>
              <footer>
                <button
                  type="button"
                  onClick={() => handleDownload(report.id)}
                  disabled={downloading === report.id}
                >
                  {downloading === report.id ? 'Preparing...' : 'Download PDF'}
                </button>
                <Link to={`/translation/${report.id}`}>View online</Link>
              </footer>
            </article>
          ))}
        </section>
      )}
    </div>
  );
};

export default PatientPortal;
