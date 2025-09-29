import React, { useState, useEffect } from 'react';
import { useParams, Link } from 'react-router-dom';
import { 
  getReport, 
  translateReport, 
  getTranslationPrompt, 
  getTranslationStatus,
  updateEntityTranslations,
  RadiologyReport, 
  TranslationResult, 
  Finding
} from '../services/api';
import PromptEditor from './PromptEditor';
import './TranslationViewer.css';

type TranslationPhase = 'loading' | 'preview' | 'existing' | 'translating' | 'completed' | 'retranslate';

interface TranslationState {
  hasTranslation: boolean;
  translationMetadata?: any;
  defaultPrompt?: string;
  currentPrompt?: string;
}

const TranslationViewer: React.FC = () => {
  const { reportId } = useParams<{ reportId: string }>();
  const [report, setReport] = useState<RadiologyReport | null>(null);
  const [translation, setTranslation] = useState<TranslationResult | null>(null);
  const [phase, setPhase] = useState<TranslationPhase>('loading');
  const [error, setError] = useState<string | null>(null);
  const [selectedRegion, setSelectedRegion] = useState<string | null>(null);
  const [translationState, setTranslationState] = useState<TranslationState>({
    hasTranslation: false
  });
  const [customPrompt, setCustomPrompt] = useState<string>('');
  const [translating, setTranslating] = useState(false);
  const [showPromptModal, setShowPromptModal] = useState(false);

  const [entityTranslations, setEntityTranslations] = useState<Record<string, string>>({});
  const [originalEntityTranslations, setOriginalEntityTranslations] = useState<Record<string, string>>({});
  const [translationUpdateMessage, setTranslationUpdateMessage] = useState<string | null>(null);
  const [translationUpdateError, setTranslationUpdateError] = useState<string | null>(null);
  const [updatingEntityTranslations, setUpdatingEntityTranslations] = useState(false);

  useEffect(() => {
    if (reportId) {
      loadReportData(reportId);
    }
  }, [reportId]);

  useEffect(() => {
    if (translation?.entity_translations) {
      setEntityTranslations({ ...translation.entity_translations });
      setOriginalEntityTranslations({ ...translation.entity_translations });
    } else {
      setEntityTranslations({});
      setOriginalEntityTranslations({});
    }
  }, [translation]);

  const loadReportData = async (id: string) => {
    try {
      setPhase('loading');
      setError(null);
      
      // Load the report first
      const reportData = await getReport(id);
      setReport(reportData);
      
      // Set the first region as selected by default
      if (reportData.findings) {
        const regions = Object.keys(reportData.findings);
        if (regions.length > 0) {
          setSelectedRegion(regions[0]);
        }
      }
      
      // Check translation status
      const [statusData, promptData] = await Promise.all([
        getTranslationStatus(id),
        getTranslationPrompt(id)
      ]);
      
      setTranslationState({
        hasTranslation: statusData.has_translation,
        translationMetadata: statusData.translation_metadata,
        defaultPrompt: promptData.batch_prompt
      });
      
      setCustomPrompt(promptData.batch_prompt);
      
      if (statusData.has_translation) {
        // Load existing translation
        const existingTranslation = await translateReport(id);
        setTranslation(existingTranslation);
        setPhase('existing');
      } else {
        // Show preview mode
        setPhase('preview');
      }
      
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load report data');
      setPhase('preview'); // Fallback to preview mode
    }
  };

  const handleStartTranslation = async () => {
    if (!reportId) return;
    
    try {
      setPhase('translating');
      setTranslating(true);
      setError(null);
      
      const useCustomPrompt = customPrompt !== translationState.defaultPrompt;
      const translationData = await translateReport(
        reportId, 
        useCustomPrompt ? customPrompt : undefined, 
        false
      );
      
      if (!translationData.success) {
        throw new Error(translationData.error_message || 'Translation failed');
      }
      
      setTranslation(translationData);
      setPhase('completed');
      
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Translation failed');
      setPhase('preview');
    } finally {
      setTranslating(false);
    }
  };

  const handleRetranslate = async () => {
    if (!reportId) return;
    
    try {
      setPhase('translating');
      setTranslating(true);
      setError(null);
      
      const useCustomPrompt = customPrompt !== translationState.defaultPrompt;
      const translationData = await translateReport(
        reportId, 
        useCustomPrompt ? customPrompt : undefined, 
        true // Force retranslation
      );
      
      if (!translationData.success) {
        throw new Error(translationData.error_message || 'Translation failed');
      }
      
      setTranslation(translationData);
      setPhase('completed');
      
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Re-translation failed');
      setPhase('retranslate');
    } finally {
      setTranslating(false);
    }
  };

  const handleEditPrompt = () => {
    setShowPromptModal(true);
  };

  const handleEntityTranslationChange = (entityText: string, value: string) => {
    setEntityTranslations((prev) => ({
      ...prev,
      [entityText]: value,
    }));
  };

  const handleRevertEntityTranslation = (entityText: string) => {
    setEntityTranslations((prev) => ({
      ...prev,
      [entityText]: originalEntityTranslations[entityText] ?? '',
    }));
  };

  const handleResetEntityTranslations = () => {
    setEntityTranslations({ ...originalEntityTranslations });
    setTranslationUpdateMessage(null);
    setTranslationUpdateError(null);
  };

  const handleSaveEntityTranslations = async () => {
    const entries = Object.entries(entityTranslations);
    if (!entries.length) {
      setTranslationUpdateMessage('No entity translations available to update.');
      setTranslationUpdateError(null);
      return;
    }

    const updates: Record<string, string> = {};
    const invalidEntities: string[] = [];

    entries.forEach(([entityText, value]) => {
      const currentValue = (value ?? '').trim();
      const originalValue = (originalEntityTranslations[entityText] ?? '').trim();

      if (currentValue.length === 0) {
        if (originalValue.length > 0) {
          invalidEntities.push(entityText);
        }
        return;
      }

      if (currentValue !== originalValue) {
        updates[entityText] = currentValue;
      }
    });

    if (invalidEntities.length > 0) {
      setTranslationUpdateError(`Add a translation for: ${invalidEntities.join(', ')}`);
      setTranslationUpdateMessage(null);
      return;
    }

    if (Object.keys(updates).length === 0) {
      setTranslationUpdateMessage('No changes to save.');
      setTranslationUpdateError(null);
      return;
    }

    try {
      setUpdatingEntityTranslations(true);
      setTranslationUpdateError(null);

      const result = await updateEntityTranslations({
        entity_translations: updates,
      });

      setOriginalEntityTranslations((prev) => ({ ...prev, ...updates }));
      setEntityTranslations((prev) => {
        const next = { ...prev };
        Object.entries(updates).forEach(([key, val]) => {
          next[key] = val;
        });
        return next;
      });
      setTranslation((prev) => {
        if (!prev) return prev;
        return {
          ...prev,
          entity_translations: {
            ...(prev.entity_translations ?? {}),
            ...updates,
          },
        };
      });

      const summaryParts: string[] = [];
      if (result.entities_updated) {
        summaryParts.push(`${result.entities_updated} updated`);
      }
      if (result.entities_created) {
        summaryParts.push(`${result.entities_created} new`);
      }
      const summary = summaryParts.length > 0 ? summaryParts.join(', ') : 'no records changed';
      setTranslationUpdateMessage(`Translations saved (${summary}).`);
      setTranslationUpdateError(result.errors && result.errors.length ? result.errors.join(' | ') : null);
    } catch (err: any) {
      const message = err.response?.data?.detail || err.message || 'Failed to update translations';
      setTranslationUpdateError(message);
      setTranslationUpdateMessage(null);
    } finally {
      setUpdatingEntityTranslations(false);
    }
  };

  const renderPreviewMode = () => {
    if (!report) return null;

    return (
      <div className="translation-preview">
        <div className="preview-content">
          <div className="findings-preview">
            <h2>Medical Findings to Translate</h2>
            <div className="findings-summary">
              {Object.entries(report.findings).map(([region, findings]) => (
                <div key={region} className="region-summary">
                  <h3>{region.toUpperCase()}</h3>
                  <p>{findings.length} finding{findings.length !== 1 ? 's' : ''}</p>
                  <ul className="findings-list">
                    {findings.slice(0, 3).map((finding: Finding, index) => (
                      <li key={index} className="normal">
                        <strong>{finding.sub_region || finding.body_part || 'Finding'}:</strong> {finding.description.substring(0, 100)}...
                      </li>
                    ))}
                    {findings.length > 3 && <li className="more">...and {findings.length - 3} more</li>}
                  </ul>
                </div>
              ))}
            </div>
          </div>
          
          <PromptEditor
            defaultPrompt={translationState.defaultPrompt || ''}
            onPromptChange={setCustomPrompt}
          />
          
          <div className="preview-actions">
            <button 
              onClick={handleStartTranslation} 
              className="start-translation-btn"
              disabled={translating}
            >
              {translating ? 'Translating...' : 'Start Translation'}
            </button>
          </div>
        </div>
      </div>
    );
  };

  const renderExistingTranslation = () => {
    if (!translation || !translationState.translationMetadata) return null;

    const metadata = translationState.translationMetadata;
    const translationDate = new Date(metadata.translation_timestamp).toLocaleString();

    return (
      <div className="existing-translation">
        <div className="translation-header">
          <div className="translation-info">
            <h2>Translation Available</h2>
            <div className="translation-metadata">
              <span className="translation-date">Translated: {translationDate}</span>
              <span className="translation-provider">Provider: {metadata.llm_provider_used}</span>
              <span className="prompt-version">Prompt: {metadata.prompt_version}</span>
            </div>
          </div>
          <div className="translation-actions">
            <button 
              onClick={handleEditPrompt} 
              className="edit-prompt-btn"
            >
              Edit Prompt & Re-translate
            </button>
          </div>
        </div>
        {renderRetranslateButton()}
        {renderComparisonView()}
      </div>
    );
  };

  const renderEntityTranslationsEditor = () => {
    if (!translation) return null;

    const entries = Object.entries(entityTranslations);
    if (!entries.length) {
      return null;
    }

    const sortedEntries = [...entries].sort((a, b) => a[0].localeCompare(b[0]));
    const changedEntries = sortedEntries.filter(([entityText, value]) => (value ?? '').trim() !== (originalEntityTranslations[entityText] ?? '').trim());
    const pendingChangeCount = changedEntries.length;
    const hasPendingChanges = pendingChangeCount > 0;

    return (
      <div className="entity-translation-editor">
        <div className="entity-translation-header">
          <div>
            <h2>Entity Translation Glossary</h2>
            <p className="entity-translation-subtitle">
              Adjust reusable terminology saved for future translations.
            </p>
          </div>
          <div className="entity-translation-status">
            {hasPendingChanges ? (
              <span className="pending-changes">
                {pendingChangeCount} pending change{pendingChangeCount === 1 ? '' : 's'}
              </span>
            ) : (
              <span className="pending-changes resolved">All changes saved</span>
            )}
          </div>
        </div>

        {translationUpdateMessage && (
          <div className="entity-translation-alert success">
            {translationUpdateMessage}
          </div>
        )}
        {translationUpdateError && (
          <div className="entity-translation-alert error">
            {translationUpdateError}
          </div>
        )}

        <div className="entity-translation-list">
          {sortedEntries.map(([entityText, value]) => {
            const currentValue = value ?? '';
            const savedValue = (originalEntityTranslations[entityText] ?? '').trim();
            const isDirty = currentValue.trim() !== savedValue;

            return (
              <div key={entityText} className={`entity-translation-row${isDirty ? ' dirty' : ''}`}>
                <div className="entity-translation-term">
                  <span className="entity-token">{entityText}</span>
                  {isDirty && <span className="entity-dirty-indicator">Edited</span>}
                </div>
                <textarea
                  className="entity-translation-input"
                  value={currentValue}
                  onChange={(event) => handleEntityTranslationChange(entityText, event.target.value)}
                  rows={2}
                  disabled={updatingEntityTranslations}
                />
                <div className="entity-translation-row-footer">
                  <span className="entity-translation-original">Saved value: {savedValue || 'Not set'}</span>
                  {isDirty && (
                    <button
                      type="button"
                      className="entity-translation-revert"
                      onClick={() => handleRevertEntityTranslation(entityText)}
                      disabled={updatingEntityTranslations}
                    >
                      Revert
                    </button>
                  )}
                </div>
              </div>
            );
          })}
        </div>

        <div className="entity-translation-actions">
          <button
            className="entity-translation-save"
            onClick={handleSaveEntityTranslations}
            disabled={!hasPendingChanges || updatingEntityTranslations}
            type="button"
          >
            {updatingEntityTranslations ? 'Saving...' : 'Save translation changes'}
          </button>
          <button
            className="entity-translation-reset"
            onClick={handleResetEntityTranslations}
            disabled={!hasPendingChanges || updatingEntityTranslations}
            type="button"
          >
            Discard changes
          </button>
        </div>
      </div>
    );
  };

  const renderRetranslateButton = () => {
    if (!translationState.defaultPrompt) return null;

    const isCustomPrompt = customPrompt !== translationState.defaultPrompt;

    return (
      <div className="retranslate-section">
        <button 
          onClick={handleEditPrompt} 
          className="retranslate-btn"
          title="Modify translation prompt and re-translate"
        >
          Re-translate
          {isCustomPrompt && <span className="custom-indicator">Custom</span>}
        </button>
        <p className="retranslate-description">
          {isCustomPrompt 
            ? 'Using custom translation prompt' 
            : 'Click to modify translation prompt and re-translate findings'}
        </p>
      </div>
    );
  };

  const handlePromptModalSave = async (newPrompt: string) => {
    if (!report || !reportId) return;

    try {
      setTranslating(true);
      setShowPromptModal(false);
      setCustomPrompt(newPrompt);
      
      const result = await translateReport(reportId, newPrompt);
      setTranslation(result);
      setPhase('completed');
    } catch (error) {
      console.error('Translation failed:', error);
      setError('Failed to translate report. Please try again.');
    } finally {
      setTranslating(false);
    }
  };

  const handlePromptModalCancel = () => {
    setShowPromptModal(false);
  };

  const renderPromptEditModal = () => {
    if (!showPromptModal || !translationState.defaultPrompt) return null;

    return (
      <div className="modal-overlay" onClick={handlePromptModalCancel}>
        <div className="modal-content" onClick={(e) => e.stopPropagation()}>
          <div className="modal-header">
            <h2>Edit Translation Prompt</h2>
            <button 
              className="modal-close-btn" 
              onClick={handlePromptModalCancel}
              title="Close"
            >
              ×
            </button>
          </div>
          <div className="modal-body">
            <p className="modal-description">
              Modify the prompt below to customize how medical findings are translated into patient-friendly language.
            </p>
            <PromptEditor
              defaultPrompt={customPrompt || translationState.defaultPrompt || ''}
              onPromptChange={setCustomPrompt}
              disabled={translating}
            />
            <div className="modal-actions">
              <button 
                className="modal-cancel-btn" 
                onClick={handlePromptModalCancel}
                disabled={translating}
              >
                Cancel
              </button>
              <button 
                className="modal-save-btn" 
                onClick={() => handlePromptModalSave(customPrompt || translationState.defaultPrompt || '')}
                disabled={translating}
              >
                {translating ? 'Re-translating...' : 'Re-translate'}
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  };

  const renderRetranslateMode = () => {
    if (!report) return null;

    return (
      <div className="retranslate-mode">
        <div className="retranslate-header">
          <h2>Re-translate with Custom Prompt</h2>
          <p>Modify the prompt below and click "Re-translate" to generate new translations.</p>
        </div>
        
        {translating && (
          <div className="translation-progress">
            <div className="progress-header">
              <div className="loading-spinner small"></div>
              <h3>Re-translating Report</h3>
            </div>
            <div className="progress-steps">
              <div className="progress-step active">
                <div className="step-indicator">1</div>
                <span>Processing custom prompt</span>
              </div>
              <div className="progress-step active">
                <div className="step-indicator">2</div>
                <span>Analyzing medical findings</span>
              </div>
              <div className="progress-step active">
                <div className="step-indicator">3</div>
                <span>Generating patient-friendly translations</span>
              </div>
              <div className="progress-step">
                <div className="step-indicator">4</div>
                <span>Finalizing results</span>
              </div>
            </div>
            <div className="progress-message">
              <p>This may take 30-60 seconds depending on the complexity of your medical report...</p>
            </div>
          </div>
        )}
        
        <PromptEditor
          defaultPrompt={translationState.defaultPrompt || ''}
          onPromptChange={setCustomPrompt}
          disabled={translating}
        />
        
        <div className="retranslate-actions">
          <button 
            onClick={() => setPhase('existing')} 
            className="cancel-btn"
            disabled={translating}
          >
            Cancel
          </button>
          <button 
            onClick={handleRetranslate} 
            className="retranslate-btn"
            disabled={translating}
          >
            {translating ? (
              <>
                <div className="loading-spinner small inline"></div>
                Re-translating...
              </>
            ) : (
              'Re-translate'
            )}
          </button>
        </div>
        
        {translation && !translating && (
          <div className="previous-translation">
            <h3>Previous Translation (for comparison)</h3>
            {renderComparisonView()}
          </div>
        )}
      </div>
    );
  };

  const renderComparisonView = () => {
    if (!report || !translation || !selectedRegion) return null;
    
    // Check if translation has the expected structure
    if (!translation.translated_findings || typeof translation.translated_findings !== 'object') {
      console.error('Invalid translation structure:', translation);
      return (
        <div className="error-container">
          <p>Invalid translation data received. Please try again.</p>
        </div>
      );
    }

    const originalFindings = report.findings[selectedRegion] || [];
    const translatedFindings = translation.translated_findings[selectedRegion] || [];

    // Pair original findings with their translations
    const pairedFindings = originalFindings.map((originalFinding: Finding, index: number) => {
      const translatedFinding = translatedFindings[index] || null;
      return {
        original: originalFinding,
        translated: translatedFinding,
        index
      };
    });

    return (
      <div className="comparison-container">
        <div className="comparison-header">
          <h3>Original Medical Report ↔ Patient-Friendly Translation</h3>
          <p className="comparison-subtitle">
            Each finding below shows the original medical text on the left and its translation on the right
          </p>
        </div>
        
        <div className="paired-findings">
          {pairedFindings.map(({ original, translated, index }) => (
            <div key={index} className="finding-pair">
              <div className="pair-number">
                <span className="finding-number">{index + 1}</span>
              </div>
              
              <div className="finding-comparison">
                {/* Original Finding */}
                <div className="original-finding">
                  <div className="finding-label">
                    <span className="label-text">Medical Report</span>
                    <div className="finding-badges">
                    </div>
                  </div>
                  <div className="finding-content">
                    <h4 className="finding-title">{original.sub_region || original.body_part || 'Finding'}</h4>
                    <p className="finding-text">{original.description}</p>
                    {original.measurements && original.measurements.length > 0 && (
                      <div className="measurements">
                        <strong>Measurements:</strong>
                        <ul>
                          {original.measurements.map((m, i) => (
                            <li key={i}>{m}</li>
                          ))}
                        </ul>
                      </div>
                    )}
                  </div>
                </div>

                {/* Translation Arrow */}
                <div className="translation-arrow">
                  <span className="arrow-icon">→</span>
                  <span className="arrow-text">translates to</span>
                </div>

                {/* Translated Finding */}
                <div className="translated-finding">
                  <div className="finding-label">
                    <span className="label-text">Patient-Friendly</span>
                    {translated?.confidence && (
                      <span className="confidence">
                        {(translated.confidence * 100).toFixed(0)}% confidence
                      </span>
                    )}
                  </div>
                  <div className="finding-content">
                    {translated ? (
                      <>
                        <h4 className="finding-title">What This Means</h4>
                        <p className="translated-text">{translated.patient_friendly_description}</p>
                        
                        {translated.key_points && translated.key_points.length > 0 && (
                          <div className="key-points">
                            <strong>Key Points:</strong>
                            <ul>
                              {translated.key_points.map((point, i) => (
                                <li key={i}>{point}</li>
                              ))}
                            </ul>
                          </div>
                        )}
                        
                      </>
                    ) : (
                      <div className="no-translation">
                        <p>Translation not available for this finding</p>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    );
  };

  const renderImpressions = () => {
    const impressions = report?.impression || report?.impressions || [];
    if (!impressions.length) return null;

    return (
      <div className="impressions-section">
        <h2>Report Summary & Recommendations</h2>
        <div className="impressions-grid">
          <div className="original-impressions">
            <h3>Medical Summary</h3>
            <ol>
              {impressions.map((item, index) => (
                <li key={item.number || index}>
                  {item.text}
                </li>
              ))}
            </ol>
          </div>
          
          <div className="translated-impressions">
            <h3>What This Means For You</h3>
            <div className="patient-summary">
              <p className="summary-intro">Based on your scan results:</p>
              <ul className="summary-points">
                {impressions.map((item, index) => (
                  <li key={item.number || index}>
                    <div className="summary-item">
                      <span className="item-text">
                        {/* This would ideally be translated too, but for now showing original */}
                        {item.text}
                      </span>
                    </div>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      </div>
    );
  };

  if (phase === 'loading') {
    return (
      <div className="loading-container">
        <div className="loading-spinner"></div>
        <p>Loading report...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="error-container">
        <h2>Error</h2>
        <p>{error}</p>
        <Link to="/" className="back-link">← Back to Dashboard</Link>
      </div>
    );
  }

  if (!report) {
    return (
      <div className="error-container">
        <p>No report found</p>
        <Link to="/" className="back-link">← Back to Dashboard</Link>
      </div>
    );
  }

  return (
    <div className="translation-viewer">
      <div className="viewer-header">
        <Link to="/" className="back-link">← Back to Dashboard</Link>
        <h1>Report Translation</h1>
        <Link to={`/report/${reportId}`} className="view-original">View Original Report</Link>
      </div>

      <div className="patient-info-bar">
        <span><strong>Patient:</strong> {report.patient.name || 'N/A'}</span>
        <span><strong>Exam Date:</strong> {report.exam.date || 'N/A'}</span>
        <span><strong>Exam Type:</strong> {report.exam.description || 'N/A'}</span>
      </div>

      {phase === 'translating' && (
        <div className="translating-banner">
          <div className="translation-progress-banner">
            <div className="progress-header">
              <div className="loading-spinner small"></div>
              <h3>Translating Report</h3>
            </div>
            <div className="progress-bar-container">
              <div className="progress-bar">
                <div className="progress-fill"></div>
              </div>
            </div>
            <div className="progress-text">
              <p>Converting medical findings into patient-friendly language...</p>
              <span className="progress-time">This usually takes 30-60 seconds</span>
            </div>
          </div>
        </div>
      )}

      {error && (
        <div className="translation-error">
          <p>Error: {error}</p>
        </div>
      )}

      <div className="translation-content">
        {phase === 'preview' && renderPreviewMode()}
        {phase === 'existing' && renderExistingTranslation()}
        {phase === 'retranslate' && renderRetranslateMode()}
        {(phase === 'completed' || (phase === 'existing' && translation)) && (
          <>
            {renderRetranslateButton()}
            {report?.findings && Object.keys(report.findings).length > 0 && (
              <div className="region-selector">
                <h3>Select Body Region:</h3>
                <div className="region-tabs">
                  {Object.keys(report.findings).map((region) => (
                    <button
                      key={region}
                      className={`region-tab ${selectedRegion === region ? 'active' : ''}`}
                      onClick={() => setSelectedRegion(region)}
                    >
                      {region.toUpperCase()}
                      <span className="finding-count">
                        {report.findings[region].length} finding{report.findings[region].length !== 1 ? 's' : ''}
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            )}
            {renderComparisonView()}
            {renderEntityTranslationsEditor()}
            {renderImpressions()}
          </>
        )}
      </div>

      {translation && translation.provider_used && (
        <div className="translation-footer">
          <p>Translation provided by: {translation.provider_used}</p>
          <p className="disclaimer">
            This translation is provided for informational purposes only. 
            Always consult with your healthcare provider for medical advice and interpretation.
          </p>
        </div>
      )}

      {renderPromptEditModal()}
    </div>
  );
};

export default TranslationViewer;