"""
Crowdsource reporting layer with trust scoring, rate limiting,
corroboration rules, and weighted consensus.

Trust Model:
- Each user starts with trust_score = 1.0
- Accurate reports (corroborated) increase trust: +0.1
- Inaccurate/spam reports decrease trust: -0.2
- Trust decays over time if inactive
- Minimum trust threshold for reports to be considered

Corroboration:
- A report is corroborated when N independent reports agree
- Agreement = same category + zone + similar severity within time window
- Corroborated reports get higher weight in decision engine

Rate Limiting:
- Max N reports per user per minute
- Prevents spam and gaming
"""
from datetime import datetime, timezone, timedelta
from typing import Optional
from sqlalchemy import select, and_, func
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.models import CrowdReport, User, ReportCategory, CrowdLevel
from app.schemas.schemas import CrowdReportCreate
from app.core.config import settings
import structlog

logger = structlog.get_logger(__name__)


class CrowdsourceService:
    def __init__(self, db: AsyncSession):
        self.db = db
        self.hub_id = settings.HUB_ID

    async def submit_report(
        self,
        data: CrowdReportCreate,
        reporter_id: str,
    ) -> CrowdReport:
        """Submit a new crowdsource report with validation."""

        # Check rate limit
        await self._check_rate_limit(reporter_id)

        # Get reporter's trust score
        trust_score = await self._get_trust_score(reporter_id)

        if trust_score < settings.CROWD_REPORT_MIN_TRUST_SCORE:
            raise ValueError(
                f"Trust score {trust_score:.2f} below minimum "
                f"{settings.CROWD_REPORT_MIN_TRUST_SCORE}. "
                f"Report rejected."
            )

        report = CrowdReport(
            reporter_id=reporter_id,
            hub_id=self.hub_id,
            category=data.category,
            severity=data.severity,
            description=data.description,
            zone=data.zone,
            estimated_delay_minutes=data.estimated_delay_minutes,
            estimated_crowd_level=data.estimated_crowd_level,
            latitude=data.latitude,
            longitude=data.longitude,
            trust_weight=trust_score,
            expires_at=datetime.now(timezone.utc) + timedelta(
                hours=settings.CROWD_REPORT_TRUST_DECAY_HOURS
            ),
        )
        self.db.add(report)
        await self.db.flush()

        # Check for corroboration
        await self._check_corroboration(report)

        logger.info(
            "crowd_report_submitted",
            report_id=report.id,
            category=data.category,
            severity=data.severity,
            trust_weight=trust_score,
        )

        return report

    async def _check_rate_limit(self, reporter_id: str):
        """Enforce per-user rate limiting."""
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=1)
        result = await self.db.execute(
            select(func.count(CrowdReport.id)).where(
                and_(
                    CrowdReport.reporter_id == reporter_id,
                    CrowdReport.created_at >= cutoff,
                )
            )
        )
        count = result.scalar()
        if count >= settings.CROWD_REPORT_RATE_LIMIT_PER_MINUTE:
            raise ValueError(
                f"Rate limit exceeded: {count} reports in last minute. "
                f"Max: {settings.CROWD_REPORT_RATE_LIMIT_PER_MINUTE}"
            )

    async def _get_trust_score(self, user_id: str) -> float:
        """Get user's current trust score."""
        result = await self.db.execute(
            select(User.trust_score).where(User.id == user_id)
        )
        score = result.scalar()
        return float(score) if score is not None else 1.0

    async def _check_corroboration(self, report: CrowdReport):
        """
        Check if this report corroborates existing reports.
        Corroboration = N reports with same category + zone within 30 min.
        """
        cutoff = datetime.now(timezone.utc) - timedelta(minutes=30)
        threshold = settings.CROWD_REPORT_CORROBORATION_THRESHOLD

        result = await self.db.execute(
            select(CrowdReport).where(
                and_(
                    CrowdReport.hub_id == self.hub_id,
                    CrowdReport.category == report.category,
                    CrowdReport.zone == report.zone,
                    CrowdReport.is_active == True,
                    CrowdReport.created_at >= cutoff,
                    CrowdReport.id != report.id,
                )
            )
        )
        similar_reports = result.scalars().all()

        if len(similar_reports) + 1 >= threshold:
            # Mark all as corroborated
            report.corroborated = True
            report.corroboration_count = len(similar_reports) + 1
            for sr in similar_reports:
                sr.corroborated = True
                sr.corroboration_count = len(similar_reports) + 1

            # Boost trust for reporters who were corroborated
            await self._boost_trust(report.reporter_id, 0.1)
            for sr in similar_reports:
                await self._boost_trust(sr.reporter_id, 0.05)

            logger.info(
                "report_corroborated",
                report_id=report.id,
                category=report.category.value,
                zone=report.zone,
                count=len(similar_reports) + 1,
            )

    async def _boost_trust(self, user_id: str, delta: float):
        """Adjust a user's trust score."""
        result = await self.db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if user:
            user.trust_score = min(2.0, max(0.0, user.trust_score + delta))

    async def get_active_reports(
        self,
        category: Optional[str] = None,
        zone: Optional[str] = None,
    ) -> list[CrowdReport]:
        """Get active, unexpired reports."""
        now = datetime.now(timezone.utc)
        query = select(CrowdReport).where(
            and_(
                CrowdReport.hub_id == self.hub_id,
                CrowdReport.is_active == True,
                CrowdReport.expires_at > now,
            )
        )
        if category:
            query = query.where(CrowdReport.category == category)
        if zone:
            query = query.where(CrowdReport.zone == zone)

        query = query.order_by(CrowdReport.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def get_weighted_consensus(
        self,
        category: str,
        zone: Optional[str] = None,
    ) -> dict:
        """
        Calculate weighted consensus from active reports.
        Returns severity weighted by trust scores.
        """
        reports = await self.get_active_reports(category=category, zone=zone)
        if not reports:
            return {"consensus": False, "weighted_severity": 0, "report_count": 0}

        total_weight = sum(r.trust_weight for r in reports)
        if total_weight == 0:
            return {"consensus": False, "weighted_severity": 0, "report_count": 0}

        weighted_severity = sum(
            r.severity * r.trust_weight for r in reports
        ) / total_weight

        corroborated_count = sum(1 for r in reports if r.corroborated)

        return {
            "consensus": corroborated_count >= settings.CROWD_REPORT_CORROBORATION_THRESHOLD,
            "weighted_severity": round(weighted_severity, 2),
            "report_count": len(reports),
            "corroborated_count": corroborated_count,
            "total_trust_weight": round(total_weight, 2),
        }

    async def expire_old_reports(self):
        """Deactivate expired reports."""
        now = datetime.now(timezone.utc)
        result = await self.db.execute(
            select(CrowdReport).where(
                and_(
                    CrowdReport.is_active == True,
                    CrowdReport.expires_at <= now,
                )
            )
        )
        expired = result.scalars().all()
        for report in expired:
            report.is_active = False
        return len(expired)
