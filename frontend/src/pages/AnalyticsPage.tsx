import { useQuery } from '@tanstack/react-query';
import { fetchAnalytics } from '../services/api';

function BarChart({ data, title }: { data: Record<string, number>; title: string }) {
  const entries = Object.entries(data).sort((a, b) => b[1] - a[1]);
  const maxValue = Math.max(...entries.map(([, v]) => v), 1);

  return (
    <div className="chart-container">
      <h3 style={{ fontSize: 14, marginBottom: 12 }}>{title}</h3>
      {entries.map(([label, value]) => (
        <div key={label} className="chart-bar">
          <div className="chart-bar-label">{label.replace(/_/g, ' ')}</div>
          <div
            className="chart-bar-fill"
            style={{ width: `${(value / maxValue) * 100}%`, maxWidth: 400 }}
          />
          <div className="chart-bar-value">{value}</div>
        </div>
      ))}
    </div>
  );
}

export default function AnalyticsPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['analytics'],
    queryFn: fetchAnalytics,
  });

  if (isLoading) return <div className="loading">Loading analytics...</div>;
  if (!data) return <div className="empty-state">No analytics data available.</div>;

  return (
    <div>
      <div className="page-header">
        <h2>Analytics</h2>
        <p>Overview of regulatory tracking activity</p>
      </div>

      <div className="stats-grid">
        <div className="stat-card">
          <div className="stat-value">{data.total_items}</div>
          <div className="stat-label">Total Items Tracked</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{data.recent_items_count}</div>
          <div className="stat-label">Items This Week</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{data.avg_relevance_score ?? 'N/A'}</div>
          <div className="stat-label">Avg Relevance Score</div>
        </div>
        <div className="stat-card">
          <div className="stat-value">{Object.keys(data.items_by_source).length}</div>
          <div className="stat-label">Active Sources</div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 16 }}>
        <BarChart data={data.items_by_vertical} title="Items by Vertical" />
        <BarChart data={data.items_by_urgency} title="Items by Urgency" />
        <BarChart data={data.items_by_source} title="Items by Source" />
        <BarChart data={data.items_by_action_type} title="Items by Action Type" />
      </div>
    </div>
  );
}
