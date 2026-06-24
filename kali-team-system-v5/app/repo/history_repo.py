"""
History repository for database operations on user episode history.
"""

from typing import Optional, List
from app.models.history_model import HistoricoAssistindo
from app.repo.base_repo import BaseRepository

class HistoricoAssistindoRepository(BaseRepository[HistoricoAssistindo]):
    """Repository for HistoricoAssistindo model."""

    def __init__(self, session):
        super().__init__(session, HistoricoAssistindo)

    async def get_by_usuario_id(self, usuario_id: str) -> List[HistoricoAssistindo]:
        """Get history for a user."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.usuario_id == usuario_id)
            .order_by(self.model.atualizado_em.desc())
        )
        return result.scalars().all()

    async def get_by_episodio_id(self, episodio_id: str) -> List[HistoricoAssistindo]:
        """Get history for an episode (who watched it)."""
        result = await self.session.execute(
            select(self.model)
            .where(self.model.episodio_id == episodio_id)
        )
        return result.scalars().all()

    async def get_by_usuario_and_episodio(self, usuario_id: str, episodio_id: str) -> Optional[HistoricoAssistindo]:
        """Get specific user-episode history."""
        result = await self.session.execute(
            select(self.model)
            .where(
                (self.model.usuario_id == usuario_id) &
                (self.model.episodio_id == episodio_id)
            )
        )
        return result.scalar_one_or_none()

    async def update_progress(self, usuario_id: str, episodio_id: str, tempo_parada: int) -> HistoricoAssistindo:
        """Update or create user episode progress."""
        hist = await self.get_by_usuario_and_episodio(usuario_id, episodio_id)
        if hist:
            hist.tempo_parada = tempo_parada
        else:
            hist = self.model(
                usuario_id=usuario_id,
                episodio_id=episodio_id,
                tempo_parada=tempo_parada
            )
            self.session.add(hist)
        await self.session.commit()
        await self.session.refresh(hist)
        return hist