"""Audit logging service."""

from typing import Any, Dict, Optional
from sqlalchemy.orm import Session
from backend.app.models.audit_log import AuditLog
from backend.app.core.logging import logger


def log_audit_event(
    db: Session,
    action: str,
    entity_type: str,
    user_id: Optional[int] = None,
    entity_id: Optional[int] = None,
    old_value: Optional[Dict[str, Any]] = None,
    new_value: Optional[Dict[str, Any]] = None,
) -> AuditLog:
    """Records an audit log entry for regulatory compliance and transparency."""
    entry = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_value=old_value,
        new_value=new_value,
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)
    logger.info(
        f"AUDIT LOG: user={user_id} action={action} entity={entity_type}:{entity_id}"
    )
    return entry
