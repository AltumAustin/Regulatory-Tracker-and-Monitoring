import { useState } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ExternalLink } from 'lucide-react';
import { fetchItem, updateItem, addTag, removeTag } from '../services/api';

export default function ItemDetailPage() {
  const { id } = useParams<{ id: string }>();
  const queryClient = useQueryClient();
  const [notes, setNotes] = useState('');
  const [newTag, setNewTag] = useState('');
  const [reviewer, setReviewer] = useState('');

  const { data: item, isLoading } = useQuery({
    queryKey: ['item', id],
    queryFn: () => fetchItem(Number(id)),
    enabled: !!id,
  });

  const updateMutation = useMutation({
    mutationFn: (update: { status?: string; notes?: string; relevance_score?: number; reviewed_by?: string }) =>
      updateItem(Number(id), update),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['item', id] }),
  });

  const addTagMutation = useMutation({
    mutationFn: (tagName: string) => addTag(Number(id), tagName),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['item', id] });
      setNewTag('');
    },
  });

  const removeTagMutation = useMutation({
    mutationFn: (tagName: string) => removeTag(Number(id), tagName),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['item', id] }),
  });

  if (isLoading) return <div className="loading">Loading item...</div>;
  if (!item) return <div className="empty-state">Item not found.</div>;

  return (
    <div>
      <div className="page-header">
        <Link to="/" style={{ fontSize: 13, color: 'var(--text-secondary)' }}>&larr; Back to Feed</Link>
        <h2 style={{ marginTop: 8 }}>{item.title}</h2>
        <div style={{ display: 'flex', gap: 8, marginTop: 8 }}>
          {item.original_url && (
            <a href={item.original_url} target="_blank" rel="noopener noreferrer" className="btn btn-sm">
              <ExternalLink size={12} style={{ marginRight: 4 }} /> View Original
            </a>
          )}
        </div>
      </div>

      <div className="detail-grid">
        <div>
          <div className="detail-section">
            <h3>Client Impact Summary</h3>
            <p>{item.client_impact_summary || 'No summary available.'}</p>
          </div>

          {item.detailed_analysis && (
            <div className="detail-section">
              <h3>Detailed Analysis</h3>
              <p style={{ whiteSpace: 'pre-wrap' }}>{item.detailed_analysis}</p>
            </div>
          )}

          {item.full_text && (
            <div className="detail-section">
              <h3>Full Text</h3>
              <p style={{ whiteSpace: 'pre-wrap', maxHeight: 400, overflow: 'auto' }}>{item.full_text}</p>
            </div>
          )}

          {item.key_dates.length > 0 && (
            <div className="detail-section">
              <h3>Key Dates</h3>
              <table>
                <thead>
                  <tr><th>Date</th><th>Description</th></tr>
                </thead>
                <tbody>
                  {item.key_dates.map(kd => (
                    <tr key={kd.id}><td>{kd.date}</td><td>{kd.description}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}

          {item.related_entities.length > 0 && (
            <div className="detail-section">
              <h3>Related Entities</h3>
              <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
                {item.related_entities.map(e => (
                  <span key={e.id} className="badge" style={{ background: '#f1f5f9', color: '#475569' }}>
                    {e.name}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>

        <div>
          <div className="card">
            <h3 style={{ fontSize: 14, marginBottom: 12 }}>Metadata</h3>
            <table style={{ fontSize: 13 }}>
              <tbody>
                <tr><td style={{ fontWeight: 600 }}>Source</td><td>{item.source_name.replace(/_/g, ' ')}</td></tr>
                <tr><td style={{ fontWeight: 600 }}>Published</td><td>{item.published_date || 'N/A'}</td></tr>
                <tr><td style={{ fontWeight: 600 }}>Ingested</td><td>{new Date(item.ingested_at).toLocaleString()}</td></tr>
                <tr><td style={{ fontWeight: 600 }}>Relevance</td><td>{item.relevance_score ?? 'N/A'}/10</td></tr>
                <tr><td style={{ fontWeight: 600 }}>Vertical</td><td>{(item.primary_vertical || 'N/A').replace(/_/g, ' ')}</td></tr>
                <tr><td style={{ fontWeight: 600 }}>Action</td><td>{(item.action_type || 'N/A').replace(/_/g, ' ')}</td></tr>
                <tr><td style={{ fontWeight: 600 }}>Urgency</td><td>{item.urgency || 'N/A'}</td></tr>
                <tr><td style={{ fontWeight: 600 }}>Status</td><td>{item.status}</td></tr>
                {item.reviewed_by && <tr><td style={{ fontWeight: 600 }}>Reviewed By</td><td>{item.reviewed_by}</td></tr>}
                {item.reviewed_at && <tr><td style={{ fontWeight: 600 }}>Reviewed At</td><td>{new Date(item.reviewed_at).toLocaleString()}</td></tr>}
              </tbody>
            </table>
          </div>

          <div className="card">
            <h3 style={{ fontSize: 14, marginBottom: 12 }}>Actions</h3>

            <div className="form-group">
              <label>Change Status</label>
              <select
                value={item.status}
                onChange={e => updateMutation.mutate({ status: e.target.value })}
              >
                <option value="new">New</option>
                <option value="reviewed">Reviewed</option>
                <option value="flagged">Flagged</option>
                <option value="archived">Archived</option>
              </select>
            </div>

            <div className="form-group">
              <label>Reviewed By</label>
              <div style={{ display: 'flex', gap: 4 }}>
                <input
                  type="text"
                  value={reviewer}
                  onChange={e => setReviewer(e.target.value)}
                  placeholder="Your name"
                />
                <button
                  className="btn btn-sm btn-primary"
                  onClick={() => {
                    if (reviewer) updateMutation.mutate({ reviewed_by: reviewer, status: 'reviewed' });
                  }}
                >
                  Save
                </button>
              </div>
            </div>

            <div className="form-group">
              <label>Override Relevance Score</label>
              <input
                type="number"
                min={1}
                max={10}
                defaultValue={item.relevance_score ?? ''}
                onBlur={e => {
                  const val = Number(e.target.value);
                  if (val >= 1 && val <= 10) updateMutation.mutate({ relevance_score: val });
                }}
              />
            </div>

            <div className="form-group">
              <label>Notes</label>
              <textarea
                defaultValue={item.notes || ''}
                onChange={e => setNotes(e.target.value)}
                placeholder="Add notes..."
              />
              <button
                className="btn btn-sm btn-primary"
                style={{ marginTop: 4 }}
                onClick={() => updateMutation.mutate({ notes })}
              >
                Save Notes
              </button>
            </div>
          </div>

          <div className="card">
            <h3 style={{ fontSize: 14, marginBottom: 12 }}>Tags</h3>
            <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap', marginBottom: 8 }}>
              {item.tags.map(tag => (
                <span key={tag.id} className="badge badge-vertical" style={{ cursor: 'pointer' }}>
                  {tag.name}
                  <span
                    style={{ marginLeft: 4, cursor: 'pointer' }}
                    onClick={() => removeTagMutation.mutate(tag.name)}
                  >
                    &times;
                  </span>
                </span>
              ))}
            </div>
            <div style={{ display: 'flex', gap: 4 }}>
              <input
                type="text"
                value={newTag}
                onChange={e => setNewTag(e.target.value)}
                placeholder="Add tag..."
                onKeyDown={e => e.key === 'Enter' && newTag && addTagMutation.mutate(newTag)}
              />
              <button
                className="btn btn-sm"
                onClick={() => newTag && addTagMutation.mutate(newTag)}
              >
                Add
              </button>
            </div>
          </div>

          {item.sub_categories.length > 0 && (
            <div className="card">
              <h3 style={{ fontSize: 14, marginBottom: 12 }}>Sub-Categories</h3>
              <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap' }}>
                {item.sub_categories.map(sc => (
                  <span key={sc.id} className="badge" style={{ background: '#f1f5f9', color: '#475569' }}>
                    {sc.name.replace(/_/g, ' ')}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
