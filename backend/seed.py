"""Seed script to populate the database with sample regulatory items and source configs."""

import json
import sys
import os
from datetime import date, datetime, timedelta

# Add the backend directory to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.models import Base
from app.models.regulatory_item import (
    RegulatoryItem,
    SubCategory,
    KeyDate,
    RelatedEntity,
    Tag,
)
from app.models.source_config import SourceConfig
from app.config import settings


def seed_source_configs(db: Session) -> None:
    """Create default source configurations."""
    sources = [
        {"name": "federal_register", "source_type": "federal_register", "polling_interval_minutes": 360,
         "config_json": json.dumps({"lookback_days": 7})},
        {"name": "congress", "source_type": "congress", "polling_interval_minutes": 360,
         "config_json": json.dumps({"lookback_days": 7})},
        {"name": "regulations_gov", "source_type": "regulations_gov", "polling_interval_minutes": 360,
         "config_json": json.dumps({"lookback_days": 14})},
        {"name": "legiscan", "source_type": "legiscan", "polling_interval_minutes": 1440,
         "config_json": json.dumps({"api_key": settings.legiscan_api_key})},
        {"name": "sec_edgar", "source_type": "sec_edgar", "polling_interval_minutes": 1440,
         "config_json": json.dumps({})},
        {"name": "eurlex", "source_type": "eurlex", "polling_interval_minutes": 1440,
         "config_json": json.dumps({})},
        {"name": "uk_gov", "source_type": "uk_gov", "polling_interval_minutes": 1440,
         "config_json": json.dumps({})},
        {"name": "nist", "source_type": "nist", "polling_interval_minutes": 10080,
         "config_json": json.dumps({})},
        {"name": "courtlistener", "source_type": "courtlistener", "polling_interval_minutes": 1440,
         "config_json": json.dumps({"api_key": settings.courtlistener_api_key, "lookback_days": 7})},
        {"name": "ieee_standards", "source_type": "generic_rss", "polling_interval_minutes": 10080,
         "config_json": json.dumps({
             "source_name": "ieee",
             "feeds": ["https://standards.ieee.org/feeds/"],
             "keywords": ["autonomous", "robotics", "artificial intelligence", "AI ethics"]
         })},
        {"name": "astm_standards", "source_type": "generic_rss", "polling_interval_minutes": 10080,
         "config_json": json.dumps({
             "source_name": "astm",
             "feeds": [],
             "keywords": ["drone", "UAS", "unmanned", "autonomous"]
         })},
    ]

    for source_data in sources:
        existing = db.query(SourceConfig).filter(SourceConfig.name == source_data["name"]).first()
        if not existing:
            db.add(SourceConfig(**source_data))

    db.commit()
    print(f"Seeded {len(sources)} source configs.")


def seed_subcategories(db: Session) -> dict[str, SubCategory]:
    """Create all predefined sub-categories."""
    categories = [
        "compute_datacenter", "chips_export_control", "model_licensing",
        "data_rights", "ai_safety_governance", "humanoid_robotics",
        "autonomous_vehicles", "drones_aerial", "medical_robotics",
        "defense_autonomous", "product_liability", "employment_labor",
        "insurance", "ip_copyright", "privacy_data", "securities",
        "international_trade",
    ]

    result = {}
    for name in categories:
        existing = db.query(SubCategory).filter(SubCategory.name == name).first()
        if not existing:
            cat = SubCategory(name=name)
            db.add(cat)
            db.flush()
            result[name] = cat
        else:
            result[name] = existing

    db.commit()
    return result


