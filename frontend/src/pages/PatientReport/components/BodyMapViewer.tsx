import React, { useState } from 'react';
import { SanctuaryFinding } from '../PatientReport';
import { RadiologyReport } from '../../../services/api';

interface BodyMapViewerProps {
  findings: SanctuaryFinding[];
  report: RadiologyReport;
}

// Body region definitions with SVG path coordinates
const BODY_REGIONS = [
  { id: 'head', label: 'Head & Brain', cx: 150, cy: 45, r: 28 },
  { id: 'neck', label: 'Neck', cx: 150, cy: 90, r: 15 },
  { id: 'chest', label: 'Chest', cx: 150, cy: 145, r: 35 },
  { id: 'heart', label: 'Heart', cx: 165, cy: 140, r: 18 },
  { id: 'abdomen', label: 'Abdomen', cx: 150, cy: 210, r: 30 },
  { id: 'liver', label: 'Liver', cx: 130, cy: 195, r: 20 },
  { id: 'kidneys', label: 'Kidneys', cx: 150, cy: 225, r: 18 },
  { id: 'pelvis', label: 'Pelvis', cx: 150, cy: 275, r: 28 },
  { id: 'spine', label: 'Spine', cx: 150, cy: 180, r: 15 },
  { id: 'left_arm', label: 'Left Arm', cx: 85, cy: 180, r: 20 },
  { id: 'right_arm', label: 'Right Arm', cx: 215, cy: 180, r: 20 },
  { id: 'left_leg', label: 'Left Leg', cx: 125, cy: 380, r: 25 },
  { id: 'right_leg', label: 'Right Leg', cx: 175, cy: 380, r: 25 },
];

// Map finding regions to body map IDs
const regionMapping: Record<string, string> = {
  'brain': 'head',
  'head': 'head',
  'skull': 'head',
  'neck': 'neck',
  'thyroid': 'neck',
  'chest': 'chest',
  'thorax': 'chest',
  'lungs': 'chest',
  'lung': 'chest',
  'heart': 'heart',
  'cardiac': 'heart',
  'abdomen': 'abdomen',
  'abdominal': 'abdomen',
  'stomach': 'abdomen',
  'liver': 'liver',
  'gallbladder': 'liver',
  'kidneys': 'kidneys',
  'kidney': 'kidneys',
  'renal': 'kidneys',
  'adrenal': 'kidneys',
  'pelvis': 'pelvis',
  'pelvic': 'pelvis',
  'bladder': 'pelvis',
  'prostate': 'pelvis',
  'uterus': 'pelvis',
  'ovaries': 'pelvis',
  'spine': 'spine',
  'spinal': 'spine',
  'vertebral': 'spine',
  'lumbar': 'spine',
  'thoracic': 'spine',
  'cervical': 'neck',
  'upper extremity': 'right_arm',
  'arm': 'right_arm',
  'shoulder': 'right_arm',
  'lower extremity': 'right_leg',
  'leg': 'right_leg',
  'hip': 'pelvis',
  'femur': 'right_leg',
};

