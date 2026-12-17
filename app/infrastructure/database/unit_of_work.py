from sqlalchemy.ext.asyncio import AsyncSession

from app.application.interfaces.unit_of_work import UnitOfWork
from app.infrastructure.database.repositories import (
    SqlAlchemyCourseRepository,
    SqlAlchemyLectureRepository,
    SqlAlchemyModuleRepository,
    SqlAlchemySectionRepository,
    SqlAlchemyUserRepository, SqlAlchemyQuestionRepository, SqlAlchemyAnswerOptionRepository, SqlAlchemyQuestionAttemptRepository,
)
from app.infrastructure.database.repositories.progress_repository import SqlAlchemyProgressRepository


class SqlAlchemyUnitOfWork(UnitOfWork):

    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self.courses = SqlAlchemyCourseRepository(self._session)
        self.modules = SqlAlchemyModuleRepository(self._session)
        self.sections = SqlAlchemySectionRepository(self._session)
        self.lectures = SqlAlchemyLectureRepository(self._session)
        self.users = SqlAlchemyUserRepository(self._session)
        self.questions = SqlAlchemyQuestionRepository(self._session)
        self.answer_options = SqlAlchemyAnswerOptionRepository(self._session)
        self.question_attempts = SqlAlchemyQuestionAttemptRepository(self._session)
        self.progress = SqlAlchemyProgressRepository(self._session)

    # def __init__(
    #     self,
    #     session_factory: async_sessionmaker[AsyncSession] | None = None,
    #     session: AsyncSession | None = None,
    # ) -> None:
    #     self.session_factory = session_factory
    #     self._external_session = session
    #     self.session: AsyncSession | None = session

    # async def __aenter__(self) -> 'SqlAlchemyUnitOfWork':
    #     if self.session is None:
    #         if self.session_factory is None:
    #             raise RuntimeError('Session factory is required when session is not provided.')
    #         self.session = self.session_factory()
    #
    #     self.courses = SqlAlchemyCourseRepository(self.session)
    #     self.modules = SqlAlchemyModuleRepository(self.session)
    #     self.sections = SqlAlchemySectionRepository(self.session)
    #     self.lectures = SqlAlchemyLectureRepository(self.session)
    #     self.users = SqlAlchemyUserRepository(self.session)

    # async def __aexit__(self, exc_type, exc, tb) -> None:
    #     if self._session is None:
    #         return
    #     if exc_type is not None:
    #         await self.rollback()
    #     if self._external_session is None:
    #         await self.session.close()
    #         self.session = None

    async def commit(self) -> None:
        # if self.session is not None:
            await self._session.commit()

    async def rollback(self) -> None:
        # if self.session is not None:
            await self._session.rollback()