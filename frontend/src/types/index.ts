export interface SubCategory {
  id: number;
  name: string;
}

export interface KeyDate {
  id: number;
  date: string;
  description: string;
}

export interface RelatedEntity {
  id: number;
  name: string;
  entity_type: string | null;
}

export interface Tag {
  id: number;
  name: string;
}

export interface RegulatoryItem {
  id: number;
  title: string;
  source_name: string;
  source_url: string | null;
  original_url: string | null;
  published_date: string | null;
  ingested_at: string;
  relevance_score: number | null;
  primary_vertical: string | null;
  action_type: string | null;
  urgency: string | null;
  client_impact_summary: string | null;
  detailed_analysis: string | null;
  status: string;
  reviewed_by: string | null;
  reviewed_at: string | null;
  notes: string | null;
  sub_categories: SubCategory[];
  key_dates: KeyDate[];
  related_entities: RelatedEntity[];
  tags: Tag[];
}

export interface RegulatoryItemList {
  items: RegulatoryItem[];
  total: number;
  page: number;
  page_size: number;
}

export interface SourceConfig {
  id: number;
  name: string;
  source_type: string;
  enabled: boolean;
  polling_interval_minutes: number;
  last_fetched: string | null;
  last_success: string | null;
  last_error: string | null;
  created_at: string;
}

export interface BriefingItem {
  id: number;
  regulatory_item_id: number;
  display_order: number;
  editor_note: string | null;
  regulatory_item: RegulatoryItem;
}

export interface BriefingEdition {
  id: number;
  edition_number: number;
  date_range_start: string;
  date_range_end: string;
  published_at: string | null;
  executive_summary: string | null;
  created_at: string;
  items: BriefingItem[];
}

export interface AnalyticsOverview {
  total_items: number;
  items_by_vertical: Record<string, number>;
  items_by_urgency: Record<string, number>;
  items_by_source: Record<string, number>;
  items_by_action_type: Record<string, number>;
  recent_items_count: number;
  avg_relevance_score: number | null;
}

export interface CalendarEvent {
  id: number;
  date: string;
  description: string;
  regulatory_item_id: number;
  regulatory_item_title: string;
  urgency: string | null;
}

export interface HealthCheck {
  status: string;
  sources_checked: number;
  items_total: number;
  items_last_24h: number;
  errors_last_24h: number;
}

export interface ItemFilters {
  page?: number;
  page_size?: number;
  source?: string;
  vertical?: string;
  urgency?: string;
  status?: string;
  action_type?: string;
  min_relevance?: number;
  date_from?: string;
  date_to?: string;
  search?: string;
  sub_category?: string;
}
