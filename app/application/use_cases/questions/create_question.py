from dataclasses import dataclass
from uuid import UUID, uuid4

from app.application.exceptions import SectionNotFoundError
from app.application.interfaces.unit_of_work import UnitOfWork
from app.application.services.course_access import CourseAccessService
from app.application.services.section_items import SectionItems
from app.domain.entities.question import Question, QuestionType
from app.domain.ordering import check_insert_position, make_room


@dataclass(slots=True)
class CreateQuestionCommand:
    section_id: UUID
    text: str
    position: int
    question_type: QuestionType
    max_attempts: int
    reward_points: int


class CreateQuestionUseCase:
    def __init__(self, uow: UnitOfWork, access: CourseAccessService) -> None:
        self.uow = uow
        self.access = access

    async def execute(self, command: CreateQuestionCommand) -> Question:
        await self.access.ensure_can_manage_section(command.section_id)

        section = await self.uow.sections.get_for_update(command.section_id)
        if section is None:
            raise SectionNotFoundError('Section not found.')

        # Необходимо обновить позиции не только лекций, но и вопросов
        items = await SectionItems.load(self.uow, section)
        check_insert_position(items.all, command.position)
        await items.save_positions(make_room(items.all, command.position))

        question = Question(
            id=uuid4(),
            section_id=command.section_id,
            text=command.text,
            position=command.position,
            question_type=command.question_type,
            max_attempts=command.max_attempts,
            reward_points=command.reward_points,
        )

        section.add_question(question.id)
        await self.uow.questions.add(question)
        await self.uow.sections.update(section)
        await self.uow.commit()

        return question