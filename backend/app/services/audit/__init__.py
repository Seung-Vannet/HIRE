"""Audit service package."""

from backend.app.services.audit.audit_service import log_audit_event

__all__ = ["log_audit_event"]
