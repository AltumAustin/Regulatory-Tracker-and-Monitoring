import markdown
from datetime import date, datetime
from typing import Optional

import structlog
from jinja2 import Template
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.config import settings
from app.models.regulatory_item import RegulatoryItem
from app.models.briefing import BriefingEdition, BriefingItem
from app.services.classifier import ClassifierService

logger = structlog.get_logger()

BRIEFING_MARKDOWN_TEMPLATE = """# {{ firm_name }} — Regulatory Intelligence Briefing

**{{ firm_tagline }}**

**Edition {{ edition_number }}** | {{ date_range_start }} – {{ date_range_end }}

---

## Executive Summary

{{ executive_summary }}

---

{% for group_name, group_items in groups.items() %}
## {{ group_name }}

{% for entry in group_items %}
### {{ entry.item.title }}

**Source:** {{ entry.item.source_name }} | **Date:** {{ entry.item.published_date or "N/A" }} | **Relevance:** {{ entry.item.relevance_score }}/10 | **Urgency:** {{ entry.item.urgency or "N/A" }}

{{ entry.item.client_impact_summary or "" }}

{% if entry.item.key_dates %}
**Key Dates:**
{% for kd in entry.item.key_dates %}
- {{ kd.date }}: {{ kd.description }}
{% endfor %}
{% endif %}

{% if entry.editor_note %}
> **Editor's Note:** {{ entry.editor_note }}
{% endif %}

---

{% endfor %}
{% endfor %}

*This briefing is prepared by {{ firm_name }} for informational purposes only and does not constitute legal advice. For specific legal guidance, please contact us directly.*

*{{ firm_name }} | {{ firm_tagline }}*
"""

BRIEFING_HTML_TEMPLATE = """<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{{ firm_name }} — Regulatory Intelligence Briefing #{{ edition_number }}</title>
<style>
  body { font-family: 'Georgia', 'Times New Roman', serif; color: #333; max-width: 800px; margin: 0 auto; padding: 20px; line-height: 1.6; }
  .header { border-bottom: 3px solid {{ accent_color }}; padding-bottom: 15px; margin-bottom: 30px; }
  .header h1 { color: {{ accent_color }}; margin: 0; font-size: 24px; }
  .header .tagline { color: #666; font-style: italic; margin: 5px 0; }
  .header .edition { color: #999; font-size: 14px; }
  .executive-summary { background: #f8f9fa; border-left: 4px solid {{ accent_color }}; padding: 15px 20px; margin: 20px 0 30px; }
  .group-header { color: {{ accent_color }}; border-bottom: 1px solid #ddd; padding-bottom: 8px; margin-top: 30px; }
  .item { margin: 20px 0; padding: 15px; border: 1px solid #e8e8e8; border-radius: 4px; }
  .item h3 { margin: 0 0 8px; color: #222; font-size: 16px; }
  .item-meta { font-size: 13px; color: #666; margin-bottom: 10px; }
  .item-meta span { margin-right: 15px; }
  .relevance-high { color: #d32f2f; font-weight: bold; }
  .relevance-medium { color: #f57c00; }
  .relevance-low { color: #388e3c; }
  .urgency-immediate { background: #ffebee; border-color: #ef9a9a; }
  .urgency-monitor { border-color: #fff9c4; }
  .key-dates { font-size: 14px; margin-top: 10px; }
  .key-dates li { margin: 4px 0; }
  .editor-note { background: #e3f2fd; padding: 10px; border-radius: 4px; font-style: italic; margin-top: 10px; font-size: 14px; }
  .footer { margin-top: 40px; padding-top: 20px; border-top: 2px solid {{ accent_color }}; font-size: 12px; color: #999; }
  @media (max-width: 600px) { body { padding: 10px; } .item { padding: 10px; } }
</style>
</head>
<body>
<div class="header">
  <h1>{{ firm_name }}</h1>
  <div class="tagline">{{ firm_tagline }}</div>
  <div class="edition">Regulatory Intelligence Briefing — Edition {{ edition_number }} | {{ date_range_start }} – {{ date_range_end }}</div>
</div>

<div class="executive-summary">
  <strong>Executive Summary</strong>
  <p>{{ executive_summary }}</p>
</div>

{% for group_name, group_items in groups.items() %}
<h2 class="group-header">{{ group_name }}</h2>
{% for entry in group_items %}
<div class="item {% if entry.item.urgency == 'immediate' %}urgency-immediate{% elif entry.item.urgency == 'monitor' %}urgency-monitor{% endif %}">
  <h3>{{ entry.item.title }}</h3>
  <div class="item-meta">
    <span><strong>Source:</strong> {{ entry.item.source_name }}</span>
    <span><strong>Date:</strong> {{ entry.item.published_date or "N/A" }}</span>
    <span><strong>Relevance:</strong> <span class="{% if entry.item.relevance_score and entry.item.relevance_score >= 8 %}relevance-high{% elif entry.item.relevance_score and entry.item.relevance_score >= 5 %}relevance-medium{% else %}relevance-low{% endif %}">{{ entry.item.relevance_score }}/10</span></span>
    <span><strong>Urgency:</strong> {{ entry.item.urgency or "N/A" }}</span>
  </div>
  <p>{{ entry.item.client_impact_summary or "" }}</p>
  {% if entry.item.key_dates %}
  <div class="key-dates">
    <strong>Key Dates:</strong>
    <ul>
    {% for kd in entry.item.key_dates %}
      <li><strong>{{ kd.date }}:</strong> {{ kd.description }}</li>
    {% endfor %}
    </ul>
  </div>
  {% endif %}
  {% if entry.editor_note %}
  <div class="editor-note">Editor's Note: {{ entry.editor_note }}</div>
  {% endif %}
</div>
{% endfor %}
{% endfor %}

<div class="footer">
  <p>This briefing is prepared by {{ firm_name }} for informational purposes only and does not constitute legal advice. For specific legal guidance, please contact us directly.</p>
  <p>{{ firm_name }} | {{ firm_tagline }}</p>
</div>
</body>
</html>"""


