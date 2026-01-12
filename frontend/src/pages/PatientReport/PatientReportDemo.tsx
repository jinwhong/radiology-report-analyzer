import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import StatusHero from './components/StatusHero';
import BodyMapViewer from './components/BodyMapViewer';
import AttentionCard from './components/AttentionCard';
import GoodNewsSection from './components/GoodNewsSection';
import NextStepsPanel from './components/NextStepsPanel';
import CenterBranding from './components/CenterBranding';
import './PatientReport.css';
import { SanctuaryFinding, SanctuaryStatus, CenterBrandingConfig } from './PatientReport';

// Sample data based on Ezra-style whole body MRI report
const SAMPLE_REPORT = {
  patient: {
    name: 'Amanda Rose Gearhart',
    dob: '1985-03-15',
    id: 'DEMO-001',
  },
  exam: {
    date: '2024-10-08',
    description: 'Whole Body MRI with Contrast',
    location: 'Imaging Center',
  },
  findings: {
    brain: [{ description: 'Normal brain parenchyma. No mass, hemorrhage, or acute infarct.' }],
    spine: [
      { description: 'Mild degenerative changes at L4-L5 with disc bulge.' },
      { description: 'No spinal cord compression.' },
    ],
    chest: [{ description: 'Lungs are clear. Heart size is normal. No pleural effusion.' }],
    liver: [{ description: 'Liver is normal in size and signal intensity. No focal lesions.' }],
    kidneys: [{ description: 'Bilateral kidneys are normal. Simple cyst in right kidney measuring 8mm.' }],
    pelvis: [{ description: 'Uterus and ovaries appear normal. No pelvic masses.' }],
    abdomen: [{ description: 'Spleen, pancreas, and adrenal glands are unremarkable.' }],
  },
};

// Sample translated findings (simulating LLM output)
const SAMPLE_FINDINGS: SanctuaryFinding[] = [
  {
    region: 'Spine',
    subRegion: 'Lower back (L4-L5)',
    status: 'notice',
    whatWeNoticed: 'Your lower spine shows some normal wear and tear, with a small disc bulge at the L4-L5 level.',
    whatThisMeans: 'This is very common and often seen in adults. It may or may not be related to any back discomfort you experience. Many people have similar findings without any symptoms.',
    yourNextStep: 'Mention this to your doctor at your next regular visit. No urgent action needed unless you have significant back pain.',
    originalText: 'Mild degenerative changes at L4-L5 with disc bulge. No spinal cord compression.',
    urgencyLevel: 'low',
  },
  {
    region: 'Kidneys',
    subRegion: 'Right kidney',
    status: 'notice',
    whatWeNoticed: 'A tiny fluid-filled sac (simple cyst) was found in your right kidney, measuring only 8mm.',
    whatThisMeans: 'Simple kidney cysts are extremely common and almost always harmless. They\'re found in about 50% of people over 50 and typically don\'t cause any problems.',
    yourNextStep: 'No treatment needed. Your doctor may want to check it again on your next scan just to confirm it stays the same size.',
    originalText: 'Bilateral kidneys are normal. Simple cyst in right kidney measuring 8mm.',
    urgencyLevel: 'low',
  },
];

// Sample good news items
const SAMPLE_GOOD_NEWS = [
  'Your brain looks healthy with no concerning findings',
  'Your heart is normal in size and function',
  'Your lungs are clear with no abnormalities',
  'Your liver appears healthy with no lesions',
  'Your spleen, pancreas, and adrenal glands look great',
  'Your pelvic organs appear normal',
];

// Calculate sample status
const SAMPLE_STATUS: SanctuaryStatus = {
  overall: 'items-to-discuss',
  greeting: 'Hi Amanda, your results are ready.',
  summary: 'Your whole body MRI found mostly healthy results, with 2 minor items we\'d like you to discuss with your doctor.',
  areasReviewed: 7,
  areasClear: 5,
  areasAttention: 2,
};

const PatientReportDemo: React.FC = () => {
  const [showMedicalDetails, setShowMedicalDetails] = useState(false);

  // Demo branding
  const branding: CenterBrandingConfig = {
    centerName: 'Sanctuary Imaging',
    accentColor: '#5B9A8B',
    contactInfo: '1-800-IMAGING',
  };

  // Convert sample report to format expected by BodyMapViewer
  const mockReport = {
    patient: SAMPLE_REPORT.patient,
    exam: SAMPLE_REPORT.exam,
    findings: SAMPLE_REPORT.findings,
    summary: { total_findings: 7 },
    _metadata: { source_file: 'demo' },
  };

  return (
    <div
      className="sanctuary-report"
      style={{ '--sanctuary-accent': branding.accentColor } as React.CSSProperties}
    >
      {/* Demo banner */}
      <div style={{
        background: 'linear-gradient(90deg, #5B9A8B, #7FB069)',
        color: 'white',
        padding: '12px 24px',
        textAlign: 'center',
        fontSize: '14px',
        fontWeight: 500,
      }}>
        Demo Mode - Viewing sample Whole Body MRI report
      </div>

      {/* Header with branding and navigation */}
      <header className="sanctuary-header">
        <CenterBranding config={branding} />
        <nav className="sanctuary-nav">
          <Link to="/patient">Back to Reports</Link>
          <button className="export-button" onClick={() => window.print()}>
            <span className="export-button__icon">↓</span>
            Print / Save PDF
          </button>
        </nav>
      </header>

      {/* Main content */}
      <main className="sanctuary-main">
        {/* Hero section - answers "Am I okay?" immediately */}
        <StatusHero
          status={SAMPLE_STATUS}
          patientName={SAMPLE_REPORT.patient.name}
          examDate={SAMPLE_REPORT.exam.date}
          examType={SAMPLE_REPORT.exam.description}
        />

        {/* Body map overview */}
        <section className="sanctuary-section">
          <BodyMapViewer
            findings={SAMPLE_FINDINGS}
            report={mockReport as any}
          />
        </section>

        {/* Attention items */}
        <section className="sanctuary-section sanctuary-section--attention">
          <h2 className="sanctuary-section__title">Items to Discuss</h2>
          <p className="sanctuary-section__subtitle">
            These findings are worth discussing with your healthcare provider.
          </p>
          <div className="sanctuary-attention-cards">
            {SAMPLE_FINDINGS.map((finding, index) => (
              <AttentionCard
                key={`${finding.region}-${index}`}
                finding={finding}
                showMedicalDetails={showMedicalDetails}
                onToggleMedicalDetails={() => setShowMedicalDetails(!showMedicalDetails)}
              />
            ))}
          </div>
        </section>

        {/* Good news section */}
        <section className="sanctuary-section sanctuary-section--good-news">
          <GoodNewsSection items={SAMPLE_GOOD_NEWS} />
        </section>

        {/* Next steps */}
        <section className="sanctuary-section sanctuary-section--next-steps">
          <NextStepsPanel findings={SAMPLE_FINDINGS} />
        </section>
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

export default PatientReportDemo;
