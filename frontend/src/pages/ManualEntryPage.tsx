import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { createManualItem } from '../services/api';

export default function ManualEntryPage() {
  const navigate = useNavigate();
  const [form, setForm] = useState({
    title: '',
    source_name: '',
    original_url: '',
    published_date: '',
    summary: '',
    full_text: '',
  });

  const mutation = useMutation({
    mutationFn: () => createManualItem({
      ...form,
      published_date: form.published_date || undefined,
      summary: form.summary || undefined,
      full_text: form.full_text || undefined,
    }),
    onSuccess: (item) => {
      navigate(`/items/${item.id}`);
    },
  });

  const updateField = (field: string, value: string) => {
    setForm(prev => ({ ...prev, [field]: value }));
  };

  return (
    <div>
      <div className="page-header">
        <h2>Manual Entry</h2>
        <p>Add a regulatory item manually when API access is unavailable</p>
      </div>

      <div className="card" style={{ maxWidth: 700 }}>
        <div className="form-group">
          <label>Title *</label>
          <input
            type="text"
            value={form.title}
            onChange={e => updateField('title', e.target.value)}
            placeholder="e.g., FAA Issues Final Rule on Remote Identification of Drones"
          />
        </div>

        <div className="form-group">
          <label>Source *</label>
          <select value={form.source_name} onChange={e => updateField('source_name', e.target.value)}>
            <option value="">Select a source...</option>
            <option value="manual">Manual Entry</option>
            <option value="westlaw">Westlaw</option>
            <option value="lex_machina">Lex Machina</option>
            <option value="pacer">PACER</option>
            <option value="iso_iec">ISO/IEC</option>
            <option value="ieee">IEEE</option>
            <option value="astm">ASTM</option>
            <option value="ncsl">NCSL</option>
            <option value="other">Other</option>
          </select>
        </div>

        <div className="form-group">
          <label>Original URL *</label>
          <input
            type="url"
            value={form.original_url}
            onChange={e => updateField('original_url', e.target.value)}
            placeholder="https://..."
          />
        </div>

        <div className="form-group">
          <label>Published Date</label>
          <input
            type="date"
            value={form.published_date}
            onChange={e => updateField('published_date', e.target.value)}
          />
        </div>

        <div className="form-group">
          <label>Summary</label>
          <textarea
            value={form.summary}
            onChange={e => updateField('summary', e.target.value)}
            placeholder="Brief summary of the regulatory development..."
          />
        </div>

        <div className="form-group">
          <label>Full Text</label>
          <textarea
            value={form.full_text}
            onChange={e => updateField('full_text', e.target.value)}
            placeholder="Paste the full text here if available..."
            style={{ minHeight: 200 }}
          />
        </div>

        <button
          className="btn btn-primary"
          disabled={!form.title || !form.source_name || !form.original_url || mutation.isPending}
          onClick={() => mutation.mutate()}
        >
          {mutation.isPending ? 'Submitting...' : 'Add Item'}
        </button>

        {mutation.isError && (
          <p style={{ color: 'var(--danger)', marginTop: 8, fontSize: 13 }}>
            Error creating item. Please try again.
          </p>
        )}
      </div>
    </div>
  );
}
