import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { getReportLinkedEntities, LinkedEntityResponse, ReportLinkedEntitiesResponse } from '../services/api';
import './ReportEntitiesViewer.css';

interface ReportEntitiesViewerProps {
  reportId: string;
}

const ReportEntitiesViewer: React.FC<ReportEntitiesViewerProps> = ({ reportId }) => {
  const [linkedEntities, setLinkedEntities] = useState<LinkedEntityResponse[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedEntityType, setSelectedEntityType] = useState<string>('all');

  useEffect(() => {
    loadLinkedEntities();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [reportId]);

  const loadLinkedEntities = async () => {
    try {
      setLoading(true);
      setError(null);
      
      const response: ReportLinkedEntitiesResponse = await getReportLinkedEntities(reportId);
      
      if (response.success) {
        setLinkedEntities(response.entities);
      } else {
        setError('Failed to load linked entities');
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load linked entities');
      setLinkedEntities([]); // Show empty state instead of error for missing entities
    } finally {
      setLoading(false);
    }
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
    if (difficulty <= 3) return 'Easy';
    if (difficulty <= 6) return 'Medium';
    if (difficulty <= 8) return 'Hard';
    return 'Expert';
  };

  const formatDate = (dateString: string): string => {
    return new Date(dateString).toLocaleDateString();
  };

  // Filter entities by type
  const filteredEntities = selectedEntityType === 'all' 
    ? linkedEntities 
    : linkedEntities.filter(entity => entity.type === selectedEntityType);

  // Group entities by type for display
  const entitiesByType = filteredEntities.reduce((acc, entity) => {
    if (!acc[entity.type]) {
      acc[entity.type] = [];
    }
    acc[entity.type].push(entity);
    return acc;
  }, {} as { [key: string]: LinkedEntityResponse[] });

  // Get unique entity types for filter
  const uniqueTypes = Array.from(new Set(linkedEntities.map(entity => entity.type))).sort();

  if (loading) {
    return (
      <div className="report-entities-viewer">
        <div className="loading">Loading linked entities...</div>
      </div>
    );
  }

  if (error && linkedEntities.length === 0) {
    return (
      <div className="report-entities-viewer">
        <div className="empty-state">
          <div className="empty-icon">🔗</div>
          <h3>No linked entities found</h3>
          <p>This report doesn't have any entities linked in the database yet.</p>
          <p>Run entity extraction on this report to create database links.</p>
        </div>
      </div>
    );
  }

  if (linkedEntities.length === 0) {
    return (
      <div className="report-entities-viewer">
        <div className="empty-state">
          <div className="empty-icon">🔗</div>
          <h3>No linked entities</h3>
          <p>This report doesn't have any entities linked in the database.</p>
        </div>
      </div>
    );
  }

  return (
    <div className="report-entities-viewer">
      <div className="entities-header">
        <h3>Linked Entities ({linkedEntities.length})</h3>
        <div className="entities-controls">
          <select 
            value={selectedEntityType} 
            onChange={(e) => setSelectedEntityType(e.target.value)}
            className="entity-type-filter"
          >
            <option value="all">All Types ({linkedEntities.length})</option>
            {uniqueTypes.map(type => (
              <option key={type} value={type}>
                {getEntityTypeIcon(type)} {type} ({linkedEntities.filter(e => e.type === type).length})
              </option>
            ))}
          </select>
        </div>
      </div>

      <div className="entities-content">
        {Object.keys(entitiesByType).sort().map(entityType => (
          <div key={entityType} className="entity-type-section">
            <h4 className="entity-type-header">
              <span className="entity-type-icon">{getEntityTypeIcon(entityType)}</span>
              {entityType} ({entitiesByType[entityType].length})
            </h4>
            
            <div className="entity-cards">
              {entitiesByType[entityType]
                .sort((a, b) => b.occurrence_count - a.occurrence_count) // Sort by occurrence count
                .map(entity => (
                  <div key={entity.id} className="entity-card">
                    <div className="entity-card-header">
                      <Link 
                        to={`/entities/${entity.id}`} 
                        className="entity-text"
                        title="View entity details"
                      >
                        {entity.text}
                      </Link>
                      <div 
                        className="entity-type-badge"
                        style={{ backgroundColor: getEntityTypeColor(entity.type) }}
                      >
                        {entity.type}
                      </div>
                    </div>
                    
                    <div className="entity-card-details">
                      <div className="entity-stat">
                        <span className="stat-label">Difficulty:</span>
                        <span className={`difficulty-badge difficulty-${getDifficultyLabel(entity.base_difficulty).toLowerCase()}`}>
                          {getDifficultyLabel(entity.base_difficulty)} ({entity.base_difficulty}/10)
                        </span>
                      </div>
                      
                      <div className="entity-stat">
                        <span className="stat-label">Occurrences:</span>
                        <span className="occurrence-count">{entity.occurrence_count}</span>
                      </div>
                      
                      <div className="entity-stat">
                        <span className="stat-label">First seen:</span>
                        <span className="created-date">{formatDate(entity.created_at)}</span>
                      </div>
                    </div>
                  </div>
                ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};

export default ReportEntitiesViewer;