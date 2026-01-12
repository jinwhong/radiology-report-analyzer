import React, { useState } from 'react';
import { SanctuaryFinding } from '../PatientReport';

interface AttentionCardProps {
  finding: SanctuaryFinding;
  showMedicalDetails: boolean;
  onToggleMedicalDetails: () => void;
}

const AttentionCard: React.FC<AttentionCardProps> = ({
  finding,
  showMedicalDetails,
  onToggleMedicalDetails,
}) => {
  const [isExpanded, setIsExpanded] = useState(false);

  // Get status display info
  const getStatusInfo = () => {
    switch (finding.status) {
      case 'priority':
        return {
          label: 'Follow-Up Recommended',
          icon: '!',
          className: 'attention-card--priority',
        };
      case 'attention':
        return {
          label: 'Worth Discussing',
          icon: '•',
          className: 'attention-card--attention',
        };
      case 'notice':
        return {
          label: 'Minor Note',
          icon: '○',
          className: 'attention-card--notice',
        };
      default:
        return {
          label: 'Information',
          icon: 'i',
          className: 'attention-card--notice',
        };
    }
  };

  const statusInfo = getStatusInfo();

  return (
    <article className={`attention-card ${statusInfo.className}`}>
      {/* Card Header */}
      <header className="attention-card__header">
        <div className="attention-card__status">
          <span className="attention-card__status-icon">{statusInfo.icon}</span>
          <span className="attention-card__status-label">{statusInfo.label}</span>
        </div>
        <div className="attention-card__region">
          <h3 className="attention-card__region-name">{finding.region}</h3>
          {finding.subRegion && (
            <span className="attention-card__subregion">{finding.subRegion}</span>
          )}
        </div>
      </header>

      {/* Main Content */}
      <div className="attention-card__content">
        {/* What we noticed */}
        <div className="attention-card__section">
          <h4 className="attention-card__section-title">What we noticed</h4>
          <p className="attention-card__section-text">{finding.whatWeNoticed}</p>
        </div>

        {/* What this means */}
        <div className="attention-card__section">
          <h4 className="attention-card__section-title">What this means for you</h4>
          <p className="attention-card__section-text">{finding.whatThisMeans}</p>
        </div>

        {/* Your next step */}
        <div className="attention-card__section attention-card__section--action">
          <h4 className="attention-card__section-title">Your next step</h4>
          <p className="attention-card__section-text">{finding.yourNextStep}</p>
        </div>
      </div>

      {/* Expandable Medical Details */}
      <footer className="attention-card__footer">
        <button
          className="attention-card__toggle"
          onClick={() => setIsExpanded(!isExpanded)}
          aria-expanded={isExpanded}
        >
          {isExpanded ? 'Hide' : 'View'} medical terminology
          <span className={`attention-card__toggle-icon ${isExpanded ? 'attention-card__toggle-icon--expanded' : ''}`}>
            ▼
          </span>
        </button>

        {isExpanded && (
          <div className="attention-card__medical-details">
            <p className="attention-card__medical-text">
              <strong>Original report text:</strong>
            </p>
            <blockquote className="attention-card__original-text">
              {finding.originalText}
            </blockquote>
            {finding.urgencyLevel && (
              <p className="attention-card__urgency">
                <strong>Clinical urgency:</strong> {finding.urgencyLevel}
              </p>
            )}
          </div>
        )}
      </footer>
    </article>
  );
};

export default AttentionCard;
