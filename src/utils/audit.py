from sqlalchemy.ext.asyncio import AsyncSession
from ..models.audit_log import AuditLog
import json


class AuditService:
    @staticmethod
    async def log(
        db: AsyncSession,
        action: str,
        entity_type: str,
        entity_id: int = None,
        user_id: int = None,
        admin_id: int = None,
        details: dict = None,
        ip_address: str = None
    ):
        log_entry = AuditLog(
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            user_id=user_id,
            admin_id=admin_id,
            details=json.dumps(details) if details else None,
            ip_address=ip_address
        )
        db.add(log_entry)
        await db.flush()
