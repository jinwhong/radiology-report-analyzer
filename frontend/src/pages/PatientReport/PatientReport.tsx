import React, { useCallback, useEffect, useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { getReport, translateReport, RadiologyReport, TranslationResult } from '../../services/api';
import StatusHero from './components/StatusHero';
import BodyMapViewer from './components/BodyMapViewer';
import AttentionCard from './components/AttentionCard';
import GoodNewsSection from './components/GoodNewsSection';
import NextStepsPanel from './components/NextStepsPanel';
import CenterBranding from './components/CenterBranding';
import ExportButton from './components/ExportButton';
import './PatientReport.css';

// Types for Sanctuary report
export interface SanctuaryFinding {
  region: string;
  subRegion: string;
  status: 'clear' | 'notice' | 'attention' | 'priority';
  whatWeNoticed: string;
  whatThisMeans: string;
  yourNextStep: string;
  originalText: string;
  urgencyLevel?: string;
}

export interface SanctuaryStatus {
  overall: 'all-clear' | 'items-to-discuss' | 'follow-up-needed';
  summary: string;
  greeting: string;
  areasReviewed: number;
  areasClear: number;
  areasAttention: number;
}

export interface CenterBrandingConfig {
  logoUrl?: string;
  centerName: string;
  accentColor: string;
  contactInfo?: string;
}

// Helper to determine finding status from urgency_level
function getFindingStatus(urgencyLevel?: string): SanctuaryFinding['status'] {
  switch (urgencyLevel?.toLowerCase()) {
    case 'critical':
    case 'high':
      return 'priority';
    case 'medium':
      return 'attention';
    case 'low':
      return 'notice';
    default:
      return 'clear';
  }
}

// Helper to determine overall status
function getOverallStatus(findings: SanctuaryFinding[]): SanctuaryStatus['overall'] {
  const hasPriority = findings.some(f => f.status === 'priority');
  const hasAttention = findings.some(f => f.status === 'attention' || f.status === 'notice');

  if (hasPriority) return 'follow-up-needed';
  if (hasAttention) return 'items-to-discuss';
  return 'all-clear';
}

// Helper to generate greeting based on status
function generateGreeting(patientName: string, status: SanctuaryStatus['overall']): string {
  const firstName = patientName?.split(' ')[0] || 'there';
  switch (status) {
    case 'all-clear':
      return `Hi ${firstName}, your results are ready.`;
    case 'items-to-discuss':
      return `Hi ${firstName}, your results are ready.`;
    case 'follow-up-needed':
      return `Hi ${firstName}, your results are ready.`;
    default:
      return `Hi ${firstName}, your results are ready.`;
  }
}

// Helper to generate summary based on status
function generateSummary(status: SanctuaryStatus['overall'], attentionCount: number): string {
  switch (status) {
    case 'all-clear':
      return 'Your whole body MRI shows no concerning findings. Your body is doing what it should.';
    case 'items-to-discuss':
      return `Your whole body MRI found mostly healthy results, with ${attentionCount} item${attentionCount > 1 ? 's' : ''} we'd like you to discuss with your doctor.`;
    case 'follow-up-needed':
      return `Your whole body MRI found ${attentionCount} item${attentionCount > 1 ? 's' : ''} that need follow-up. Please contact your healthcare provider.`;
    default:
      return 'Your results are ready for review.';
  }
}

// Transform API data to Sanctuary format
function transformToSanctuaryData(
  report: RadiologyReport,
  translation?: TranslationResult
): { status: SanctuaryStatus; findings: SanctuaryFinding[]; goodNews: string[] } {
  const findings: SanctuaryFinding[] = [];
  const goodNews: string[] = [];

  // Process translated findings
  if (translation?.translated_findings) {
    Object.entries(translation.translated_findings).forEach(([region, regionFindings]) => {
      regionFindings.forEach((finding: any) => {
        const status = getFindingStatus(finding.urgency_level);

        if (status === 'clear') {
          // Add to good news
          const regionName = region.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
          goodNews.push(`Your ${regionName.toLowerCase()} looks healthy`);
        } else {
          // Add to findings that need attention
          findings.push({
            region: region.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
            subRegion: finding.sub_region || '',
            status,
            whatWeNoticed: finding.patient_friendly_description || finding.original_description,
            whatThisMeans: finding.key_points?.join('. ') || 'Your doctor can explain this in more detail.',
            yourNextStep: finding.recommended_action || 'Discuss with your healthcare provider at your next visit.',
            originalText: finding.original_description,
            urgencyLevel: finding.urgency_level,
          });
        }
      });
    });
  }

  // If no translation, process original findings
  if (!translation && report.findings) {
    Object.entries(report.findings).forEach(([region, regionFindings]) => {
      const regionName = region.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
      if (Array.isArray(regionFindings)) {
        regionFindings.forEach((finding: any) => {
          // Simple heuristic: if finding contains certain keywords, mark as attention
          const text = typeof finding === 'string' ? finding : finding.description || '';
          const needsAttention = /abnormal|mass|lesion|suspicious|follow.?up/i.test(text);

          if (needsAttention) {
            findings.push({
              region: regionName,
              subRegion: finding.sub_region || '',
              status: 'attention',
              whatWeNoticed: text,
              whatThisMeans: 'Please discuss this finding with your doctor.',
              yourNextStep: 'Schedule a follow-up appointment.',
              originalText: text,
            });
          } else {
            goodNews.push(`Your ${regionName.toLowerCase()} appears normal`);
          }
        });
      }
    });
  }

  // Deduplicate good news
  const uniqueGoodNews = Array.from(new Set(goodNews));

  // Calculate status
  const areasReviewed = Object.keys(report.findings || {}).length || 0;
  const areasAttention = findings.length;
  const areasClear = areasReviewed - areasAttention;
  const overallStatus = getOverallStatus(findings);

  const status: SanctuaryStatus = {
    overall: overallStatus,
    summary: generateSummary(overallStatus, areasAttention),
    greeting: generateGreeting(report.patient?.name || '', overallStatus),
    areasReviewed,
    areasClear: Math.max(0, areasClear),
    areasAttention,
  };

  return { status, findings, goodNews: uniqueGoodNews };
}

const PatientReport: React.FC = () => {
  const { reportId } = useParams<{ reportId: string }>();
  const [report, setReport] = useState<RadiologyReport | null>(null);
  const [translation, setTranslation] = useState<TranslationResult | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [showMedicalDetails, setShowMedicalDetails] = useState(false);

  // Default branding (can be customized per center)
  const [branding] = useState<CenterBrandingConfig>({
    centerName: 'Your Imaging Center',
    accentColor: '#5B9A8B',
  });

  const loadData = useCallback(async () => {
    if (!reportId) return;

    try {
      setLoading(true);
      setError(null);

      // Load report first
      const reportData = await getReport(reportId);
      setReport(reportData);

      // Try to load translation (will return cached if exists)
      try {
        const translationData = await translateReport(reportId);
        if (translationData.success) {
          setTranslation(translationData);
        }
      } catch {
        // Translation is optional, so we don't throw if it fails
      }

    } catch (err: any) {
      setError(err?.message || 'Failed to load report');
    } finally {
      setLoading(false);
    }
  }, [reportId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  if (loading) {
    return (
      <div className="sanctuary-report sanctuary-report--loading">
        <div className="sanctuary-loading">
          <div className="sanctuary-loading__spinner" />
          <p>Preparing your results...</p>
        </div>
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="sanctuary-report sanctuary-report--error">
        <div className="sanctuary-error">
          <h2>Unable to load your report</h2>
          <p>{error || 'Report not found'}</p>
          <Link to="/patient" className="sanctuary-button">
            Back to Reports
          </Link>
        </div>
      </div>
    );
  }

  // Transform data to Sanctuary format
  const { status, findings, goodNews } = transformToSanctuaryData(report, translation || undefined);

  // Separate findings by status
  const attentionFindings = findings.filter(f => f.status !== 'clear');

  return (
    <div
      className="sanctuary-report"
      style={{ '--sanctuary-accent': branding.accentColor } as React.CSSProperties}
    >
      {/* Header with branding and navigation */}
      <header className="sanctuary-header">
        <CenterBranding config={branding} />
        <nav className="sanctuary-nav">
          <Link to="/patient">Back to Reports</Link>
          <ExportButton reportId={reportId!} />
        </nav>
      </header>

      {/* Main content */}
      <main className="sanctuary-main">
        {/* Hero section - answers "Am I okay?" immediately */}
        <StatusHero
          status={status}
          patientName={report.patient?.name}
          examDate={report.exam?.date}
          examType={report.exam?.description}
        />

        {/* Body map overview */}
        <section className="sanctuary-section">
          <BodyMapViewer
            findings={findings}
            report={report}
          />
        </section>

        {/* Attention items (if any) */}
        {attentionFindings.length > 0 && (
          <section className="sanctuary-section sanctuary-section--attention">
            <h2 className="sanctuary-section__title">Items to Discuss</h2>
            <p className="sanctuary-section__subtitle">
              These findings are worth discussing with your healthcare provider.
            </p>
            <div className="sanctuary-attention-cards">
              {attentionFindings.map((finding, index) => (
                <AttentionCard
                  key={`${finding.region}-${index}`}
                  finding={finding}
                  showMedicalDetails={showMedicalDetails}
                  onToggleMedicalDetails={() => setShowMedicalDetails(!showMedicalDetails)}
                />
              ))}
            </div>
          </section>
        )}

        {/* Good news section */}
        {goodNews.length > 0 && (
          <section className="sanctuary-section sanctuary-section--good-news">
            <GoodNewsSection items={goodNews} />
          </section>
        )}

        {/* Next steps */}
        {attentionFindings.length > 0 && (
          <section className="sanctuary-section sanctuary-section--next-steps">
            <NextStepsPanel findings={attentionFindings} />
          </section>
        )}
      </main>

      {/* Footer */}
      <footer className="sanctuary-footer">
        <div className="sanctuary-footer__disclaimer">
          <strong>Important Notice:</strong> This report provides a simplified explanation of your
          medical imaging results. It should not replace consultation with your healthcare provider.
          Please discuss these results with your doctor to understand their significance for your
          specific medical situation.
        </div>
        <div className="sanctuary-footer__meta">
          <p>Report generated on {new Date().toLocaleDateString('en-US', {
            year: 'numeric',
            month: 'long',
            day: 'numeric',
            hour: '2-digit',
            minute: '2-digit'
          })}</p>
          <p>For questions about this report, please contact {branding.centerName}.</p>
        </div>
      </footer>
    </div>
  );
};

export default PatientReport;
