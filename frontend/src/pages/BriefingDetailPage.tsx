import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { fetchBriefing, fetchBriefingMarkdown } from '../services/api';

export default function BriefingDetailPage() {
  const { id } = useParams<{ id: string }>();

  const { data: edition } = useQuery({
    queryKey: ['briefing', id],
    queryFn: () => fetchBriefing(Number(id)),
    enabled: !!id,
  });

  const { data: markdown } = useQuery({
    queryKey: ['briefing-md', id],
    queryFn: () => fetchBriefingMarkdown(Number(id)),
    enabled: !!id,
  });

  if (!edition) return <div className="loading">Loading briefing...</div>;

  return (
    <div>
      <div className="page-header">
        <Link to="/briefings" style={{ fontSize: 13, color: 'var(--text-secondary)' }}>&larr; Back to Briefings</Link>
        <h2>Briefing Edition #{edition.edition_number}</h2>
        <p>
          {edition.date_range_start} to {edition.date_range_end}
          {edition.published_at && ` — Published ${new Date(edition.published_at).toLocaleDateString()}`}
        </p>
      </div>

      {edition.executive_summary && (
        <div className="card" style={{ borderLeft: '4px solid var(--accent)' }}>
          <h3 style={{ fontSize: 14, marginBottom: 8 }}>Executive Summary</h3>
          <p style={{ fontSize: 14, lineHeight: 1.7 }}>{edition.executive_summary}</p>
        </div>
      )}

      <div style={{ display: 'flex', gap: 16, marginBottom: 20, marginTop: 16 }}>
        <a
          href={`/api/briefings/${edition.id}/html`}
          target="_blank"
          rel="noopener noreferrer"
          className="btn"
        >
          View HTML
        </a>
      </div>

      <h3 style={{ fontSize: 16, marginBottom: 12 }}>Included Items ({edition.items.length})</h3>

      {edition.items
        .sort((a, b) => a.display_order - b.display_order)
        .map(bi => (
          <div key={bi.id} className="card">
            <div className="card-title">
              <Link to={`/items/${bi.regulatory_item.id}`}>{bi.regulatory_item.title}</Link>
            </div>
            <div className="card-meta">
              <span>{bi.regulatory_item.source_name.replace(/_/g, ' ')}</span>
              <span>{bi.regulatory_item.published_date}</span>
              <span className="badge badge-score">{bi.regulatory_item.relevance_score}/10</span>
            </div>
            {bi.regulatory_item.client_impact_summary && (
              <p style={{ fontSize: 14, color: 'var(--text-secondary)' }}>
                {bi.regulatory_item.client_impact_summary}
              </p>
            )}
            {bi.editor_note && (
              <div style={{ marginTop: 8, padding: '8px 12px', background: '#e3f2fd', borderRadius: 4, fontSize: 13, fontStyle: 'italic' }}>
                Editor's Note: {bi.editor_note}
              </div>
            )}
          </div>
        ))}

      {markdown && (
        <div className="card" style={{ marginTop: 20 }}>
          <h3 style={{ fontSize: 14, marginBottom: 8 }}>Markdown Source</h3>
          <pre style={{ whiteSpace: 'pre-wrap', fontSize: 12, background: '#f8f9fa', padding: 16, borderRadius: 4, maxHeight: 400, overflow: 'auto' }}>
            {markdown}
          </pre>
        </div>
      )}
    </div>
  );
}
