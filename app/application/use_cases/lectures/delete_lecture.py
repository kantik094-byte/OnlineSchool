from dataclasses import dataclass
from uuid import UUID

from app.application.exceptions import LectureNotFoundError, SectionNotFoundError
from app.application.interfaces.unit_of_work import UnitOfWork
from app.application.services.course_access import CourseAccessService
from app.application.services.section_items import SectionItems
from app.domain.ordering import close_gap


@dataclass(slots=True)
class DeleteLectureCommand:
    lecture_id: UUID



class DeleteLectureUseCase:
    def __init__(self, uow: UnitOfWork, access: CourseAccessService) -> None:
        self.uow = uow
        self.access = access

    async def execute(self, command: DeleteLectureCommand) -> None:
        lecture = await self.access.ensure_can_manage_lecture(command.lecture_id)

        # Блокируем родителя
        section = await self.uow.sections.get_for_update(lecture.section_id)
        if section is None:
            raise SectionNotFoundError('Section not found.')

        # При удалении лекции, необходимо обновить позиции не только лекций, но и вопросов
        items = await SectionItems.load(self.uow, section)
        lecture = items.find_lecture(command.lecture_id)
        if lecture is None:
            raise LectureNotFoundError('Lecture not found.')

        changed = close_gap(items.without(lecture.id), lecture.position)

        section.remove_lecture(command.lecture_id)
        await self.uow.lectures.remove(lecture)
        await self.uow.sections.update(section)
        await items.save_positions(changed)

        await self.uow.commit()


