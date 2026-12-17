from dataclasses import dataclass
from uuid import UUID

from app.application.dto.course_structure import (
    CourseStructureDTO,
    LectureStructureDTO,
    ModuleStructureDTO,
    SectionStructureDTO,
)
from app.application.exceptions import CourseNotFoundError
from app.application.interfaces.repositories import CourseRepository, ModuleRepository, SectionRepository, LectureRepository


@dataclass(slots=True)
class GetCourseStructureQuery:
    course_id: UUID


class GetCourseStructureUseCase:
    def __init__(
        self,
        course_repository: CourseRepository,
        module_repository: ModuleRepository,
        section_repository: SectionRepository,
        lecture_repository: LectureRepository,
    ) -> None:
        self.course_repository = course_repository
        self.module_repository = module_repository
        self.section_repository = section_repository
        self.lecture_repository = lecture_repository

    async def execute(self, query: GetCourseStructureQuery) -> CourseStructureDTO:
        course = await self.course_repository.get_by_id(query.course_id)
        if course is None:
            raise CourseNotFoundError("Course not found.")

        modules = await self.module_repository.get_by_ids(course.module_ids)
        sections = await self.section_repository.get_by_ids([sid for m in modules for sid in m.section_ids])
        lectures = await self.lecture_repository.get_by_ids([lid for s in sections for lid in s.lecture_ids])
        sections_by_id = {s.id: s for s in sections}
        lectures_by_id = {l.id: l for l in lectures}

        module_dtos: list[ModuleStructureDTO] = []

        for module in sorted(modules, key=lambda item: item.position):
            module_sections = [sections_by_id[i] for i in module.section_ids if i in sections_by_id]
            section_dtos: list[SectionStructureDTO] = []

            for section in sorted(module_sections, key=lambda item: item.position):
                section_lectures = [lectures_by_id[i] for i in section.lecture_ids if i in lectures_by_id]
                lecture_dtos = [
                    LectureStructureDTO(
                        id=lecture.id,
                        title=lecture.title,
                        position=lecture.position,
                    )
                    for lecture in sorted(section_lectures, key=lambda item: item.position)
                ]
                section_dtos.append(
                    SectionStructureDTO(
                        id=section.id,
                        title=section.title,
                        description=section.description,
                        position=section.position,
                        lectures=lecture_dtos,
                        question_ids=list(section.question_ids),
                    )
                )

            module_dtos.append(
                ModuleStructureDTO(
                    id=module.id,
                    title=module.title,
                    description=module.description,
                    position=module.position,
                    sections=section_dtos,
                )
            )

        return CourseStructureDTO(
            id=course.id,
            title=course.title,
            description=course.description,
            modules=module_dtos,
        )