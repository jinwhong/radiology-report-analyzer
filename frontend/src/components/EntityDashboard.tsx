import React, { useState, useEffect } from 'react';
import { Link } from 'react-router-dom';
import { 
  getEntities, 
  getEntityStats, 
  EntityListRequest, 
  EntityListResponse, 
  EntityStatsResponse 
} from '../services/api';
import './EntityDashboard.css';

const EntityDashboard: React.FC = () => {
  const [activeTab, setActiveTab] = useState<'entities' | 'analytics'>('entities');
  const [entities, setEntities] = useState<EntityListResponse | null>(null);
  const [stats, setStats] = useState<EntityStatsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  
  // Filter states
  const [filters, setFilters] = useState<EntityListRequest>({
    page: 1,
    page_size: 20,
    sort_by: 'occurrence_count',
    sort_order: 'desc'
  });
  
  const [searchTerm, setSearchTerm] = useState('');
  const [entityTypeFilter, setEntityTypeFilter] = useState('');
  const [difficultyRange, setDifficultyRange] = useState<[number, number]>([1, 10]);

  useEffect(() => {
    loadData();
  }, []);

  useEffect(() => {
    if (activeTab === 'entities') {
      loadEntities();
    } else {
      loadStats();
    }
  }, [activeTab, filters]);

  const loadData = async () => {
    setLoading(true);
    try {
      if (activeTab === 'entities') {
        await loadEntities();
      } else {
        await loadStats();
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load data');
    } finally {
      setLoading(false);
    }
  };

  const loadEntities = async () => {
    try {
      const response = await getEntities(filters);
      setEntities(response);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load entities');
    }
  };

  const loadStats = async () => {
    try {
      const response = await getEntityStats();
      setStats(response);
    } catch (err: any) {
      setError(err.response?.data?.detail || 'Failed to load statistics');
    }
  };

  const handleSearch = () => {
    setFilters(prev => ({
      ...prev,
      search: searchTerm || undefined,
      entity_type: entityTypeFilter || undefined,
      min_difficulty: difficultyRange[0],
      max_difficulty: difficultyRange[1],
      page: 1
    }));
  };

  const handlePageChange = (newPage: number) => {
    setFilters(prev => ({ ...prev, page: newPage }));
  };

  const handleSortChange = (sortBy: string) => {
    setFilters(prev => ({
      ...prev,
      sort_by: sortBy,
      sort_order: prev.sort_by === sortBy && prev.sort_order === 'desc' ? 'asc' : 'desc'
    }));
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

  if (loading) {
    return (
      <div className="entity-dashboard-container">
        <div className="loading">Loading entity dashboard...</div>
      </div>
    );
  }

  return (
    <div className="entity-dashboard-container">
      {/* Header */}
      <div className="dashboard-header">
        <h2>Entity & Translation Management</h2>
        <div className="header-actions">
          <Link to="/" className="back-button">← Back to Reports</Link>
        </div>
      </div>

      {/* Error Display */}
      {error && (
        <div className="error-message">
          <strong>Error:</strong> {error}
          <button onClick={() => setError(null)}>×</button>
        </div>
      )}

      {/* Tab Navigation */}
      <div className="tab-navigation">
        <button 
          className={`tab-button ${activeTab === 'entities' ? 'active' : ''}`}
          onClick={() => setActiveTab('entities')}
        >
          📝 Entity Management
        </button>
        <button 
          className={`tab-button ${activeTab === 'analytics' ? 'active' : ''}`}
          onClick={() => setActiveTab('analytics')}
        >
          📊 Analytics
        </button>
      </div>

      {/* Tab Content */}
      {activeTab === 'entities' && (
        <div className="entities-tab">
          {/* Search and Filters */}
          <div className="search-filters">
            <div className="search-row">
              <input
                type="text"
                placeholder="Search entities..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
                className="search-input"
              />
              <select
                value={entityTypeFilter}
                onChange={(e) => setEntityTypeFilter(e.target.value)}
                className="filter-select"
              >
                <option value="">All Types</option>
                <option value="ImagingTest">Imaging Test</option>
                <option value="ImagingFindings">Imaging Findings</option>
                <option value="BodyPart">Body Part</option>
                <option value="Direction">Direction</option>
                <option value="Disease_Syndrome_Disorder">Disease/Syndrome/Disorder</option>
                <option value="Procedure">Procedure</option>
                <option value="Measurements">Measurements</option>
              </select>
              <button onClick={handleSearch} className="search-button">
                🔍 Search
              </button>
            </div>
            
            <div className="filter-row">
              <label>
                Difficulty Range: {difficultyRange[0]} - {difficultyRange[1]}
                <input
                  type="range"
                  min="1"
                  max="10"
                  value={difficultyRange[0]}
                  onChange={(e) => setDifficultyRange([parseInt(e.target.value), difficultyRange[1]])}
                  className="range-input"
                />
                <input
                  type="range"
                  min="1"
                  max="10"
                  value={difficultyRange[1]}
                  onChange={(e) => setDifficultyRange([difficultyRange[0], parseInt(e.target.value)])}
                  className="range-input"
                />
              </label>
            </div>
          </div>

          {/* Entity Table */}
          {entities && (
            <div className="entity-table-container">
              <div className="table-header">
                <h3>
                  Entities ({entities.total_count} total)
                </h3>
                <div className="table-controls">
                  <select 
                    value={`${filters.sort_by}-${filters.sort_order}`}
                    onChange={(e) => {
                      const [sortBy, sortOrder] = e.target.value.split('-');
                      setFilters(prev => ({ ...prev, sort_by: sortBy, sort_order: sortOrder as 'asc' | 'desc' }));
                    }}
                    className="sort-select"
                  >
                    <option value="occurrence_count-desc">Most Frequent</option>
                    <option value="occurrence_count-asc">Least Frequent</option>
                    <option value="text-asc">A-Z</option>
                    <option value="text-desc">Z-A</option>
                    <option value="base_difficulty-desc">Hardest First</option>
                    <option value="base_difficulty-asc">Easiest First</option>
                    <option value="created_at-desc">Newest First</option>
                    <option value="created_at-asc">Oldest First</option>
                  </select>
                </div>
              </div>

              <div className="entity-table">
                <div className="entity-table-header">
                  <div className="col-text">Entity Text</div>
                  <div className="col-type">Type</div>
                  <div className="col-difficulty">Difficulty</div>
                  <div className="col-count">Occurrences</div>
                  <div className="col-translations">Translations</div>
                  <div className="col-actions">Actions</div>
                </div>

                {entities.entities.map((entity) => (
                  <div key={entity.id} className="entity-row">
                    <div className="col-text">
                      <span className="entity-text">{entity.text}</span>
                    </div>
                    <div className="col-type">
                      <span className="entity-type">{entity.type}</span>
                    </div>
                    <div className="col-difficulty">
                      <span className={`difficulty-badge ${getDifficultyColor(entity.base_difficulty)}`}>
                        {entity.base_difficulty}
                      </span>
                    </div>
                    <div className="col-count">
                      <span className="occurrence-count">{entity.occurrence_count}</span>
                    </div>
                    <div className="col-translations">
                      <span 
                        className="translation-text"
                        title={entity.translation || 'No translation available'}
                      >
                        {entity.translation ? (
                          entity.translation.length > 60 
                            ? `${entity.translation.substring(0, 60)}...`
                            : entity.translation
                        ) : (
                          <span className="no-translation">No translation</span>
                        )}
                      </span>
                    </div>
                    <div className="col-actions">
                      <Link 
                        to={`/entities/${entity.id}`} 
                        className="action-button view"
                        title="View Details"
                      >
                        👁️
                      </Link>
                      <Link 
                        to={`/entities/${entity.id}/translate`} 
                        className="action-button translate"
                        title="Manage Translations"
                      >
                        🌐
                      </Link>
                    </div>
                  </div>
                ))}
              </div>

              {/* Pagination */}
              {entities.total_pages > 1 && (
                <div className="pagination">
                  <button 
                    onClick={() => handlePageChange(entities.page - 1)}
                    disabled={entities.page === 1}
                    className="page-button"
                  >
                    ← Previous
                  </button>
                  
                  <span className="page-info">
                    Page {entities.page} of {entities.total_pages}
                  </span>
                  
                  <button 
                    onClick={() => handlePageChange(entities.page + 1)}
                    disabled={entities.page === entities.total_pages}
                    className="page-button"
                  >
                    Next →
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {/* Analytics Tab */}
      {activeTab === 'analytics' && stats && (
        <div className="analytics-tab">
          <div className="stats-grid">
            {/* Overview Stats */}
            <div className="stat-card">
              <h3>📊 Overview</h3>
              <div className="stat-row">
                <span>Total Entities:</span>
                <span className="stat-value">{stats.total_entities}</span>
              </div>
              <div className="stat-row">
                <span>Total Translations:</span>
                <span className="stat-value">{stats.total_translations}</span>
              </div>
              <div className="stat-row">
                <span>Entities with Translations:</span>
                <span className="stat-value">{stats.entities_with_translations}</span>
              </div>
              <div className="stat-row">
                <span>Translation Coverage:</span>
                <span className="stat-value">
                  {stats.total_entities > 0 
                    ? Math.round((stats.entities_with_translations / stats.total_entities) * 100)
                    : 0}%
                </span>
              </div>
            </div>

            {/* Entity Types */}
            <div className="stat-card">
              <h3>🏷️ Entity Types</h3>
              {Object.entries(stats.entities_by_type).map(([type, count]) => (
                <div key={type} className="stat-row">
                  <span>{type.replace('_', ' ')}:</span>
                  <span className="stat-value">{count}</span>
                </div>
              ))}
            </div>

            {/* Difficulty Distribution */}
            <div className="stat-card">
              <h3>🎯 Difficulty Distribution</h3>
              <div className="difficulty-chart">
                {Object.entries(stats.difficulty_distribution).map(([difficulty, count]) => (
                  <div key={difficulty} className="difficulty-bar">
                    <span className="difficulty-label">Level {difficulty}:</span>
                    <div className="bar-container">
                      <div 
                        className={`bar ${getDifficultyColor(parseInt(difficulty))}`}
                        style={{ 
                          width: `${(count / Math.max(...Object.values(stats.difficulty_distribution))) * 100}%` 
                        }}
                      ></div>
                      <span className="bar-value">{count}</span>
                    </div>
                  </div>
                ))}
              </div>
              <div className="stat-row">
                <span>Average Difficulty:</span>
                <span className="stat-value">{stats.avg_difficulty}</span>
              </div>
            </div>

            {/* Recent Activity */}
            <div className="stat-card">
              <h3>⏰ Recent Activity</h3>
              <div className="stat-row">
                <span>New Entities (7 days):</span>
                <span className="stat-value">{stats.recent_entities_count}</span>
              </div>
            </div>
          </div>

          {/* Top Entities */}
          {stats.top_entities.length > 0 && (
            <div className="top-entities">
              <h3>🔥 Most Frequent Entities</h3>
              <div className="top-entities-list">
                {stats.top_entities.map((entity, index) => (
                  <div key={entity.id} className="top-entity-item">
                    <span className="rank">#{index + 1}</span>
                    <span className="entity-text">{entity.text}</span>
                    <span className="entity-type">({entity.type})</span>
                    <span className="occurrence-count">{entity.occurrence_count} times</span>
                    <Link to={`/entities/${entity.id}`} className="view-link">View</Link>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default EntityDashboard;