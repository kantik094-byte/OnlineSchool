from dataclasses import dataclass
from uuid import UUID

from app.application.exceptions import LectureNotFoundError, SectionNotFoundError
from app.application.interfaces.unit_of_work import UnitOfWork
from app.application.services.course_access import CourseAccessService
from app.application.services.section_items import SectionItems
from app.domain.entities.lecture import Lecture
from app.domain.ordering import check_insert_position, move_position


@dataclass(slots=True)
class UpdateLectureCommand:
    lecture_id: UUID
    title: str
    content: str
    position: int


class UpdateLectureUseCase:
    def __init__(self, uow: UnitOfWork, access: CourseAccessService) -> None:
        self.uow = uow
        self.access = access

    async def execute(self, command: UpdateLectureCommand) -> Lecture:
        lecture = await self.access.ensure_can_manage_lecture(command.lecture_id)

        # Блокируем родителя
        section = await self.uow.sections.get_for_update(lecture.section_id)
        if section is None:
            raise SectionNotFoundError('Section not found.')

        # При обновлении лекции (если обновляется позиция), необходимо закрыть гэп на старом месте и открыть окно на новом
        # Обновлять позиции нужно как у лекций, так и у вопросов
        items = await SectionItems.load(self.uow, section)
        lecture = items.find_lecture(command.lecture_id)
        if lecture is None:
            raise LectureNotFoundError('Lecture not found.')

        siblings = items.without(lecture.id)
        check_insert_position(siblings, command.position)
        changed = move_position(siblings, lecture.position, command.position)

        lecture.update(
            title=command.title,
            content=command.content,
            position=command.position,
        )

        await items.save_positions(changed)
        await self.uow.lectures.update(lecture)
        await self.uow.commit()

        return lecture
