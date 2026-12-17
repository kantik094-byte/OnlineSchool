from dataclasses import dataclass
from uuid import UUID, uuid4

from app.application.exceptions import SectionNotFoundError
from app.application.interfaces.unit_of_work import UnitOfWork
from app.application.services.course_access import CourseAccessService
from app.application.services.section_items import SectionItems
from app.domain.entities.lecture import Lecture
from app.domain.ordering import make_room, check_insert_position


@dataclass(slots=True)
class CreateLectureCommand:
    section_id: UUID
    title: str
    content: str
    position: int


class CreateLectureUseCase:
    def __init__(self, uow: UnitOfWork, access: CourseAccessService) -> None:
        self.uow = uow
        self.access = access

    async def execute(self, command: CreateLectureCommand) -> Lecture:
        await self.access.ensure_can_manage_section(command.section_id)

        section = await self.uow.sections.get_for_update(command.section_id)
        if section is None:
            raise SectionNotFoundError('Section not found.')

        # Необходимо обновить позиции не только лекций, но и вопросов
        items = await SectionItems.load(self.uow, section)
        check_insert_position(items.all, command.position)
        await items.save_positions(make_room(items.all, command.position))

        lecture = Lecture(
            id=uuid4(),
            section_id=command.section_id,
            title=command.title,
            content=command.content,
            position=command.position,
        )

        section.add_lecture(lecture.id)
        await self.uow.lectures.add(lecture)
        await self.uow.sections.update(section)
        await self.uow.commit()
        return lecture
