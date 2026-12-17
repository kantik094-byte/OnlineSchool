from dataclasses import dataclass
from uuid import UUID

from app.application.exceptions import QuestionAlreadyUsedError, SectionNotFoundError, QuestionNotFoundError
from app.application.interfaces.unit_of_work import UnitOfWork
from app.application.services.course_access import CourseAccessService
from app.application.services.section_items import SectionItems
from app.domain.ordering import close_gap


@dataclass(slots=True)
class DeleteQuestionCommand:
    question_id: UUID


class DeleteQuestionUseCase:
    def __init__(self, uow: UnitOfWork, access: CourseAccessService) -> None:
        self.uow = uow
        self.access = access

    async def execute(self, command: DeleteQuestionCommand) -> None:
        question = await self.access.ensure_can_manage_question(command.question_id)

        # блокируем родителя
        section = await self.uow.sections.get_for_update(question.section_id)
        if section is None:
            raise SectionNotFoundError('Section not found.')

        has_attempts = await self.uow.question_attempts.exists_by_question_id(command.question_id)
        if has_attempts:
            raise QuestionAlreadyUsedError('Question already has student attempts and cannot be deleted safely.')

        items = await SectionItems.load(self.uow, section)
        question = items.find_question(command.question_id)
        if question is None:
            raise QuestionNotFoundError('Question not found.')

        changed = close_gap(items.without(question.id), question.position)

        section.remove_question(command.question_id)
        await self.uow.questions.remove(question)
        await self.uow.sections.update(section)
        await items.save_positions(changed)

        await self.uow.commit()





