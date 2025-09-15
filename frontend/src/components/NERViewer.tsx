import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { 
  getReport, 
  extractEntitiesFromReport, 
  getReportEntities,
  getNERStatus,
  RadiologyReport, 
  NERResult,
  Entity,
  NERExtractionResponse
} from '../services/api';
import './NERViewer.css';

const NERViewer: React.FC = () => {
  const { reportId } = useParams<{ reportId: string }>();
  const [report, setReport] = useState<RadiologyReport | null>(null);
  const [nerData, setNerData] = useState<{ [bodyPart: string]: NERResult[] } | null>(null);
  const [loading, setLoading] = useState(true);
  const [extracting, setExtracting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [nerAvailable, setNerAvailable] = useState(false);
  const [selectedEntityType, setSelectedEntityType] = useState<string>('all');
  const [expandedSections, setExpandedSections] = useState<{ [key: string]: boolean }>({});
  const [useBatchProcessing, setUseBatchProcessing] = useState(false);

  useEffect(() => {
    if (reportId) {
      checkNERStatusAndLoadReport(reportId);
    }
  }, [reportId]);

  const checkNERStatusAndLoadReport = async (id: string) => {
    try {
      setLoading(true);
      
      // Check NER service status
      const nerStatus = await getNERStatus();
      setNerAvailable(nerStatus.configured && nerStatus.llm_available);
      
      // Load report
      const reportData = await getReport(id);
      setReport(reportData);
      
      // Check if entities already extracted
      if (reportData.extracted_entities) {
        setNerData(reportData.extracted_entities);
        // Initialize all sections as expanded
        const sections: { [key: string]: boolean } = {};
        Object.keys(reportData.extracted_entities).forEach(bodyPart => {
          sections[bodyPart] = true;
        });
        setExpandedSections(sections);
      } else {
        // Try to get previously extracted entities
        try {
          const entitiesData = await getReportEntities(id);
          setNerData(entitiesData.extracted_entities);
          // Initialize sections
          const sections: { [key: string]: boolean } = {};
          Object.keys(entitiesData.extracted_entities).forEach(bodyPart => {
            sections[bodyPart] = true;
          });
          setExpandedSections(sections);
        } catch (err) {
          // No entities found, that's okay
          console.log('No previous entities found');
        }
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load report');
    } finally {
      setLoading(false);
    }
  };

  const handleExtractEntities = async () => {
    if (!reportId) return;
    
    try {
      setExtracting(true);
      setError(null);
      
      const response: NERExtractionResponse = await extractEntitiesFromReport(reportId, useBatchProcessing);
      
      if (response.success) {
        setNerData(response.extracted_entities);
        // Initialize sections as expanded
        const sections: { [key: string]: boolean } = {};
        Object.keys(response.extracted_entities).forEach(bodyPart => {
          sections[bodyPart] = true;
        });
        setExpandedSections(sections);
        
        // Reload report to get updated data
        const updatedReport = await getReport(reportId);
        setReport(updatedReport);
      } else {
        setError(response.error_message || 'Failed to extract entities');
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to extract entities');
    } finally {
      setExtracting(false);
    }
  };

  const toggleSection = (bodyPart: string) => {
    setExpandedSections(prev => ({
      ...prev,
      [bodyPart]: !prev[bodyPart]
    }));
  };

  const getEntityTypeColor = (type: string): string => {
    switch (type) {
      case 'BodyPart':
        return '#4A90E2'; // Blue
      case 'ImagingFindings':
        return '#E94B3C'; // Red
      case 'Disease_Syndrome_Disorder':
        return '#DC143C'; // Crimson
      case 'ImagingTest':
        return '#9370DB'; // Medium Purple

      case 'Measurements':
        return '#FF8C00'; // Dark Orange
      case 'Direction':
        return '#20B2AA'; // Light Sea Green

      case 'Procedure':
        return '#4682B4'; // Steel Blue

      default:
        return '#6B7280'; // Gray
    }
  };

  const getEntityTypeIcon = (type: string): string => {
    switch (type) {
      case 'BodyPart':
        return '🫁';
      case 'ImagingFindings':
        return '🔍';
      case 'Disease_Syndrome_Disorder':
        return '🦠';
      case 'ImagingTest':
        return '📷';

      case 'Measurements':
        return '📏';
      case 'Direction':
        return '➡️';

      case 'Procedure':
        return '⚕️';

      default:
        return '•';
    }
  };

  const getDifficultyLabel = (difficulty: number): string => {
    if (difficulty <= 2) return 'Basic';
    if (difficulty <= 4) return 'Easy';
    if (difficulty <= 6) return 'Medium';
    if (difficulty <= 8) return 'Hard';
    return 'Expert';
  };

  const getDifficultyColor = (difficulty: number): string => {
    if (difficulty <= 2) return '#22C55E'; // Green
    if (difficulty <= 4) return '#84CC16'; // Light Green
    if (difficulty <= 6) return '#EAB308'; // Yellow
    if (difficulty <= 8) return '#F97316'; // Orange
    return '#EF4444'; // Red
  };

  const renderEntity = (entity: Entity, index: number) => {
    if (selectedEntityType !== 'all' && entity.type !== selectedEntityType) {
      return null;
    }

    return (
      <span
        key={index}
        className="entity-tag"
        style={{ backgroundColor: getEntityTypeColor(entity.type) + '20', borderColor: getEntityTypeColor(entity.type) }}
        title={`Type: ${entity.type} | Confidence: ${(entity.confidence * 100).toFixed(0)}% | Difficulty: ${entity.difficulty}/10`}
      >
        <span className="entity-icon">{getEntityTypeIcon(entity.type)}</span>
        <span className="entity-text">{entity.text}</span>
        <span className="entity-type">{entity.type}</span>
        <span 
          className="entity-difficulty" 
          style={{ 
            backgroundColor: getDifficultyColor(entity.difficulty), 
            color: 'white',
            fontSize: '8px',
            padding: '1px 3px',
            borderRadius: '2px',
            marginLeft: '1px',
            lineHeight: '1'
          }}
        >
          {getDifficultyLabel(entity.difficulty)}
        </span>
      </span>
    );
  };

  const renderNERResults = () => {
    if (!nerData) return null;

    const totalEntities = Object.values(nerData).reduce((total, results) => 
      total + results.reduce((sum, result) => sum + result.total_entities, 0), 0
    );

    const entityTypeCounts: { [key: string]: number } = {};
    Object.values(nerData).forEach(results => {
      results.forEach(result => {
        Object.entries(result.entities_by_type).forEach(([type, count]) => {
          entityTypeCounts[type] = (entityTypeCounts[type] || 0) + count;
        });
      });
    });

    return (
      <>
        <div className="ner-summary">
          <h3>Entity Summary</h3>
          <div className="summary-stats">
            <div className="stat-item">
              <span className="stat-label">Total Entities:</span>
              <span className="stat-value">{totalEntities}</span>
            </div>
            {Object.entries(entityTypeCounts).map(([type, count]) => (
              <div key={type} className="stat-item">
                <span className="stat-label" style={{ color: getEntityTypeColor(type) }}>
                  {getEntityTypeIcon(type)} {type}:
                </span>
                <span className="stat-value">{count}</span>
              </div>
            ))}
          </div>
          
          <div className="entity-filter">
            <label>Filter by type:</label>
            <select 
              value={selectedEntityType} 
              onChange={(e) => setSelectedEntityType(e.target.value)}
              className="filter-select"
            >
              <option value="all">All Types</option>
              <option value="BodyPart">🫁 Body Part</option>
              <option value="ImagingFindings">🔍 Imaging Findings</option>
              <option value="Disease_Syndrome_Disorder">🦠 Disease/Disorder</option>
              <option value="ImagingTest">📷 Imaging Test</option>
              <option value="Measurements">📏 Measurements</option>
              <option value="Direction">➡️ Direction</option>
              <option value="Procedure">⚕️ Procedure</option>
            </select>
          </div>
        </div>

        <div className="ner-sections">
          {Object.entries(nerData).map(([bodyPart, results]) => (
            <div key={bodyPart} className="ner-section">
              <div 
                className="section-header"
                onClick={() => toggleSection(bodyPart)}
              >
                <h3>
                  <span className={`chevron ${expandedSections[bodyPart] ? 'expanded' : ''}`}>▶</span>
                  {bodyPart.toUpperCase()}
                </h3>
                <span className="entity-count">
                  {results.reduce((sum, r) => sum + r.total_entities, 0)} entities
                </span>
              </div>
              
              {expandedSections[bodyPart] && (
                <div className="section-content">
                  {results.map((result, idx) => (
                    <div key={idx} className="ner-result">
                      <div className="source-text">
                        <strong>Source:</strong> {result.source_text}
                      </div>
                      <div className="entities">
                        {result.entities.map((entity, entityIdx) => 
                          renderEntity(entity, entityIdx)
                        )}
                      </div>
                      {result.model_used && (
                        <div className="model-info">
                          Model: {result.model_used} | Time: {result.processing_time?.toFixed(2)}s
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      </>
    );
  };

  if (loading) {
    return (
      <div className="ner-viewer-container">
        <div className="loading">Loading report...</div>
      </div>
    );
  }

  if (error || !report) {
    return (
      <div className="ner-viewer-container">
        <div className="error">
          <h3>Error</h3>
          <p>{error || 'Report not found'}</p>
          <Link to="/" className="back-button">← Back to Dashboard</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="ner-viewer-container">
      <div className="ner-header">
        <Link to={`/report/${reportId}`} className="back-button">← Back to Report</Link>
        <h2>Named Entity Recognition Results</h2>
      </div>

      <div className="patient-info-bar">
        <div className="patient-details">
          <span><strong>Patient:</strong> {report.patient.name || 'Unknown'}</span>
          <span><strong>Exam:</strong> {report.exam.description || 'N/A'}</span>
          <span><strong>Date:</strong> {report.exam.date || 'N/A'}</span>
        </div>
      </div>

      <div className="ner-content">
        {!nerAvailable ? (
          <div className="warning-message">
            <h3>NER Service Unavailable</h3>
            <p>The Named Entity Recognition service requires an LLM to be configured.</p>
          </div>
        ) : !nerData ? (
          <div className="no-entities">
            <h3>No Entities Extracted Yet</h3>
            <p>Medical entities can be extracted by running translation or clicking the button below to extract them directly.</p>
            
            <div className="extraction-options">
              <label className="batch-processing-option">
                <input
                  type="checkbox"
                  checked={useBatchProcessing}
                  onChange={(e) => setUseBatchProcessing(e.target.checked)}
                  disabled={extracting}
                />
                <span className="checkmark"></span>
                Use batch processing (faster for large reports)
              </label>
            </div>
            
            <button 
              onClick={handleExtractEntities}
              disabled={extracting}
              className="extract-button"
            >
              {extracting ? 'Extracting...' : 'Extract Entities'}
            </button>
          </div>
        ) : (
          <>
            <div className="ner-actions">
              <div className="extraction-options">
                <label className="batch-processing-option">
                  <input
                    type="checkbox"
                    checked={useBatchProcessing}
                    onChange={(e) => setUseBatchProcessing(e.target.checked)}
                    disabled={extracting}
                  />
                  <span className="checkmark"></span>
                  Use batch processing (faster for large reports)
                </label>
              </div>
              
              <button 
                onClick={handleExtractEntities}
                disabled={extracting}
                className="extract-button secondary"
              >
                {extracting ? 'Re-extracting...' : 'Re-extract Entities'}
              </button>
            </div>
            {renderNERResults()}
          </>
        )}
      </div>
    </div>
  );
};

export default NERViewer;