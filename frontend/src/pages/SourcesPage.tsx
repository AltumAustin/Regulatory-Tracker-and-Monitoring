import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { fetchSources, updateSource, triggerFetch, fetchHealth } from '../services/api';

export default function SourcesPage() {
  const queryClient = useQueryClient();

  const { data: sources, isLoading } = useQuery({
    queryKey: ['sources'],
    queryFn: fetchSources,
  });

  const { data: health } = useQuery({
    queryKey: ['health'],
    queryFn: fetchHealth,
  });

  const toggleMutation = useMutation({
    mutationFn: ({ id, enabled }: { id: number; enabled: boolean }) => updateSource(id, { enabled }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ['sources'] }),
  });

  const fetchMutation = useMutation({
    mutationFn: triggerFetch,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['sources'] });
      queryClient.invalidateQueries({ queryKey: ['items'] });
    },
  });

  if (isLoading) return <div className="loading">Loading sources...</div>;

  return (
    <div>
      <div className="page-header">
        <h2>Source Management</h2>
        <p>Monitor and configure data sources</p>
      </div>

      {health && (
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-value">{health.sources_checked}</div>
            <div className="stat-label">Sources Configured</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{health.items_total}</div>
            <div className="stat-label">Total Items</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{health.items_last_24h}</div>
            <div className="stat-label">Items (24h)</div>
          </div>
          <div className="stat-card">
            <div className="stat-value" style={health.errors_last_24h > 0 ? { color: 'var(--danger)' } : undefined}>
              {health.errors_last_24h}
            </div>
            <div className="stat-label">Errors (24h)</div>
          </div>
        </div>
      )}

      <div className="card" style={{ padding: 0, overflow: 'auto' }}>
        <table>
          <thead>
            <tr>
              <th>Source</th>
              <th>Type</th>
              <th>Enabled</th>
              <th>Interval</th>
              <th>Last Fetched</th>
              <th>Last Success</th>
              <th>Last Error</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {sources?.map(source => (
              <tr key={source.id}>
                <td style={{ fontWeight: 600 }}>{source.name.replace(/_/g, ' ')}</td>
                <td>{source.source_type}</td>
                <td>
                  <label className="toggle">
                    <input
                      type="checkbox"
                      checked={source.enabled}
                      onChange={() => toggleMutation.mutate({ id: source.id, enabled: !source.enabled })}
                    />
                    <span className="toggle-slider" />
                  </label>
                </td>
                <td>{source.polling_interval_minutes}m</td>
                <td style={{ fontSize: 12 }}>
                  {source.last_fetched ? new Date(source.last_fetched).toLocaleString() : 'Never'}
                </td>
                <td style={{ fontSize: 12 }}>
                  {source.last_success ? new Date(source.last_success).toLocaleString() : 'Never'}
                </td>
                <td style={{ fontSize: 12, maxWidth: 200, overflow: 'hidden', textOverflow: 'ellipsis', whiteSpace: 'nowrap' }}>
                  {source.last_error ? (
                    <span style={{ color: 'var(--danger)' }} title={source.last_error}>
                      {source.last_error}
                    </span>
                  ) : (
                    <span style={{ color: 'var(--success)' }}>None</span>
                  )}
                </td>
                <td>
                  <button
                    className="btn btn-sm"
                    disabled={fetchMutation.isPending}
                    onClick={() => fetchMutation.mutate(source.id)}
                  >
                    Fetch Now
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
