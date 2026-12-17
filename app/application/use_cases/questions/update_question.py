from dataclasses import dataclass
from uuid import UUID

from app.application.exceptions import (
    QuestionAlreadyUsedError,
    QuestionNotFoundError, SectionNotFoundError,
)
from app.application.interfaces.unit_of_work import UnitOfWork
from app.application.services.course_access import CourseAccessService
from app.application.services.section_items import SectionItems
from app.domain.entities.question import Question, QuestionType
from app.domain.ordering import check_insert_position, move_position


@dataclass(slots=True)
class UpdateQuestionCommand:
    question_id: UUID
    text: str
    position: int
    question_type: QuestionType
    max_attempts: int
    reward_points: int


class UpdateQuestionUseCase:
    def __init__(self, uow: UnitOfWork, access: CourseAccessService) -> None:
        self.uow = uow
        self.access = access

    async def execute(self, command: UpdateQuestionCommand) -> Question:
        question = await self.access.ensure_can_manage_question(command.question_id)

        # Блокируем родителя
        section = await self.uow.sections.get_for_update(question.section_id)
        if section is None:
            raise SectionNotFoundError('Section not found.')

        has_attempts = await self.uow.question_attempts.exists_by_question_id(question.id)
        if has_attempts:
            raise QuestionAlreadyUsedError('Question already has student attempts and cannot be changed safely.')


        # При обновлении вопроса (если обновляется позиция), необходимо закрыть гэп на старом месте и открыть окно на новом
        # Обновлять позиции нужно как у лекций, так и у вопросов
        items = await SectionItems.load(self.uow, section)
        question = items.find_question(command.question_id)
        if question is None:
            raise QuestionNotFoundError('Question not found.')

        siblings = items.without(question.id)
        check_insert_position(siblings, command.position)
        changed = move_position(siblings, question.position, command.position)

        question.update(
            text=command.text,
            position=command.position,
            question_type=command.question_type,
            max_attempts=command.max_attempts,
            reward_points=command.reward_points,
        )

        await items.save_positions(changed)
        await self.uow.questions.update(question)
        await self.uow.commit()
        return question