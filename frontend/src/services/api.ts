import axios from 'axios';
import type {
  RegulatoryItem,
  RegulatoryItemList,
  SourceConfig,
  BriefingEdition,
  AnalyticsOverview,
  CalendarEvent,
  HealthCheck,
  ItemFilters,
} from '../types';

const api = axios.create({
  baseURL: '/api',
});

// Items
export async function fetchItems(filters: ItemFilters = {}): Promise<RegulatoryItemList> {
  const params = Object.fromEntries(
    Object.entries(filters).filter(([, v]) => v !== undefined && v !== '')
  );
  const { data } = await api.get('/items', { params });
  return data;
}

export async function fetchItem(id: number): Promise<RegulatoryItem> {
  const { data } = await api.get(`/items/${id}`);
  return data;
}

export async function updateItem(
  id: number,
  update: { status?: string; notes?: string; relevance_score?: number; reviewed_by?: string }
): Promise<RegulatoryItem> {
  const { data } = await api.patch(`/items/${id}`, update);
  return data;
}

export async function createManualItem(item: {
  title: string;
  source_name: string;
  original_url: string;
  published_date?: string;
  full_text?: string;
  summary?: string;
}): Promise<RegulatoryItem> {
  const { data } = await api.post('/items/manual', item);
  return data;
}

export async function addTag(itemId: number, tagName: string): Promise<RegulatoryItem> {
  const { data } = await api.post(`/items/${itemId}/tags/${tagName}`);
  return data;
}

export async function removeTag(itemId: number, tagName: string): Promise<RegulatoryItem> {
  const { data } = await api.delete(`/items/${itemId}/tags/${tagName}`);
  return data;
}

// Sources
export async function fetchSources(): Promise<SourceConfig[]> {
  const { data } = await api.get('/sources');
  return data;
}

export async function updateSource(
  id: number,
  update: { enabled?: boolean; polling_interval_minutes?: number }
): Promise<SourceConfig> {
  const { data } = await api.patch(`/sources/${id}`, update);
  return data;
}

export async function triggerFetch(id: number): Promise<{ status: string; items_ingested: number }> {
  const { data } = await api.post(`/sources/${id}/fetch`);
  return data;
}

// Briefings
export async function fetchBriefings(): Promise<{ editions: BriefingEdition[]; total: number }> {
  const { data } = await api.get('/briefings');
  return data;
}

export async function fetchBriefing(id: number): Promise<BriefingEdition> {
  const { data } = await api.get(`/briefings/${id}`);
  return data;
}

export async function createBriefing(request: {
  date_range_start: string;
  date_range_end: string;
  item_ids: number[];
  editor_notes?: Record<number, string>;
}): Promise<BriefingEdition> {
  const { data } = await api.post('/briefings', request);
  return data;
}

export async function publishBriefing(id: number): Promise<BriefingEdition> {
  const { data } = await api.post(`/briefings/${id}/publish`);
  return data;
}

export async function fetchBriefingMarkdown(id: number): Promise<string> {
  const { data } = await api.get(`/briefings/${id}/markdown`);
  return data.markdown;
}

// Calendar
export async function fetchCalendarEvents(
  dateFrom?: string,
  dateTo?: string
): Promise<CalendarEvent[]> {
  const params: Record<string, string> = {};
  if (dateFrom) params.date_from = dateFrom;
  if (dateTo) params.date_to = dateTo;
  const { data } = await api.get('/calendar', { params });
  return data;
}

// Analytics
export async function fetchAnalytics(): Promise<AnalyticsOverview> {
  const { data } = await api.get('/analytics');
  return data;
}

// Health
export async function fetchHealth(): Promise<HealthCheck> {
  const { data } = await api.get('/health');
  return data;
}
