from datetime import datetime, timedelta

import structlog

from app.tasks.celery_app import celery_app
from app.models.base import SessionLocal
from app.models.source_config import SourceConfig
from app.services.ingestion import IngestionService
from app.utils.alerts import send_alert

logger = structlog.get_logger()


@celery_app.task(bind=True, max_retries=3, default_retry_delay=300)
def fetch_source(self, source_name: str) -> dict:
    """Fetch new items from a specific source."""
    db = SessionLocal()
    try:
        service = IngestionService(db)
        count = service.ingest_from_source(source_name)
        return {"source": source_name, "items_ingested": count, "status": "ok"}
    except Exception as e:
        logger.error("fetch_task_failed", source=source_name, error=str(e))
        try:
            self.retry(exc=e)
        except self.MaxRetriesExceededError:
            send_alert(
                f"Source '{source_name}' has failed after {self.max_retries} retries: {e}",
                level="error",
            )
            return {"source": source_name, "status": "failed", "error": str(e)}
    finally:
        db.close()


@celery_app.task
def fetch_all_sources() -> dict:
    """Fetch from all enabled sources."""
    db = SessionLocal()
    results = {}
    try:
        sources = db.query(SourceConfig).filter(SourceConfig.enabled == True).all()
        for source in sources:
            # Check if it's due based on polling interval
            if source.last_fetched:
                next_due = source.last_fetched + timedelta(minutes=source.polling_interval_minutes)
                if datetime.utcnow() < next_due:
                    results[source.name] = "skipped (not due)"
                    continue

            fetch_source.delay(source.name)
            results[source.name] = "queued"

        return results
    finally:
        db.close()


@celery_app.task
def daily_health_check() -> dict:
    """Run daily health check and send alerts for failing sources."""
    db = SessionLocal()
    try:
        cutoff = datetime.utcnow() - timedelta(hours=24)
        failing_sources = (
            db.query(SourceConfig)
            .filter(
                SourceConfig.enabled == True,
                SourceConfig.last_success < cutoff,
            )
            .all()
        )

        report = {
            "timestamp": datetime.utcnow().isoformat(),
            "failing_sources": [],
        }

        for source in failing_sources:
            report["failing_sources"].append({
                "name": source.name,
                "last_success": source.last_success.isoformat() if source.last_success else "never",
                "last_error": source.last_error,
            })

        if failing_sources:
            source_names = ", ".join(s.name for s in failing_sources)
            send_alert(
                f"The following sources have not succeeded in 24+ hours: {source_names}",
                level="error",
            )

        # Report totals
        from app.models.regulatory_item import RegulatoryItem
        total_items = db.query(RegulatoryItem).count()
        recent_items = db.query(RegulatoryItem).filter(RegulatoryItem.ingested_at >= cutoff).count()

        report["total_items"] = total_items
        report["items_last_24h"] = recent_items

        logger.info("health_check_complete", **report)
        return report
    finally:
        db.close()
