import React, { useCallback, useEffect, useMemo, useRef, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Link } from 'react-router-dom';
import {
  uploadPDFBatch,
  translateReport,
  BatchUploadItem,
  BatchUploadResponse,
} from '../../services/api';
import './DoctorPortal.css';

type JobStatus =
  | 'uploading'
  | 'uploaded'
  | 'translating'
  | 'completed'
  | 'failed';

interface FileJob {
  id: string;
  fileName: string;
  status: JobStatus;
  message: string;
  reportId?: string;
  provider?: string;
  error?: string;
}

interface SummaryMetrics {
  total: number;
  translated: number;
  failed: number;
  inProgress: number;
}

const MAX_FILES_PER_BATCH = 10;
const HISTORY_LIMIT = 50;
const STORAGE_KEY = 'doctor-portal-state-v1';
const UPLOAD_INTERRUPTED_MESSAGE = 'Upload interrupted. Please re-upload.';

const DoctorPortal: React.FC = () => {
  const [jobs, setJobs] = useState<FileJob[]>(() => {
    if (typeof window === 'undefined') {
      return [];
    }

    try {
      const raw = window.localStorage.getItem(STORAGE_KEY);
      if (!raw) {
        return [];
      }

      const parsed = JSON.parse(raw);
      if (!parsed || !Array.isArray(parsed.jobs)) {
        return [];
      }

      return (parsed.jobs as FileJob[])
        .slice(0, HISTORY_LIMIT)
        .map((job) => {
          if (!job || typeof job !== 'object') {
            return null;
          }

          const normalizedJob = {
            ...job,
          } as FileJob;

          if (normalizedJob.status === 'uploading') {
            return {
              ...normalizedJob,
              status: 'failed',
              message: UPLOAD_INTERRUPTED_MESSAGE,
              error: UPLOAD_INTERRUPTED_MESSAGE,
            };
          }

          return normalizedJob;
        })
        .filter((job): job is FileJob => job !== null);
    } catch (error) {
      console.warn('Failed to load doctor portal state from storage', error);
      return [];
    }
  });

  const [uploading, setUploading] = useState(false);
  const [pageError, setPageError] = useState<string | null>(null);
  const resumedJobsRef = useRef<Set<string>>(new Set());

  const updateJob = useCallback((jobId: string, patch: Partial<FileJob>) => {
    setJobs((prev) => prev.map((job) => (job.id === jobId ? { ...job, ...patch } : job)));
  }, []);

  const runTranslation = useCallback(
    async (
      jobId: string,
      reportId: string,
      options: { force?: boolean; resume?: boolean } = {}
    ) => {
      resumedJobsRef.current.add(jobId);

      const { force = false, resume = false } = options;

      updateJob(jobId, {
        status: 'translating',
        message: resume
          ? 'Resuming translation...'
          : force
          ? 'Retrying translation...'
          : 'Running translation...',
        error: undefined,
      });

      try {
        const translation = await translateReport(reportId, undefined, force);

        if (translation.success) {
          updateJob(jobId, {
            status: 'completed',
            message: translation.from_cache
              ? 'Translation ready from cache'
              : 'Translation completed',
            provider: translation.provider_used,
          });
          return true;
        }

        const detail = translation.error_message || 'Translation failed';
        updateJob(jobId, {
          status: 'failed',
          message: detail,
          error: detail,
          provider: undefined,
        });
        return false;
      } catch (error: any) {
        const detail =
          error?.response?.data?.detail || error?.message || 'Translation failed';
        updateJob(jobId, {
          status: 'failed',
          message: detail,
          error: detail,
          provider: undefined,
        });
        return false;
      } finally {
        resumedJobsRef.current.delete(jobId);
      }
    },
    [updateJob]
  );

  const handleBatchTranslation = useCallback(
    async (batch: BatchUploadResponse, jobIds: string[]) => {
      await Promise.all(
        batch.results.map(async (result: BatchUploadItem, index: number) => {
          const jobId = jobIds[index];

          if (!jobId) {
            return;
          }

          if (!result.success || !result.report_id) {
            const detail = result.error || result.message || 'Upload failed';
            updateJob(jobId, {
              status: 'failed',
              message: detail,
              error: detail,
              provider: undefined,
            });
            return;
          }

          await runTranslation(jobId, result.report_id);
        })
      );
    },
    [runTranslation, updateJob]
  );

  const onDrop = useCallback(
    async (acceptedFiles: File[]) => {
      if (!acceptedFiles.length) {
        return;
      }

      if (acceptedFiles.length > MAX_FILES_PER_BATCH) {
        setPageError(`You can upload up to ${MAX_FILES_PER_BATCH} PDF files at once.`);
        return;
      }

      setUploading(true);
      setPageError(null);

      const jobIds: string[] = [];
      const now = Date.now();

      const newJobs = acceptedFiles.map((file, index) => {
        const id = `${now}-${index}-${file.name}`;
        jobIds.push(id);
        return {
          id,
          fileName: file.name,
          status: 'uploading' as JobStatus,
          message: 'Uploading...',
        };
      });

      setJobs((prev) => {
        const combined = [...newJobs, ...prev];
        return combined.slice(0, HISTORY_LIMIT);
      });

      try {
        const batch = await uploadPDFBatch(acceptedFiles);

        batch.results.forEach((result, index) => {
          const jobId = jobIds[index];
          if (!jobId) {
            return;
          }

          if (result.success) {
            updateJob(jobId, {
              status: 'uploaded',
              message: 'Upload complete',
              reportId: result.report_id,
            });
          } else {
            const detail = result.error || result.message || 'Upload failed';
            updateJob(jobId, {
              status: 'failed',
              message: detail,
              error: detail,
              provider: undefined,
            });
          }
        });

        await handleBatchTranslation(batch, jobIds);
      } catch (error: any) {
        const detail =
          error?.response?.data?.detail || error?.message || 'Upload failed';
        setPageError(typeof detail === 'string' ? detail : 'Upload failed');

        jobIds.forEach((jobId) => {
          updateJob(jobId, {
            status: 'failed',
            message: typeof detail === 'string' ? detail : 'Upload failed',
            error: typeof detail === 'string' ? detail : undefined,
            provider: undefined,
          });
        });
      } finally {
        setUploading(false);
      }
    },
    [handleBatchTranslation, updateJob]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'application/pdf': ['.pdf'],
    },
    multiple: true,
    disabled: uploading,
  });

  useEffect(() => {
    if (typeof window === 'undefined') {
      return;
    }

    try {
      const payload = JSON.stringify({
        jobs: jobs.slice(0, HISTORY_LIMIT),
      });
      window.localStorage.setItem(STORAGE_KEY, payload);
    } catch (error) {
      console.warn('Failed to persist doctor portal state', error);
    }
  }, [jobs]);

  useEffect(() => {
    if (!jobs.length) {
      return;
    }

    const resumableJobs = jobs.filter(
      (job) =>
        (job.status === 'uploaded' || job.status === 'translating') &&
        job.reportId &&
        !resumedJobsRef.current.has(job.id)
    );

    resumableJobs.forEach((job) => {
      resumedJobsRef.current.add(job.id);
      runTranslation(job.id, job.reportId!, {
        resume: job.status === 'translating',
      });
    });
  }, [jobs, runTranslation]);

  const summary = useMemo<SummaryMetrics | null>(() => {
    if (!jobs.length) {
      return null;
    }

    const translated = jobs.filter((job) => job.status === 'completed').length;
    const failed = jobs.filter((job) => job.status === 'failed').length;
    const inProgress = jobs.length - translated - failed;

    return {
      total: jobs.length,
      translated,
      failed,
      inProgress,
    };
  }, [jobs]);

  return (
    <div className="doctor-portal">
      <header className="doctor-portal__header">
        <div>
          <h2>Doctor Translation Workspace</h2>
          <p className="doctor-portal__subtitle">
            Upload radiology PDFs and automatically translate them for patients.
          </p>
        </div>
        <nav className="doctor-portal__nav">
          <Link to="/">Dashboard</Link>
          <Link to="/patient">Switch to Patient View</Link>
        </nav>
      </header>

      <section
        {...getRootProps()}
        className={`doctor-portal__dropzone ${isDragActive ? 'doctor-portal__dropzone--active' : ''} ${
          uploading ? 'doctor-portal__dropzone--disabled' : ''
        }`}
      >
        <input {...getInputProps()} />
        <div className="doctor-portal__dropzone-content">
          <div className="doctor-portal__icon" aria-hidden>
            UP
          </div>
          {uploading ? (
            <>
              <h3>Processing files...</h3>
              <p>Please wait while we upload and translate your reports.</p>
            </>
          ) : isDragActive ? (
            <>
              <h3>Drop the PDFs to upload</h3>
              <p>We will start translation as soon as the upload finishes.</p>
            </>
          ) : (
            <>
              <h3>Drag and drop PDF reports here</h3>
              <p>or click to choose files from your device (max {MAX_FILES_PER_BATCH} per batch).</p>
            </>
          )}
        </div>
      </section>

      {pageError && <div className="doctor-portal__alert doctor-portal__alert--error">{pageError}</div>}

      {summary && (
        <div className="doctor-portal__summary">
          <span>{summary.translated} translated</span>
          <span>{summary.inProgress} in progress</span>
          <span>{summary.failed} failed</span>
          <span>{summary.total} total files</span>
        </div>
      )}

      <section className="doctor-portal__jobs">
        {jobs.length === 0 ? (
          <div className="doctor-portal__empty">
            Upload PDFs to see progress for each translation request.
          </div>
        ) : (
          jobs.map((job) => (
            <article key={job.id} className={`doctor-portal__job doctor-portal__job--${job.status}`}>
              <div>
                <h4>{job.fileName}</h4>
                <p>{job.message}</p>
                {job.provider && (
                  <p className="doctor-portal__job-provider">Provider: {job.provider}</p>
                )}
                {job.error && (
                  <p className="doctor-portal__job-error">{job.error}</p>
                )}
              </div>
              <div className="doctor-portal__job-actions">
                {job.reportId && (
                  <>
                    <Link to={`/report/${job.reportId}`} className="doctor-portal__job-link">
                      View Report
                    </Link>
                    <Link to={`/translation/${job.reportId}`} className="doctor-portal__job-link">
                      View Translation
                    </Link>
                  </>
                )}
                {job.status === 'failed' && job.reportId && (
                  <button
                    type="button"
                    className="doctor-portal__retry"
                    onClick={() => {
                      void runTranslation(job.id, job.reportId!, { force: true });
                    }}
                  >
                    Retry Translation
                  </button>
                )}
              </div>
            </article>
          ))
        )}
      </section>
    </div>
  );
};

export default DoctorPortal;
