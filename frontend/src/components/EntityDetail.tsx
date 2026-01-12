import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { 
  getEntity, 
  createTranslation, 
  updateTranslation, 
  deleteTranslation,
  EntityWithTranslationsResponse,
  TranslationResponse,
  TranslationCreateRequest,
  TranslationUpdateRequest
} from '../services/api';
import './EntityDetail.css';

const EntityDetail: React.FC = () => {
  const { entityId } = useParams<{ entityId: string }>();
  
  const [entity, setEntity] = useState<EntityWithTranslationsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [isAddingTranslation, setIsAddingTranslation] = useState(false);
  const [editingTranslation, setEditingTranslation] = useState<string | null>(null);
  
  // Form states
  const [newTranslation, setNewTranslation] = useState<TranslationCreateRequest>({
    translation: '',
    context_notes: ''
  });
  
  const [editTranslation, setEditTranslation] = useState<TranslationUpdateRequest>({
    translation: '',
    context_notes: ''
  });

  useEffect(() => {
    if (entityId) {
      loadEntity();
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [entityId]);

  const loadEntity = async () => {
    if (!entityId) return;
    
    try {
      setLoading(true);
      const response = await getEntity(entityId);
      setEntity(response);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load entity');
    } finally {
      setLoading(false);
    }
  };

  const handleAddTranslation = async () => {
    if (!entityId || !newTranslation.translation.trim()) return;
    
    try {
      await createTranslation(entityId, newTranslation);
      setNewTranslation({ translation: '', context_notes: '' });
      setIsAddingTranslation(false);
      await loadEntity(); // Reload to get updated translations
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to add translation');
    }
  };

  const handleUpdateTranslation = async (translationId: string) => {
    if (!editTranslation.translation?.trim()) return;
    
    try {
      await updateTranslation(translationId, editTranslation);
      setEditingTranslation(null);
      setEditTranslation({ translation: '', context_notes: '' });
      await loadEntity(); // Reload to get updated translations
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to update translation');
    }
  };

  const handleDeleteTranslation = async (translationId: string) => {
    if (!window.confirm('Are you sure you want to delete this translation?')) return;
    
    try {
      await deleteTranslation(translationId);
      await loadEntity(); // Reload to get updated translations
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to delete translation');
    }
  };

  const startEditingTranslation = (translation: TranslationResponse) => {
    setEditingTranslation(translation.id);
    setEditTranslation({
      translation: translation.translation,
      context_notes: translation.context_notes || ''
    });
  };

  const cancelEditing = () => {
    setEditingTranslation(null);
    setEditTranslation({ translation: '', context_notes: '' });
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString();
  };

  const getDifficultyColor = (difficulty: number) => {
    if (difficulty <= 3) return 'easy';
    if (difficulty <= 6) return 'medium';
    if (difficulty <= 8) return 'hard';
    return 'expert';
  };

  const getDifficultyLabel = (difficulty: number) => {
    if (difficulty <= 3) return 'Easy';
    if (difficulty <= 6) return 'Medium';
    if (difficulty <= 8) return 'Hard';
    return 'Expert';
  };

  if (loading) {
    return (
      <div className="entity-detail-container">
        <div className="loading">Loading entity details...</div>
      </div>
    );
  }

  if (!entity) {
    return (
      <div className="entity-detail-container">
        <div className="error-state">
          <h3>Entity not found</h3>
          <p>The requested entity could not be found.</p>
          <Link to="/entities" className="back-button">← Back to Entity Dashboard</Link>
        </div>
      </div>
    );
  }

  return (
    <div className="entity-detail-container">
      {/* Header */}
      <div className="detail-header">
        <div className="header-content">
          <h2>Entity Details</h2>
          <div className="header-actions">
            <Link to="/entities" className="back-button">← Back to Dashboard</Link>
          </div>
        </div>
      </div>

      {/* Error Display */}
      {error && (
        <div className="error-message">
          <strong>Error:</strong> {error}
          <button onClick={() => setError(null)}>×</button>
        </div>
      )}

      {/* Entity Information */}
      <div className="entity-info-card">
        <div className="entity-header">
          <h3 className="entity-text">{entity.text}</h3>
          <div className="entity-badges">
            <span className="entity-type-badge">{entity.type}</span>
            <span className={`difficulty-badge ${getDifficultyColor(entity.base_difficulty)}`}>
              {getDifficultyLabel(entity.base_difficulty)} ({entity.base_difficulty}/10)
            </span>
          </div>
        </div>
        
        <div className="entity-stats">
          <div className="stat-item">
            <span className="stat-label">Occurrences:</span>
            <span className="stat-value">{entity.occurrence_count}</span>
          </div>
          <div className="stat-item">
            <span className="stat-label">Translations:</span>
            <span className="stat-value">{entity.translations.length}</span>
          </div>
          <div className="stat-item">
            <span className="stat-label">Created:</span>
            <span className="stat-value">{formatDate(entity.created_at)}</span>
          </div>
          {entity.updated_at && (
            <div className="stat-item">
              <span className="stat-label">Last Updated:</span>
              <span className="stat-value">{formatDate(entity.updated_at)}</span>
            </div>
          )}
        </div>
      </div>

      {/* Translations Section */}
      <div className="translations-section">
        <div className="section-header">
          <h3>Patient-Friendly Translations</h3>
          <button 
            onClick={() => setIsAddingTranslation(true)}
            className="add-translation-button"
            disabled={isAddingTranslation}
          >
            + Add Translation
          </button>
        </div>

        {/* Add Translation Form */}
        {isAddingTranslation && (
          <div className="translation-form">
            <h4>Add New Translation</h4>
            <div className="form-group">
              <label htmlFor="new-translation">Patient-Friendly Translation:</label>
              <textarea
                id="new-translation"
                value={newTranslation.translation}
                onChange={(e) => setNewTranslation(prev => ({ ...prev, translation: e.target.value }))}
                placeholder="Enter a patient-friendly explanation..."
                rows={3}
                className="translation-textarea"
              />
            </div>
            <div className="form-group">
              <label htmlFor="new-context">Context Notes (optional):</label>
              <input
                type="text"
                id="new-context"
                value={newTranslation.context_notes}
                onChange={(e) => setNewTranslation(prev => ({ ...prev, context_notes: e.target.value }))}
                placeholder="When to use this translation..."
                className="context-input"
              />
            </div>
            <div className="form-actions">
              <button 
                onClick={handleAddTranslation}
                className="save-button"
                disabled={!newTranslation.translation.trim()}
              >
                Save Translation
              </button>
              <button 
                onClick={() => {
                  setIsAddingTranslation(false);
                  setNewTranslation({ translation: '', context_notes: '' });
                }}
                className="cancel-button"
              >
                Cancel
              </button>
            </div>
          </div>
        )}

        {/* Translations List */}
        <div className="translations-list">
          {entity.translations.length === 0 ? (
            <div className="empty-translations">
              <div className="empty-icon">🌐</div>
              <h4>No translations yet</h4>
              <p>Add patient-friendly translations to help explain this medical term.</p>
            </div>
          ) : (
            entity.translations.map((translation) => (
              <div key={translation.id} className="translation-item">
                {editingTranslation === translation.id ? (
                  // Edit Form
                  <div className="translation-edit-form">
                    <div className="form-group">
                      <label>Translation:</label>
                      <textarea
                        value={editTranslation.translation}
                        onChange={(e) => setEditTranslation(prev => ({ ...prev, translation: e.target.value }))}
                        rows={3}
                        className="translation-textarea"
                      />
                    </div>
                    <div className="form-group">
                      <label>Context Notes:</label>
                      <input
                        type="text"
                        value={editTranslation.context_notes}
                        onChange={(e) => setEditTranslation(prev => ({ ...prev, context_notes: e.target.value }))}
                        className="context-input"
                      />
                    </div>
                    <div className="form-actions">
                      <button 
                        onClick={() => handleUpdateTranslation(translation.id)}
                        className="save-button"
                        disabled={!editTranslation.translation?.trim()}
                      >
                        Save Changes
                      </button>
                      <button onClick={cancelEditing} className="cancel-button">
                        Cancel
                      </button>
                    </div>
                  </div>
                ) : (
                  // Display View
                  <div className="translation-content">
                    <div className="translation-text">
                      "{translation.translation}"
                    </div>
                    {translation.context_notes && (
                      <div className="translation-context">
                        <strong>Context:</strong> {translation.context_notes}
                      </div>
                    )}
                    <div className="translation-meta">
                      <span className="usage-count">Used {translation.usage_count} times</span>
                      <span className="created-date">Created {formatDate(translation.created_at)}</span>
                    </div>
                    <div className="translation-actions">
                      <button 
                        onClick={() => startEditingTranslation(translation)}
                        className="edit-button"
                      >
                        ✏️ Edit
                      </button>
                      <button 
                        onClick={() => handleDeleteTranslation(translation.id)}
                        className="delete-button"
                      >
                        🗑️ Delete
                      </button>
                    </div>
                  </div>
                )}
              </div>
            ))
          )}
        </div>
      </div>

      {/* Usage Information */}
      <div className="usage-info-card">
        <h3>Usage Information</h3>
        <div className="usage-details">
          <p>
            This entity appears <strong>{entity.occurrence_count}</strong> times in the medical reports database.
            It has a difficulty rating of <strong>{entity.base_difficulty}/10</strong>, making it{' '}
            <span className={`difficulty-text ${getDifficultyColor(entity.base_difficulty)}`}>
              {getDifficultyLabel(entity.base_difficulty).toLowerCase()}
            </span> for patients to understand.
          </p>
          {entity.translations.length > 0 ? (
            <p>
              There {entity.translations.length === 1 ? 'is' : 'are'}{' '}
              <strong>{entity.translations.length}</strong> patient-friendly translation
              {entity.translations.length === 1 ? '' : 's'} available for this term.
            </p>
          ) : (
            <p className="no-translations-note">
              ⚠️ No patient-friendly translations are available yet. Consider adding one to help patients better understand this medical term.
            </p>
          )}
        </div>
      </div>
    </div>
  );
};

export default EntityDetail;