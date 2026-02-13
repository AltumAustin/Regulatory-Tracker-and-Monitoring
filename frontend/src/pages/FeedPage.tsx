import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { fetchItems } from '../services/api';
import type { ItemFilters } from '../types';

const SOURCES = [
  'federal_register', 'congress', 'regulations_gov', 'legiscan',
  'sec_edgar', 'eurlex', 'uk_gov', 'nist', 'courtlistener', 'manual',
];

const VERTICALS = ['ai_infrastructure', 'autonomous_systems', 'both', 'tangential'];
const URGENCIES = ['immediate', 'monitor', 'background'];
const STATUSES = ['new', 'reviewed', 'flagged', 'archived'];
const ACTION_TYPES = [
  'proposed_rule', 'final_rule', 'legislation', 'guidance',
  'enforcement', 'litigation', 'standard', 'comment_period', 'executive_action', 'other',
];

function getScoreBadgeClass(score: number | null): string {
  if (!score) return 'badge badge-score';
  if (score >= 8) return 'badge badge-score-high';
  if (score >= 5) return 'badge badge-score-medium';
  return 'badge badge-score';
}

function getUrgencyBadgeClass(urgency: string | null): string {
  if (!urgency) return 'badge';
  return `badge badge-${urgency}`;
}

function getStatusBadgeClass(status: string): string {
  return `badge badge-status-${status}`;
}

function formatVertical(v: string | null): string {
  if (!v) return '';
  return v.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
}

export default function FeedPage() {
  const [filters, setFilters] = useState<ItemFilters>({ page: 1, page_size: 25 });
  const [searchInput, setSearchInput] = useState('');

  const { data, isLoading } = useQuery({
    queryKey: ['items', filters],
    queryFn: () => fetchItems(filters),
  });

  const updateFilter = (key: keyof ItemFilters, value: string | number | undefined) => {
    setFilters(prev => ({ ...prev, [key]: value || undefined, page: 1 }));
  };

  const handleSearch = () => {
    updateFilter('search', searchInput || undefined);
  };

  const totalPages = data ? Math.ceil(data.total / data.page_size) : 0;

  return (
    <div>
      <div className="page-header">
        <h2>Regulatory Feed</h2>
        <p>{data ? `${data.total} items tracked` : 'Loading...'}</p>
      </div>

      <div className="filters-bar">
        <input
          type="text"
          placeholder="Search items..."
          value={searchInput}
          onChange={e => setSearchInput(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && handleSearch()}
        />
        <button className="btn btn-sm" onClick={handleSearch}>Search</button>

        <select value={filters.source || ''} onChange={e => updateFilter('source', e.target.value)}>
          <option value="">All Sources</option>
          {SOURCES.map(s => <option key={s} value={s}>{s.replace(/_/g, ' ')}</option>)}
        </select>

        <select value={filters.vertical || ''} onChange={e => updateFilter('vertical', e.target.value)}>
          <option value="">All Verticals</option>
          {VERTICALS.map(v => <option key={v} value={v}>{formatVertical(v)}</option>)}
        </select>

        <select value={filters.urgency || ''} onChange={e => updateFilter('urgency', e.target.value)}>
          <option value="">All Urgency</option>
          {URGENCIES.map(u => <option key={u} value={u}>{u}</option>)}
        </select>

        <select value={filters.status || ''} onChange={e => updateFilter('status', e.target.value)}>
          <option value="">All Status</option>
          {STATUSES.map(s => <option key={s} value={s}>{s}</option>)}
        </select>

        <select value={filters.action_type || ''} onChange={e => updateFilter('action_type', e.target.value)}>
          <option value="">All Types</option>
          {ACTION_TYPES.map(a => <option key={a} value={a}>{a.replace(/_/g, ' ')}</option>)}
        </select>

        <select value={String(filters.min_relevance || '')} onChange={e => updateFilter('min_relevance', e.target.value ? Number(e.target.value) : undefined)}>
          <option value="">Min Score</option>
          {[3, 5, 7, 8, 9].map(n => <option key={n} value={n}>{n}+</option>)}
        </select>

        <input type="date" value={filters.date_from || ''} onChange={e => updateFilter('date_from', e.target.value)} />
        <input type="date" value={filters.date_to || ''} onChange={e => updateFilter('date_to', e.target.value)} />
      </div>

      {isLoading ? (
        <div className="loading">Loading items...</div>
      ) : data?.items.length === 0 ? (
        <div className="empty-state">No items match your filters.</div>
      ) : (
        <>
          {data?.items.map(item => (
            <div key={item.id} className="card">
              <div className="card-header">
                <div className="card-title">
                  <Link to={`/items/${item.id}`}>{item.title}</Link>
                </div>
                <div style={{ display: 'flex', gap: 6, flexShrink: 0 }}>
                  <span className={getScoreBadgeClass(item.relevance_score)}>
                    {item.relevance_score ?? '?'}/10
                  </span>
                  {item.urgency && (
                    <span className={getUrgencyBadgeClass(item.urgency)}>{item.urgency}</span>
                  )}
                  <span className={getStatusBadgeClass(item.status)}>{item.status}</span>
                </div>
              </div>
              <div className="card-meta">
                <span>{item.source_name.replace(/_/g, ' ')}</span>
                <span>{item.published_date || 'No date'}</span>
                {item.primary_vertical && (
                  <span className="badge badge-vertical">{formatVertical(item.primary_vertical)}</span>
                )}
                {item.action_type && <span>{item.action_type.replace(/_/g, ' ')}</span>}
              </div>
              {item.client_impact_summary && (
                <div className="card-body">
                  {item.client_impact_summary.length > 300
                    ? item.client_impact_summary.slice(0, 300) + '...'
                    : item.client_impact_summary}
                </div>
              )}
              {item.sub_categories.length > 0 && (
                <div style={{ marginTop: 8, display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                  {item.sub_categories.map(sc => (
                    <span key={sc.id} className="badge" style={{ background: '#f1f5f9', color: '#475569' }}>
                      {sc.name.replace(/_/g, ' ')}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}

          {totalPages > 1 && (
            <div className="pagination">
              <button
                className="btn btn-sm"
                disabled={filters.page === 1}
                onClick={() => setFilters(prev => ({ ...prev, page: (prev.page || 1) - 1 }))}
              >
                Previous
              </button>
              <span style={{ padding: '4px 8px', fontSize: 13, color: 'var(--text-secondary)' }}>
                Page {filters.page || 1} of {totalPages}
              </span>
              <button
                className="btn btn-sm"
                disabled={(filters.page || 1) >= totalPages}
                onClick={() => setFilters(prev => ({ ...prev, page: (prev.page || 1) + 1 }))}
              >
                Next
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