def seed_sample_items(db: Session, categories: dict[str, SubCategory]) -> None:
    """Create sample regulatory items across different verticals and sources."""
    sample_items = [
        {
            "title": "FAA Issues Final Rule on Remote Identification of Unmanned Aircraft",
            "source_name": "federal_register",
            "original_url": "https://www.federalregister.gov/documents/2024/03/remote-id-uas",
            "published_date": date.today() - timedelta(days=3),
            "relevance_score": 9.0,
            "primary_vertical": "autonomous_systems",
            "action_type": "final_rule",
            "urgency": "immediate",
            "client_impact_summary": "The FAA has finalized requirements for remote identification of all unmanned aircraft systems (UAS) operating in the national airspace. This rule mandates that all drones broadcast identification and location data during flight, creating a digital license plate system for drones. Companies manufacturing or operating commercial drones must comply within 30 months.",
            "status": "new",
            "sub_categories": ["drones_aerial"],
            "key_dates": [{"date": date.today() + timedelta(days=60), "description": "Comment period closes"}],
            "entities": [{"name": "Federal Aviation Administration", "type": "agency"}],
        },
        {
            "title": "Commerce Department Proposes New Export Controls on Advanced AI Chips",
            "source_name": "federal_register",
            "original_url": "https://www.federalregister.gov/documents/2024/ai-chip-export-controls",
            "published_date": date.today() - timedelta(days=5),
            "relevance_score": 10.0,
            "primary_vertical": "ai_infrastructure",
            "action_type": "proposed_rule",
            "urgency": "immediate",
            "client_impact_summary": "The Bureau of Industry and Security (BIS) has proposed expanding export restrictions on advanced AI accelerators and high-bandwidth memory chips. The proposed rule would lower the computing power thresholds triggering license requirements and add new countries to restricted lists. This directly impacts NVIDIA, AMD, and their data center customers planning international deployments.",
            "detailed_analysis": "The Commerce Department's proposed rule represents a significant escalation in the U.S. semiconductor export control regime targeting AI capabilities.\n\nThe rule would lower the compute threshold from the current 4800 TOPS benchmark, potentially bringing chips like the NVIDIA H20 (designed specifically to comply with current limits) under licensing requirements. New restrictions on high-bandwidth memory (HBM) would also affect products from SK Hynix and Samsung.\n\nFor AI infrastructure companies, this rule has three major implications: (1) data center operators planning international expansions, particularly in Southeast Asia and the Middle East, need to immediately review their hardware procurement and deployment strategies; (2) chip designers must reassess product roadmaps, as the new thresholds may require architectural changes; (3) cloud providers offering GPU instances globally face compliance complexity.\n\nThe 60-day comment period is critical. Industry participants should submit detailed technical comments explaining how overly broad restrictions could push customers to non-U.S. alternatives without meaningfully constraining adversarial AI development.",
            "status": "flagged",
            "sub_categories": ["chips_export_control", "international_trade"],
            "key_dates": [
                {"date": date.today() + timedelta(days=45), "description": "Comment period deadline"},
                {"date": date.today() + timedelta(days=120), "description": "Expected final rule"},
            ],
            "entities": [
                {"name": "Bureau of Industry and Security", "type": "agency"},
                {"name": "NVIDIA", "type": "company"},
                {"name": "AMD", "type": "company"},
            ],
        },
        {
            "title": "EU AI Act: Commission Publishes Delegated Act on High-Risk AI System Classification",
            "source_name": "eurlex",
            "original_url": "https://eur-lex.europa.eu/eli/dec_del/2024/ai-act-high-risk",
            "published_date": date.today() - timedelta(days=7),
            "relevance_score": 9.0,
            "primary_vertical": "both",
            "action_type": "final_rule",
            "urgency": "immediate",
            "client_impact_summary": "The European Commission has adopted a delegated act detailing which AI systems fall under the 'high-risk' category of the EU AI Act. Autonomous systems in transportation, robotics in critical infrastructure, and AI used in employment decisions are explicitly classified as high-risk, requiring extensive documentation, testing, and human oversight. Companies deploying AI in the EU must begin compliance assessments immediately.",
            "status": "new",
            "sub_categories": ["ai_safety_governance", "autonomous_vehicles", "humanoid_robotics"],
            "key_dates": [{"date": date.today() + timedelta(days=180), "description": "Compliance deadline for high-risk systems"}],
            "entities": [{"name": "European Commission", "type": "agency"}, {"name": "EU AI Office", "type": "agency"}],
        },
        {
            "title": "NHTSA Proposes Framework for Autonomous Vehicle Safety Standards",
            "source_name": "federal_register",
            "original_url": "https://www.federalregister.gov/documents/2024/nhtsa-av-safety",
            "published_date": date.today() - timedelta(days=10),
            "relevance_score": 9.0,
            "primary_vertical": "autonomous_systems",
            "action_type": "proposed_rule",
            "urgency": "monitor",
            "client_impact_summary": "NHTSA has proposed a comprehensive safety framework for autonomous vehicles that would replace the current voluntary guidance with mandatory performance standards. The framework includes specific testing requirements, operational design domain declarations, and incident reporting obligations for all SAE Level 3-5 vehicles.",
            "status": "new",
            "sub_categories": ["autonomous_vehicles", "product_liability"],
            "key_dates": [{"date": date.today() + timedelta(days=90), "description": "Public comment period closes"}],
            "entities": [
                {"name": "National Highway Traffic Safety Administration", "type": "agency"},
                {"name": "Waymo", "type": "company"},
                {"name": "Cruise", "type": "company"},
            ],
        },
        {
            "title": "California SB-1047: Safe and Secure Innovation for Frontier AI Models Act",
            "source_name": "legiscan",
            "original_url": "https://legiscan.com/CA/bill/SB1047/2024",
            "published_date": date.today() - timedelta(days=14),
            "relevance_score": 8.0,
            "primary_vertical": "ai_infrastructure",
            "action_type": "legislation",
            "urgency": "monitor",
            "client_impact_summary": "California's SB-1047 would impose safety testing and reporting requirements on developers of frontier AI models exceeding specified compute thresholds. The bill creates a new regulatory body with enforcement authority and establishes liability frameworks for catastrophic harm caused by covered AI systems. This bill could set a national precedent for AI model governance.",
            "status": "reviewed",
            "sub_categories": ["ai_safety_governance", "model_licensing"],
            "entities": [{"name": "California State Legislature", "type": "legislature"}],
        },
        {
            "title": "NIST Releases Updated AI Risk Management Framework (AI RMF 1.1)",
            "source_name": "nist",
            "original_url": "https://www.nist.gov/ai-rmf-1-1",
            "published_date": date.today() - timedelta(days=20),
            "relevance_score": 7.0,
            "primary_vertical": "both",
            "action_type": "standard",
            "urgency": "background",
            "client_impact_summary": "NIST has published version 1.1 of the AI Risk Management Framework, incorporating new guidance on generative AI risks, autonomous system safety, and cross-cutting societal impacts. While voluntary, the framework is increasingly referenced by regulators and in procurement requirements.",
            "status": "new",
            "sub_categories": ["ai_safety_governance"],
            "entities": [{"name": "National Institute of Standards and Technology", "type": "agency"}],
        },
        {
            "title": "SEC Proposes AI-Specific Disclosure Requirements for Public Companies",
            "source_name": "sec_edgar",
            "original_url": "https://www.sec.gov/rules/proposed/2024/ai-disclosure",
            "published_date": date.today() - timedelta(days=12),
            "relevance_score": 7.0,
            "primary_vertical": "ai_infrastructure",
            "action_type": "proposed_rule",
            "urgency": "monitor",
            "client_impact_summary": "The SEC has proposed rules requiring public companies to disclose material use of AI in their operations, including risks associated with AI systems, governance frameworks, and material AI-related expenditures. This particularly affects tech companies with significant AI infrastructure investments.",
            "status": "new",
            "sub_categories": ["securities", "ai_safety_governance"],
            "key_dates": [{"date": date.today() + timedelta(days=75), "description": "Comment period ends"}],
            "entities": [{"name": "Securities and Exchange Commission", "type": "agency"}],
        },
        {
            "title": "FTC Enforcement Action Against AI-Powered Hiring Platform for Discriminatory Practices",
            "source_name": "federal_register",
            "original_url": "https://www.ftc.gov/enforcement/2024/ai-hiring-discrimination",
            "published_date": date.today() - timedelta(days=8),
            "relevance_score": 7.0,
            "primary_vertical": "ai_infrastructure",
            "action_type": "enforcement",
            "urgency": "monitor",
            "client_impact_summary": "The FTC has brought its first enforcement action specifically targeting algorithmic discrimination in AI-powered hiring tools. The action alleges violations of Section 5 of the FTC Act, establishing that AI systems used in employment decisions must be tested for disparate impact. This signals increased regulatory scrutiny of AI deployment in HR contexts.",
            "status": "new",
            "sub_categories": ["employment_labor", "ai_safety_governance"],
            "entities": [{"name": "Federal Trade Commission", "type": "agency"}],
        },
        {
            "title": "New York Times v. OpenAI: Court Denies Motion to Dismiss Copyright Claims",
            "source_name": "courtlistener",
            "original_url": "https://www.courtlistener.com/docket/nyt-v-openai-2024",
            "published_date": date.today() - timedelta(days=15),
            "relevance_score": 8.0,
            "primary_vertical": "ai_infrastructure",
            "action_type": "litigation",
            "urgency": "monitor",
            "client_impact_summary": "A federal judge has denied OpenAI's motion to dismiss The New York Times' copyright infringement claims, allowing the landmark case to proceed to discovery. The court's ruling suggests that training AI models on copyrighted content may not qualify as fair use under certain circumstances. This decision will shape the legal landscape for AI model training data practices.",
            "status": "flagged",
            "sub_categories": ["ip_copyright", "data_rights"],
            "entities": [
                {"name": "OpenAI", "type": "company"},
                {"name": "The New York Times", "type": "company"},
                {"name": "U.S. District Court SDNY", "type": "court"},
            ],
        },
        {
            "title": "UK DSIT Publishes AI Safety Institute Inspection Framework",
            "source_name": "uk_gov",
            "original_url": "https://www.gov.uk/government/publications/ai-safety-institute-inspection-framework",
            "published_date": date.today() - timedelta(days=18),
            "relevance_score": 6.0,
            "primary_vertical": "both",
            "action_type": "guidance",
            "urgency": "background",
            "client_impact_summary": "The UK's AI Safety Institute has published its framework for inspecting frontier AI models, including evaluation protocols for autonomous capabilities and infrastructure security. While currently voluntary, this framework signals the direction of UK AI regulation and may become mandatory.",
            "status": "new",
            "sub_categories": ["ai_safety_governance"],
            "entities": [{"name": "UK Department for Science, Innovation and Technology", "type": "agency"}],
        },
        {
            "title": "OSHA Issues Request for Information on AI and Robotics Workplace Safety",
            "source_name": "federal_register",
            "original_url": "https://www.federalregister.gov/documents/2024/osha-ai-robotics-rfi",
            "published_date": date.today() - timedelta(days=6),
            "relevance_score": 7.0,
            "primary_vertical": "autonomous_systems",
            "action_type": "comment_period",
            "urgency": "monitor",
            "client_impact_summary": "OSHA has issued a Request for Information seeking public input on workplace safety implications of AI-powered robots and autonomous systems. The RFI covers collaborative robots, autonomous mobile robots in warehouses, and AI-driven manufacturing equipment. This is the first step toward potential new OSHA standards for human-robot interaction.",
            "status": "new",
            "sub_categories": ["humanoid_robotics", "employment_labor", "product_liability"],
            "key_dates": [{"date": date.today() + timedelta(days=90), "description": "RFI response deadline"}],
            "entities": [{"name": "Occupational Safety and Health Administration", "type": "agency"}],
        },
        {
            "title": "Colorado AI Act: Governor Signs Comprehensive AI Consumer Protection Law",
            "source_name": "legiscan",
            "original_url": "https://legiscan.com/CO/bill/SB205/2024",
            "published_date": date.today() - timedelta(days=25),
            "relevance_score": 8.0,
            "primary_vertical": "both",
            "action_type": "legislation",
            "urgency": "immediate",
            "client_impact_summary": "Colorado has enacted one of the most comprehensive state AI consumer protection laws, requiring deployers and developers of 'high-risk AI systems' to conduct impact assessments, provide consumer disclosures, and implement risk management programs. The law applies to AI systems making consequential decisions in areas including employment, financial services, healthcare, and housing.",
            "status": "new",
            "sub_categories": ["ai_safety_governance", "privacy_data"],
            "key_dates": [{"date": date.today() + timedelta(days=300), "description": "Law takes effect"}],
            "entities": [{"name": "Colorado General Assembly", "type": "legislature"}],
        },
        {
            "title": "ISO/IEC 42001: Information Technology — AI Management System Standard Published",
            "source_name": "nist",
            "original_url": "https://www.iso.org/standard/81230.html",
            "published_date": date.today() - timedelta(days=30),
            "relevance_score": 6.0,
            "primary_vertical": "both",
            "action_type": "standard",
            "urgency": "background",
            "client_impact_summary": "ISO/IEC has published the first international AI management system standard (42001), providing a framework for organizations to establish, implement, and improve their AI management systems. This standard is expected to become a key reference point for demonstrating AI governance compliance globally.",
            "status": "new",
            "sub_categories": ["ai_safety_governance"],
            "entities": [{"name": "ISO/IEC JTC 1/SC 42", "type": "standards_body"}],
        },
        {
            "title": "DOD Issues Updated Policy on Autonomous Weapons Systems",
            "source_name": "federal_register",
            "original_url": "https://www.defense.gov/policies/autonomous-weapons-2024",
            "published_date": date.today() - timedelta(days=22),
            "relevance_score": 7.0,
            "primary_vertical": "autonomous_systems",
            "action_type": "guidance",
            "urgency": "monitor",
            "client_impact_summary": "The Department of Defense has updated its directive on autonomous weapons systems, establishing new review processes for AI-enabled weapon platforms and expanding the definition of systems requiring senior-level approval. Defense contractors developing autonomous systems must review updated compliance requirements.",
            "status": "new",
            "sub_categories": ["defense_autonomous", "ai_safety_governance"],
            "entities": [{"name": "Department of Defense", "type": "agency"}],
        },
        {
            "title": "FDA Draft Guidance on AI/ML-Enabled Medical Devices: Predetermined Change Control Plans",
            "source_name": "federal_register",
            "original_url": "https://www.fda.gov/regulatory-information/search-fda-guidance-documents/ai-ml-predetermined-change-control",
            "published_date": date.today() - timedelta(days=11),
            "relevance_score": 7.0,
            "primary_vertical": "autonomous_systems",
            "action_type": "guidance",
            "urgency": "monitor",
            "client_impact_summary": "The FDA has issued draft guidance establishing a framework for predetermined change control plans (PCCPs) for AI/ML-enabled medical devices. This allows manufacturers to specify planned modifications to their algorithms without requiring new premarket submissions, provided changes fall within pre-authorized parameters. This is significant for surgical robotics and AI diagnostic companies.",
            "status": "new",
            "sub_categories": ["medical_robotics", "ai_safety_governance"],
            "key_dates": [{"date": date.today() + timedelta(days=60), "description": "Comment period ends"}],
            "entities": [{"name": "Food and Drug Administration", "type": "agency"}],
        },
    ]

    for item_data in sample_items:
        existing = (
            db.query(RegulatoryItem)
            .filter(RegulatoryItem.original_url == item_data["original_url"])
            .first()
        )
        if existing:
            continue

        sub_cat_names = item_data.pop("sub_categories", [])
        key_dates_data = item_data.pop("key_dates", [])
        entities_data = item_data.pop("entities", [])

        item = RegulatoryItem(**item_data)
        db.add(item)
        db.flush()

        # Add sub-categories
        for cat_name in sub_cat_names:
            if cat_name in categories:
                item.sub_categories.append(categories[cat_name])

        # Add key dates
        for kd in key_dates_data:
            db.add(KeyDate(
                regulatory_item_id=item.id,
                date=kd["date"],
                description=kd["description"],
            ))

        # Add related entities
        for ent in entities_data:
            existing_ent = db.query(RelatedEntity).filter(RelatedEntity.name == ent["name"]).first()
            if not existing_ent:
                existing_ent = RelatedEntity(name=ent["name"], entity_type=ent.get("type"))
                db.add(existing_ent)
                db.flush()
            item.related_entities.append(existing_ent)

    db.commit()
    print(f"Seeded {len(sample_items)} sample regulatory items.")


def main():
    database_url = os.environ.get("DATABASE_URL", settings.database_url)
    engine = create_engine(database_url)

    # Create tables if they don't exist
    Base.metadata.create_all(engine)

    with Session(engine) as db:
        seed_source_configs(db)
        categories = seed_subcategories(db)
        seed_sample_items(db, categories)

    print("Seeding complete.")


if __name__ == "__main__":
    main()
