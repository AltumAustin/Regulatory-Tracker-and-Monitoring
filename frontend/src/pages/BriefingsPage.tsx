import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Link } from 'react-router-dom';
import { fetchBriefings, fetchItems, createBriefing, publishBriefing } from '../services/api';
import type { RegulatoryItem } from '../types';

export default function BriefingsPage() {
  const queryClient = useQueryClient();
  const [showBuilder, setShowBuilder] = useState(false);
  const [dateStart, setDateStart] = useState('');
  const [dateEnd, setDateEnd] = useState('');
  const [selectedIds, setSelectedIds] = useState<number[]>([]);

  const { data: briefingsData } = useQuery({
    queryKey: ['briefings'],
    queryFn: fetchBriefings,
  });

  const { data: itemsData } = useQuery({
    queryKey: ['items', { min_relevance: 5, page_size: 50 }],
    queryFn: () => fetchItems({ min_relevance: 5, page_size: 50, status: 'new' }),
    enabled: showBuilder,
  });

  const createMutation = useMutation({
    mutationFn: () => createBriefing({
      date_range_start: dateStart,
      date_range_end: dateEnd,
      item_ids: selectedIds,
    }),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['briefings'] });
      setShowBuilder(false);
      setSelectedIds([]);
    },
  });

  const publishMutation = useMutation({
    mutationFn: publishBriefing,
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['briefings'] }),
  });

  const toggleItem = (id: number) => {
    setSelectedIds(prev =>
      prev.includes(id) ? prev.filter(x => x !== id) : [...prev, id]
    );
  };

  return (
    <div>
      <div className="page-header" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
        <div>
          <h2>Briefings</h2>
          <p>Create and manage regulatory intelligence briefings</p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowBuilder(!showBuilder)}>
          {showBuilder ? 'Cancel' : 'New Briefing'}
        </button>
      </div>

      {showBuilder && (
        <div className="card" style={{ marginBottom: 20 }}>
          <h3 style={{ fontSize: 16, marginBottom: 12 }}>Briefing Builder</h3>

          <div style={{ display: 'flex', gap: 16, marginBottom: 16 }}>
            <div className="form-group" style={{ flex: 1 }}>
              <label>Date Range Start</label>
              <input type="date" value={dateStart} onChange={e => setDateStart(e.target.value)} />
            </div>
            <div className="form-group" style={{ flex: 1 }}>
              <label>Date Range End</label>
              <input type="date" value={dateEnd} onChange={e => setDateEnd(e.target.value)} />
            </div>
          </div>

          <h4 style={{ fontSize: 14, marginBottom: 8 }}>
            Select Items ({selectedIds.length} selected)
          </h4>

          {itemsData?.items.map((item: RegulatoryItem) => (
            <div
              key={item.id}
              style={{
                display: 'flex',
                alignItems: 'center',
                gap: 8,
                padding: '6px 0',
                borderBottom: '1px solid var(--border)',
                cursor: 'pointer',
              }}
              onClick={() => toggleItem(item.id)}
            >
              <input
                type="checkbox"
                checked={selectedIds.includes(item.id)}
                onChange={() => toggleItem(item.id)}
              />
              <span style={{ flex: 1, fontSize: 14 }}>{item.title}</span>
              <span className="badge badge-score" style={{ fontSize: 11 }}>
                {item.relevance_score}/10
              </span>
              <span style={{ fontSize: 12, color: 'var(--text-secondary)' }}>
                {item.source_name.replace(/_/g, ' ')}
              </span>
            </div>
          ))}

          <button
            className="btn btn-primary"
            style={{ marginTop: 16 }}
            disabled={!dateStart || !dateEnd || selectedIds.length === 0 || createMutation.isPending}
            onClick={() => createMutation.mutate()}
          >
            {createMutation.isPending ? 'Creating...' : 'Create Briefing'}
          </button>
        </div>
      )}

      {briefingsData?.editions.length === 0 ? (
        <div className="empty-state">No briefings yet. Create your first one above.</div>
      ) : (
        <table className="card" style={{ padding: 0 }}>
          <thead>
            <tr>
              <th>Edition</th>
              <th>Date Range</th>
              <th>Items</th>
              <th>Status</th>
              <th>Created</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {briefingsData?.editions.map(edition => (
              <tr key={edition.id}>
                <td><Link to={`/briefings/${edition.id}`}>#{edition.edition_number}</Link></td>
                <td>{edition.date_range_start} to {edition.date_range_end}</td>
                <td>{edition.items.length}</td>
                <td>
                  <span className={`badge ${edition.published_at ? 'badge-status-reviewed' : 'badge-status-new'}`}>
                    {edition.published_at ? 'Published' : 'Draft'}
                  </span>
                </td>
                <td>{new Date(edition.created_at).toLocaleDateString()}</td>
                <td>
                  {!edition.published_at && (
                    <button
                      className="btn btn-sm btn-primary"
                      onClick={() => publishMutation.mutate(edition.id)}
                    >
                      Publish
                    </button>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </div>
  );
}
