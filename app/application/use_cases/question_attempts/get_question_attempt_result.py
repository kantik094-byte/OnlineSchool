from dataclasses import dataclass
from uuid import UUID

from app.application.dto.question_attempt import QuestionAttemptResultDTO
from app.application.exceptions import QuestionAttemptNotFoundError
from app.application.interfaces.unit_of_work import UnitOfWork
from app.application.services.course_access import CourseAccessService



@dataclass(slots=True)
class GetQuestionAttemptResultQuery:
    attempt_id: UUID


class GetQuestionAttemptResultUseCase:
    def __init__(self, uow: UnitOfWork, access: CourseAccessService) -> None:
        self.uow = uow
        self.access = access

    async def execute(self, command: GetQuestionAttemptResultQuery, ) -> QuestionAttemptResultDTO:

        attempt = await self.uow.question_attempts.get_by_id(command.attempt_id)
        if attempt is None:
            raise QuestionAttemptNotFoundError('Question attempt not found.')

        await self.access.ensure_can_view_attempt(attempt)

        return QuestionAttemptResultDTO(
            attempt_id=attempt.id,
            question_id=attempt.question_id,
            attempt_number=attempt.attempt_number,
            result_status=attempt.result_status,
            awarded_points=attempt.awarded_points,
            checked_at=attempt.checked_at,
            selected_option_ids=list(attempt.selected_option_ids),
        )