class BriefingService:
    """Handles creation and rendering of regulatory briefings."""

    def __init__(self, db: Session, classifier: Optional[ClassifierService] = None):
        self.db = db
        self.classifier = classifier or ClassifierService()

    def create_briefing(
        self,
        date_range_start: date,
        date_range_end: date,
        item_ids: list[int],
        editor_notes: Optional[dict[int, str]] = None,
    ) -> BriefingEdition:
        """Create a new briefing edition from selected items."""
        editor_notes = editor_notes or {}

        # Get next edition number
        max_edition = self.db.query(func.max(BriefingEdition.edition_number)).scalar()
        edition_number = (max_edition or 0) + 1

        edition = BriefingEdition(
            edition_number=edition_number,
            date_range_start=date_range_start,
            date_range_end=date_range_end,
        )
        self.db.add(edition)
        self.db.flush()

        # Add items
        for order, item_id in enumerate(item_ids):
            bi = BriefingItem(
                briefing_edition_id=edition.id,
                regulatory_item_id=item_id,
                display_order=order,
                editor_note=editor_notes.get(item_id),
            )
            self.db.add(bi)

        self.db.flush()

        # Generate content
        self._generate_content(edition)
        self.db.commit()

        logger.info("briefing_created", edition=edition_number, items=len(item_ids))
        return edition

    def publish_briefing(self, edition_id: int) -> BriefingEdition:
        """Mark a briefing as published."""
        edition = self.db.get(BriefingEdition, edition_id)
        if not edition:
            raise ValueError(f"Briefing edition {edition_id} not found")

        edition.published_at = datetime.utcnow()
        self.db.commit()
        return edition

    def _generate_content(self, edition: BriefingEdition) -> None:
        """Generate markdown and HTML content for a briefing."""
        items_with_entries = []
        for bi in sorted(edition.items, key=lambda x: x.display_order):
            item = self.db.get(RegulatoryItem, bi.regulatory_item_id)
            if item:
                items_with_entries.append({"item": item, "editor_note": bi.editor_note})

        # Group items by vertical
        groups = {
            "AI Infrastructure": [],
            "Autonomous Systems": [],
            "Cross-Cutting": [],
        }

        for entry in items_with_entries:
            vertical = entry["item"].primary_vertical
            if vertical == "ai_infrastructure":
                groups["AI Infrastructure"].append(entry)
            elif vertical == "autonomous_systems":
                groups["Autonomous Systems"].append(entry)
            else:
                groups["Cross-Cutting"].append(entry)

        # Sort each group by relevance score descending
        for group in groups.values():
            group.sort(key=lambda x: x["item"].relevance_score or 0, reverse=True)

        # Remove empty groups
        groups = {k: v for k, v in groups.items() if v}

        # Generate executive summary
        try:
            items_text = "\n".join(
                f"- {e['item'].title}: {e['item'].client_impact_summary or ''}"
                for e in items_with_entries[:15]
            )
            edition.executive_summary = self.classifier.generate_executive_summary(items_text)
        except Exception as e:
            logger.warning("executive_summary_failed", error=str(e))
            edition.executive_summary = "See individual items below for details on this period's regulatory developments."

        template_context = {
            "firm_name": settings.firm_name,
            "firm_tagline": settings.firm_tagline,
            "accent_color": settings.accent_color,
            "edition_number": edition.edition_number,
            "date_range_start": edition.date_range_start.isoformat(),
            "date_range_end": edition.date_range_end.isoformat(),
            "executive_summary": edition.executive_summary,
            "groups": groups,
        }

        # Generate markdown
        md_template = Template(BRIEFING_MARKDOWN_TEMPLATE)
        edition.content_markdown = md_template.render(**template_context)

        # Generate HTML
        html_template = Template(BRIEFING_HTML_TEMPLATE)
        edition.content_html = html_template.render(**template_context)
