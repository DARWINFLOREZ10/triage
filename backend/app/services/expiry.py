from datetime import UTC, datetime, timedelta

from app.data.models import Investigation, InvestigationStatus


def expire_if_old(investigation: Investigation, ttl_minutes: int) -> bool:
    """Una propuesta antigua puede no corresponder ya a la situación actual."""
    if investigation.status != InvestigationStatus.PROPOSED:
        return False
    if datetime.now(UTC) - investigation.proposed_at <= timedelta(minutes=ttl_minutes):
        return False
    investigation.status = InvestigationStatus.EXPIRED
    return True