const BodyMapViewer: React.FC<BodyMapViewerProps> = ({ findings, report }) => {
  const [hoveredRegion, setHoveredRegion] = useState<string | null>(null);
  const [selectedRegion, setSelectedRegion] = useState<string | null>(null);

  // Get region status based on findings
  const getRegionStatus = (regionId: string): 'clear' | 'notice' | 'attention' | 'priority' | 'not-scanned' => {
    const regionFindings = findings.filter(f => {
      const mappedRegion = regionMapping[f.region.toLowerCase()] || f.region.toLowerCase();
      return mappedRegion === regionId;
    });

    if (regionFindings.length === 0) {
      // Check if this region was scanned at all
      const reportRegions = Object.keys(report.findings || {}).map(r =>
        regionMapping[r.toLowerCase()] || r.toLowerCase()
      );
      if (!reportRegions.includes(regionId)) {
        return 'not-scanned';
      }
      return 'clear';
    }

    // Return the highest priority status
    if (regionFindings.some(f => f.status === 'priority')) return 'priority';
    if (regionFindings.some(f => f.status === 'attention')) return 'attention';
    if (regionFindings.some(f => f.status === 'notice')) return 'notice';
    return 'clear';
  };

  // Get findings for a specific region
  const getRegionFindings = (regionId: string): SanctuaryFinding[] => {
    return findings.filter(f => {
      const mappedRegion = regionMapping[f.region.toLowerCase()] || f.region.toLowerCase();
      return mappedRegion === regionId;
    });
  };

  // Get status color class
  const getStatusClass = (status: string) => {
    switch (status) {
      case 'clear': return 'body-map__region--clear';
      case 'notice': return 'body-map__region--notice';
      case 'attention': return 'body-map__region--attention';
      case 'priority': return 'body-map__region--priority';
      default: return 'body-map__region--not-scanned';
    }
  };

  // Count regions by status
  const statusCounts = BODY_REGIONS.reduce((acc, region) => {
    const status = getRegionStatus(region.id);
    acc[status] = (acc[status] || 0) + 1;
    return acc;
  }, {} as Record<string, number>);

  const selectedFindings = selectedRegion ? getRegionFindings(selectedRegion) : [];
  const selectedRegionData = BODY_REGIONS.find(r => r.id === selectedRegion);

  return (
    <div className="body-map">
      <div className="body-map__header">
        <h2 className="body-map__title">Your Body Overview</h2>
        <p className="body-map__subtitle">
          Click on any region to see details
        </p>
      </div>

      <div className="body-map__container">
        {/* SVG Body Map */}
        <div className="body-map__svg-container">
          <svg
            viewBox="0 0 300 480"
            className="body-map__svg"
            aria-label="Interactive body map"
          >
            {/* Body silhouette background */}
            <path
              className="body-map__silhouette"
              d="M150 10
                 C180 10 190 30 190 50
                 C190 70 180 85 170 90
                 L175 95
                 C200 100 220 115 225 145
                 L240 180
                 C245 195 245 220 240 235
                 L220 180
                 C215 165 200 160 200 175
                 L195 260
                 L200 275
                 C210 285 210 300 200 310
                 L195 275
                 L190 340
                 L200 450
                 C200 465 185 470 175 470
                 L165 340
                 L150 340
                 L135 340
                 L125 470
                 C115 470 100 465 100 450
                 L110 340
                 L105 275
                 L100 310
                 C90 300 90 285 100 275
                 L105 260
                 L100 175
                 C100 160 85 165 80 180
                 L60 235
                 C55 220 55 195 60 180
                 L75 145
                 C80 115 100 100 125 95
                 L130 90
                 C120 85 110 70 110 50
                 C110 30 120 10 150 10 Z"
              fill="var(--sanctuary-sand)"
              stroke="var(--sanctuary-warm-gray)"
              strokeWidth="1"
            />

            {/* Interactive regions */}
            {BODY_REGIONS.map(region => {
              const status = getRegionStatus(region.id);
              const isHovered = hoveredRegion === region.id;
              const isSelected = selectedRegion === region.id;

              return (
                <g key={region.id}>
                  <circle
                    cx={region.cx}
                    cy={region.cy}
                    r={isHovered || isSelected ? region.r + 3 : region.r}
                    className={`body-map__region ${getStatusClass(status)} ${isSelected ? 'body-map__region--selected' : ''}`}
                    onMouseEnter={() => setHoveredRegion(region.id)}
                    onMouseLeave={() => setHoveredRegion(null)}
                    onClick={() => setSelectedRegion(selectedRegion === region.id ? null : region.id)}
                    style={{ cursor: 'pointer' }}
                  />
                  {/* Status indicator for attention/priority items */}
                  {(status === 'attention' || status === 'priority') && (
                    <text
                      x={region.cx}
                      y={region.cy + 5}
                      textAnchor="middle"
                      className="body-map__region-indicator"
                      style={{ pointerEvents: 'none' }}
                    >
                      {status === 'priority' ? '!' : '•'}
                    </text>
                  )}
                </g>
              );
            })}
          </svg>

          {/* Hover tooltip */}
          {hoveredRegion && !selectedRegion && (
            <div className="body-map__tooltip">
              <strong>{BODY_REGIONS.find(r => r.id === hoveredRegion)?.label}</strong>
              <span className={`body-map__tooltip-status body-map__tooltip-status--${getRegionStatus(hoveredRegion)}`}>
                {getRegionStatus(hoveredRegion) === 'clear' && '✓ All Clear'}
                {getRegionStatus(hoveredRegion) === 'notice' && '○ Note'}
                {getRegionStatus(hoveredRegion) === 'attention' && '• To Discuss'}
                {getRegionStatus(hoveredRegion) === 'priority' && '! Follow-Up'}
                {getRegionStatus(hoveredRegion) === 'not-scanned' && '- Not Scanned'}
              </span>
            </div>
          )}
        </div>

        {/* Legend */}
        <div className="body-map__legend">
          <div className="body-map__legend-item">
            <span className="body-map__legend-dot body-map__legend-dot--clear" />
            <span>All Clear ({statusCounts['clear'] || 0})</span>
          </div>
          <div className="body-map__legend-item">
            <span className="body-map__legend-dot body-map__legend-dot--notice" />
            <span>Minor Note ({statusCounts['notice'] || 0})</span>
          </div>
          <div className="body-map__legend-item">
            <span className="body-map__legend-dot body-map__legend-dot--attention" />
            <span>To Discuss ({statusCounts['attention'] || 0})</span>
          </div>
          <div className="body-map__legend-item">
            <span className="body-map__legend-dot body-map__legend-dot--priority" />
            <span>Follow-Up ({statusCounts['priority'] || 0})</span>
          </div>
        </div>

        {/* Selected region details */}
        {selectedRegion && selectedRegionData && (
          <div className="body-map__details">
            <div className="body-map__details-header">
              <h3>{selectedRegionData.label}</h3>
              <button
                className="body-map__details-close"
                onClick={() => setSelectedRegion(null)}
                aria-label="Close details"
              >
                ×
              </button>
            </div>
            {selectedFindings.length === 0 ? (
              <p className="body-map__details-clear">
                ✓ This area looks healthy. No concerns found.
              </p>
            ) : (
              <ul className="body-map__details-list">
                {selectedFindings.map((finding, idx) => (
                  <li key={idx} className={`body-map__details-item body-map__details-item--${finding.status}`}>
                    <strong>{finding.whatWeNoticed}</strong>
                    {finding.subRegion && (
                      <span className="body-map__details-subregion">{finding.subRegion}</span>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default BodyMapViewer;
