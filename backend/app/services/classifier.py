import json
from typing import Optional

import anthropic
import structlog

from app.config import settings

logger = structlog.get_logger()

CLASSIFICATION_PROMPT = """You are a regulatory analyst for a law firm specializing in AI infrastructure (compute, data centers, chips, model platforms, data infrastructure, AI safety tooling) and autonomous systems (humanoid/industrial robotics, autonomous vehicles, drones, surgical robotics, defense autonomous systems).

Classify this regulatory development:

Title: {title}
Source: {source}
Date: {date}
Summary: {text}

Respond in JSON:
{{
  "relevance_score": <1-10, where 10 = directly impacts our practice areas>,
  "primary_vertical": <"ai_infrastructure" | "autonomous_systems" | "both" | "tangential">,
  "sub_categories": [<list from: "compute_datacenter", "chips_export_control", "model_licensing", "data_rights", "ai_safety_governance", "humanoid_robotics", "autonomous_vehicles", "drones_aerial", "medical_robotics", "defense_autonomous", "product_liability", "employment_labor", "insurance", "ip_copyright", "privacy_data", "securities", "international_trade">],
  "action_type": <"proposed_rule" | "final_rule" | "legislation" | "guidance" | "enforcement" | "litigation" | "standard" | "comment_period" | "executive_action" | "other">,
  "urgency": <"immediate" | "monitor" | "background">,
  "client_impact_summary": "<2-3 sentence plain-English summary of why this matters to AI infrastructure or autonomous systems companies>",
  "key_dates": [{{"date": "YYYY-MM-DD", "description": "<what happens>"}}],
  "related_entities": ["<company names, agency names, or standards bodies involved>"]
}}"""

ANALYSIS_PROMPT = """You are drafting a regulatory alert for sophisticated startup founders and venture capital investors in AI infrastructure and autonomous systems. They are technically literate and want actionable intelligence, not background education.

Write a 200-400 word analysis of this development:

{full_text}

Structure:
1. What happened (2-3 sentences)
2. Why it matters for AI infrastructure and/or autonomous systems companies (the core analysis)
3. What affected companies should do or watch for (practical next steps)
4. Key dates and deadlines

Tone: Direct, substantive, zero fluff. Write like a senior lawyer briefing a sophisticated client."""


class ClassificationResult:
    def __init__(self, data: dict):
        self.relevance_score: float = data.get("relevance_score", 1)
        self.primary_vertical: str = data.get("primary_vertical", "tangential")
        self.sub_categories: list[str] = data.get("sub_categories", [])
        self.action_type: str = data.get("action_type", "other")
        self.urgency: str = data.get("urgency", "background")
        self.client_impact_summary: str = data.get("client_impact_summary", "")
        self.key_dates: list[dict] = data.get("key_dates", [])
        self.related_entities: list[str] = data.get("related_entities", [])


class ClassifierService:
    """Handles Claude-powered classification and analysis of regulatory items."""

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.model = settings.claude_model

    def classify_item(
        self,
        title: str,
        source: str,
        published_date: str,
        summary: str,
    ) -> ClassificationResult:
        """Classify a regulatory item using Claude."""
        prompt = CLASSIFICATION_PROMPT.format(
            title=title,
            source=source,
            date=published_date,
            text=summary,
        )

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=settings.claude_max_tokens_classification,
                messages=[{"role": "user", "content": prompt}],
            )

            text = response.content[0].text.strip()
            # Extract JSON from response (handle markdown code blocks)
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()

            data = json.loads(text)
            logger.info("classification_complete", title=title[:80], score=data.get("relevance_score"))
            return ClassificationResult(data)

        except json.JSONDecodeError as e:
            logger.error("classification_json_error", title=title[:80], error=str(e))
            return ClassificationResult({"relevance_score": 5, "urgency": "monitor"})
        except Exception as e:
            logger.error("classification_error", title=title[:80], error=str(e))
            raise

    def generate_analysis(self, full_text: str) -> str:
        """Generate detailed analysis for high-relevance items."""
        prompt = ANALYSIS_PROMPT.format(full_text=full_text)

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=settings.claude_max_tokens_analysis,
                messages=[{"role": "user", "content": prompt}],
            )

            analysis = response.content[0].text.strip()
            logger.info("analysis_generated", length=len(analysis))
            return analysis

        except Exception as e:
            logger.error("analysis_generation_error", error=str(e))
            raise

    def generate_executive_summary(self, items_text: str) -> str:
        """Generate executive summary for a briefing edition."""
        prompt = f"""You are drafting the executive summary for a regulatory intelligence briefing from Altum Legal, a law firm specializing in AI infrastructure and autonomous systems.

Based on these regulatory developments from the current period, write a concise executive summary (3-5 sentences) highlighting the most significant developments and their implications for AI infrastructure and autonomous systems companies.

Developments:
{items_text}

Write in a direct, professional tone suitable for sophisticated clients. Start with "The most significant developments this period..." """

        try:
            response = self.client.messages.create(
                model=self.model,
                max_tokens=500,
                messages=[{"role": "user", "content": prompt}],
            )
            return response.content[0].text.strip()
        except Exception as e:
            logger.error("executive_summary_error", error=str(e))
            raise
