import React from 'react';
import { SanctuaryFinding } from '../PatientReport';

interface NextStepsPanelProps {
  findings: SanctuaryFinding[];
}

const NextStepsPanel: React.FC<NextStepsPanelProps> = ({ findings }) => {
  // Group findings by urgency
  const priorityFindings = findings.filter(f => f.status === 'priority');
  const attentionFindings = findings.filter(f => f.status === 'attention');
  const noticeFindings = findings.filter(f => f.status === 'notice');

  // Collect unique next steps
  const getUniqueSteps = (findingsGroup: SanctuaryFinding[]) => {
    const steps = new Map<string, { step: string; regions: string[] }>();
    findingsGroup.forEach(f => {
      const existing = steps.get(f.yourNextStep);
      if (existing) {
        if (!existing.regions.includes(f.region)) {
          existing.regions.push(f.region);
        }
      } else {
        steps.set(f.yourNextStep, { step: f.yourNextStep, regions: [f.region] });
      }
    });
    return Array.from(steps.values());
  };

  const prioritySteps = getUniqueSteps(priorityFindings);
  const attentionSteps = getUniqueSteps(attentionFindings);
  const noticeSteps = getUniqueSteps(noticeFindings);

  if (findings.length === 0) {
    return null;
  }

  return (
    <div className="next-steps">
      <header className="next-steps__header">
        <h2 className="next-steps__title">Your Action Plan</h2>
        <p className="next-steps__subtitle">
          Here's a summary of recommended next steps based on your results
        </p>
      </header>

      <div className="next-steps__content">
        {/* Priority items */}
        {prioritySteps.length > 0 && (
          <div className="next-steps__group next-steps__group--priority">
            <h3 className="next-steps__group-title">
              <span className="next-steps__group-icon">!</span>
              Schedule Soon
            </h3>
            <ul className="next-steps__list">
              {prioritySteps.map((item, idx) => (
                <li key={idx} className="next-steps__item">
                  <div className="next-steps__item-step">{item.step}</div>
                  <div className="next-steps__item-regions">
                    Related to: {item.regions.join(', ')}
                  </div>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Attention items */}
        {attentionSteps.length > 0 && (
          <div className="next-steps__group next-steps__group--attention">
            <h3 className="next-steps__group-title">
              <span className="next-steps__group-icon">•</span>
              Discuss at Your Next Visit
            </h3>
            <ul className="next-steps__list">
              {attentionSteps.map((item, idx) => (
                <li key={idx} className="next-steps__item">
                  <div className="next-steps__item-step">{item.step}</div>
                  <div className="next-steps__item-regions">
                    Related to: {item.regions.join(', ')}
                  </div>
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Notice items */}
        {noticeSteps.length > 0 && (
          <div className="next-steps__group next-steps__group--notice">
            <h3 className="next-steps__group-title">
              <span className="next-steps__group-icon">○</span>
              For Your Awareness
            </h3>
            <ul className="next-steps__list">
              {noticeSteps.map((item, idx) => (
                <li key={idx} className="next-steps__item">
                  <div className="next-steps__item-step">{item.step}</div>
                  <div className="next-steps__item-regions">
                    Related to: {item.regions.join(', ')}
                  </div>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>

      {/* General guidance */}
      <div className="next-steps__guidance">
        <h4>General Guidance</h4>
        <ul>
          <li>Bring this report to your next doctor's appointment</li>
          <li>Write down any questions you have about these findings</li>
          <li>Don't hesitate to contact your healthcare provider if you have concerns</li>
        </ul>
      </div>
    </div>
  );
};

export default NextStepsPanel;
