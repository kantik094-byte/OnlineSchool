from dataclasses import dataclass
from uuid import UUID

from app.application.exceptions import AnswerOptionNotFoundError, QuestionAlreadyUsedError, QuestionNotFoundError
from app.application.interfaces.unit_of_work import UnitOfWork
from app.application.services.course_access import CourseAccessService
from app.domain.ordering import close_gap


@dataclass(slots=True)
class DeleteAnswerOptionCommand:
    answer_option_id: UUID


class DeleteAnswerOptionUseCase:
    def __init__(self, uow: UnitOfWork, access: CourseAccessService) -> None:
        self.uow = uow
        self.access = access

    async def execute(self, command: DeleteAnswerOptionCommand) -> None:
        answer_option = await self.access.ensure_can_manage_answer_option(command.answer_option_id)

        question = await self.uow.questions.get_for_update(answer_option.question_id)
        if question is None:
            raise QuestionNotFoundError('Question not found.')

        has_attempts = await self.uow.question_attempts.exists_by_question_id(question.id)
        if has_attempts:
            raise QuestionAlreadyUsedError('Question already has student attempts and cannot be deleted safely.')

        siblings = await self.uow.answer_options.get_by_ids(question.answer_option_ids)

        answer_option = next((item for item in siblings if item.id == command.answer_option_id), None)
        if answer_option is None:
            raise AnswerOptionNotFoundError('Answer option not found.')

        siblings_without_update_item = [item for item in siblings if item.id != answer_option.id]

        question.validate_answer_options_configuration(siblings_without_update_item)
        question.remove_answer_option(answer_option.id)

        await self.uow.answer_options.remove(answer_option)
        await self.uow.answer_options.update_many(close_gap(siblings_without_update_item, answer_option.position))

        await self.uow.commit()


