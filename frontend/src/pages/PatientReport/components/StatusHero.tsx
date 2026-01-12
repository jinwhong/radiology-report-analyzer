import React from 'react';
import { SanctuaryStatus } from '../PatientReport';

interface StatusHeroProps {
  status: SanctuaryStatus;
  patientName?: string;
  examDate?: string;
  examType?: string;
}

const StatusHero: React.FC<StatusHeroProps> = ({
  status,
  patientName,
  examDate,
  examType,
}) => {
  // Determine status display
  const getStatusDisplay = () => {
    switch (status.overall) {
      case 'all-clear':
        return {
          icon: '✓',
          label: 'All Clear',
          className: 'status-hero__badge--clear',
        };
      case 'items-to-discuss':
        return {
          icon: '○',
          label: 'Items to Discuss',
          className: 'status-hero__badge--attention',
        };
      case 'follow-up-needed':
        return {
          icon: '!',
          label: 'Follow-Up Needed',
          className: 'status-hero__badge--priority',
        };
      default:
        return {
          icon: '○',
          label: 'Results Ready',
          className: 'status-hero__badge--attention',
        };
    }
  };

  const statusDisplay = getStatusDisplay();

  // Format date for display
  const formatDate = (dateStr?: string) => {
    if (!dateStr) return null;
    try {
      const date = new Date(dateStr);
      return date.toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'long',
        day: 'numeric',
      });
    } catch {
      return dateStr;
    }
  };

  return (
    <section className="status-hero">
      <div className="status-hero__content">
        {/* Personalized greeting */}
        <p className="status-hero__greeting">{status.greeting}</p>

        {/* Large status badge - answers "Am I okay?" */}
        <div className={`status-hero__badge ${statusDisplay.className}`}>
          <span className="status-hero__badge-icon">{statusDisplay.icon}</span>
          <span className="status-hero__badge-label">{statusDisplay.label}</span>
        </div>

        {/* Summary message */}
        <p className="status-hero__summary">{status.summary}</p>

        {/* Quick stats */}
        <div className="status-hero__stats">
          <div className="status-hero__stat">
            <span className="status-hero__stat-value">{status.areasReviewed}</span>
            <span className="status-hero__stat-label">Areas Reviewed</span>
          </div>
          <div className="status-hero__stat status-hero__stat--clear">
            <span className="status-hero__stat-value">{status.areasClear}</span>
            <span className="status-hero__stat-label">All Clear</span>
          </div>
          {status.areasAttention > 0 && (
            <div className="status-hero__stat status-hero__stat--attention">
              <span className="status-hero__stat-value">{status.areasAttention}</span>
              <span className="status-hero__stat-label">To Discuss</span>
            </div>
          )}
        </div>

        {/* Exam details */}
        <div className="status-hero__meta">
          {examType && <span className="status-hero__exam-type">{examType}</span>}
          {examDate && (
            <span className="status-hero__exam-date">
              Scanned on {formatDate(examDate)}
            </span>
          )}
        </div>
      </div>
    </section>
  );
};

export default StatusHero;
