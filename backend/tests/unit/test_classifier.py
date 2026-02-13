"""Unit tests for the classification service with mocked Claude API."""

import json
from unittest.mock import MagicMock, patch

import pytest

from app.services.classifier import ClassifierService, ClassificationResult


MOCK_CLASSIFICATION_RESPONSE = json.dumps({
    "relevance_score": 9,
    "primary_vertical": "ai_infrastructure",
    "sub_categories": ["chips_export_control", "international_trade"],
    "action_type": "proposed_rule",
    "urgency": "immediate",
    "client_impact_summary": "New export controls on AI chips will significantly impact data center operators and chip manufacturers planning international deployments.",
    "key_dates": [
        {"date": "2024-08-15", "description": "Comment period deadline"}
    ],
    "related_entities": ["Bureau of Industry and Security", "NVIDIA"]
})

MOCK_ANALYSIS_RESPONSE = """The Bureau of Industry and Security has proposed expanding semiconductor export restrictions targeting AI capabilities.

This rule would lower the computing threshold for restricted chips, potentially affecting products like the NVIDIA H20. Data center operators with international deployments and chip designers must immediately reassess their strategies.

Affected companies should submit technical comments during the 60-day period explaining how overly broad restrictions could push customers to non-U.S. alternatives.

Key dates: Comment period closes August 15, 2024; final rule expected Q4 2024."""


class TestClassificationResult:
    def test_from_dict(self):
        data = {
            "relevance_score": 8,
            "primary_vertical": "autonomous_systems",
            "sub_categories": ["autonomous_vehicles"],
            "action_type": "final_rule",
            "urgency": "immediate",
            "client_impact_summary": "Test summary",
            "key_dates": [{"date": "2024-01-01", "description": "Effective date"}],
            "related_entities": ["NHTSA"],
        }
        result = ClassificationResult(data)
        assert result.relevance_score == 8
        assert result.primary_vertical == "autonomous_systems"
        assert "autonomous_vehicles" in result.sub_categories
        assert result.urgency == "immediate"
        assert len(result.key_dates) == 1
        assert "NHTSA" in result.related_entities

    def test_from_empty_dict(self):
        result = ClassificationResult({})
        assert result.relevance_score == 1
        assert result.primary_vertical == "tangential"
        assert result.sub_categories == []
        assert result.urgency == "background"


class TestClassifierService:
    @patch("app.services.classifier.anthropic.Anthropic")
    def test_classify_item(self, mock_anthropic_class):
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        mock_response = MagicMock()
        mock_response.content = [MagicMock(text=MOCK_CLASSIFICATION_RESPONSE)]
        mock_client.messages.create.return_value = mock_response

        service = ClassifierService()
        service.client = mock_client

        result = service.classify_item(
            title="Commerce Department Proposes New Export Controls on AI Chips",
            source="federal_register",
            published_date="2024-06-15",
            summary="BIS proposes expanding export restrictions on advanced AI accelerators.",
        )

        assert result.relevance_score == 9
        assert result.primary_vertical == "ai_infrastructure"
        assert "chips_export_control" in result.sub_categories
        assert result.urgency == "immediate"
        assert "NVIDIA" in result.related_entities

        mock_client.messages.create.assert_called_once()

    @patch("app.services.classifier.anthropic.Anthropic")
    def test_classify_item_with_code_block(self, mock_anthropic_class):
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        wrapped_response = f"```json\n{MOCK_CLASSIFICATION_RESPONSE}\n```"
        mock_response = MagicMock()
        mock_response.content = [MagicMock(text=wrapped_response)]
        mock_client.messages.create.return_value = mock_response

        service = ClassifierService()
        service.client = mock_client

        result = service.classify_item(
            title="Test",
            source="test",
            published_date="2024-01-01",
            summary="Test summary",
        )

        assert result.relevance_score == 9

    @patch("app.services.classifier.anthropic.Anthropic")
    def test_classify_item_invalid_json_returns_default(self, mock_anthropic_class):
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="This is not JSON")]
        mock_client.messages.create.return_value = mock_response

        service = ClassifierService()
        service.client = mock_client

        result = service.classify_item(
            title="Test",
            source="test",
            published_date="2024-01-01",
            summary="Test",
        )

        assert result.relevance_score == 5
        assert result.urgency == "monitor"

    @patch("app.services.classifier.anthropic.Anthropic")
    def test_generate_analysis(self, mock_anthropic_class):
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        mock_response = MagicMock()
        mock_response.content = [MagicMock(text=MOCK_ANALYSIS_RESPONSE)]
        mock_client.messages.create.return_value = mock_response

        service = ClassifierService()
        service.client = mock_client

        analysis = service.generate_analysis("Full text of the regulatory development...")

        assert "Bureau of Industry and Security" in analysis
        assert "NVIDIA" in analysis
        mock_client.messages.create.assert_called_once()

    @patch("app.services.classifier.anthropic.Anthropic")
    def test_generate_executive_summary(self, mock_anthropic_class):
        mock_client = MagicMock()
        mock_anthropic_class.return_value = mock_client

        mock_response = MagicMock()
        mock_response.content = [MagicMock(text="The most significant developments this period were export controls and AV safety.")]
        mock_client.messages.create.return_value = mock_response

        service = ClassifierService()
        service.client = mock_client

        summary = service.generate_executive_summary("- Item 1\n- Item 2")
        assert "most significant" in summary
