from uuid import UUID

from app.application.exceptions import (
    AccessDeniedError,
    CourseModuleNotFoundError,
    CourseNotFoundError,
    LectureNotFoundError,
    QuestionNotFoundError,
    SectionNotFoundError, AnswerOptionNotFoundError,
)
from app.application.interfaces.services.identity_provider import IdentityProvider
from app.application.interfaces.unit_of_work import UnitOfWork
from app.domain.entities import Course, Lecture, Module, Question, QuestionAttempt, Section, User, AnswerOption


class CourseAccessService:
    def __init__(self, uow: UnitOfWork, idp: IdentityProvider) -> None:
        self.uow = uow
        self.idp = idp

    # ---------- Навигация: найти курс по любому узлу дерева ----------

    async def _get_course(self, course_id: UUID) -> Course:
        course = await self.uow.courses.get_by_id(course_id)
        if course is None:
            raise CourseNotFoundError('Course not found.')
        return course

    async def _get_module_with_course(self, module_id: UUID) -> tuple[Module, Course]:
        module = await self.uow.modules.get_by_id(module_id)
        if module is None:
            raise CourseModuleNotFoundError('Module not found.')
        return module, await self._get_course(module.course_id)

    async def _get_section_with_course(self, section_id: UUID) -> tuple[Section, Course]:
        section = await self.uow.sections.get_by_id(section_id)
        if section is None:
            raise SectionNotFoundError('Section not found.')
        _, course = await self._get_module_with_course(section.module_id)
        return section, course

    async def _get_question_with_course(self, question_id: UUID) -> tuple[Question, Course]:
        question = await self.uow.questions.get_by_id(question_id)
        if question is None:
            raise QuestionNotFoundError('Question not found.')
        _, course = await self._get_section_with_course(question.section_id)
        return question, course

    async def _get_answer_option_with_course(self, answer_option_id: UUID) -> tuple[AnswerOption, Course]:
        answer_option = await self.uow.answer_options.get_by_id(answer_option_id)
        if answer_option is None:
            raise AnswerOptionNotFoundError('Answer option not found.')
        _, course = await self._get_question_with_course(answer_option.question_id)
        return answer_option, course

    async def _get_lecture_with_course(self, lecture_id: UUID) -> tuple[Lecture, Course]:
        lecture = await self.uow.lectures.get_by_id(lecture_id)
        if lecture is None:
            raise LectureNotFoundError('Lecture not found.')
        _, course = await self._get_section_with_course(lecture.section_id)
        return lecture, course

    # ---------- Политика: правило берётся из домена ----------

    async def _require_content_manager(self) -> User:
        user = await self.idp.get_current_user()
        if not user.can_manage_learning_content():
            raise AccessDeniedError('User cannot manage learning content.')
        return user

    @staticmethod
    def _require_owner(user: User, course: Course) -> None:
        if not user.can_manage_course(course):
            raise AccessDeniedError('User cannot manage this course.')

    # ---------- Роль, без ресурса ----------

    async def ensure_can_create_course(self) -> User:
        return await self._require_content_manager()

    async def ensure_can_take_learning_activities(self) -> User:
        user = await self.idp.get_current_user()
        if not user.can_take_learning_activities():
            raise AccessDeniedError('User cannot take learning activities.')
        return user

    # ---------- Управление (создание, изменение, удаление) ----------

    async def ensure_can_manage_course(self, course_id: UUID) -> Course:
        user = await self._require_content_manager()
        course = await self._get_course(course_id)
        self._require_owner(user, course)
        return course

    async def ensure_can_manage_module(self, module_id: UUID) -> Module:
        user = await self._require_content_manager()
        module, course = await self._get_module_with_course(module_id)
        self._require_owner(user, course)
        return module

    async def ensure_can_manage_section(self, section_id: UUID) -> Section:
        user = await self._require_content_manager()
        section, course = await self._get_section_with_course(section_id)
        self._require_owner(user, course)
        return section

    async def ensure_can_manage_question(self, question_id: UUID) -> Question:
        user = await self._require_content_manager()
        question, course = await self._get_question_with_course(question_id)
        self._require_owner(user, course)
        return question


    async def ensure_can_manage_answer_option(self, answer_id: UUID) -> AnswerOption:
        user = await self._require_content_manager()
        answer_option, course = await self._get_answer_option_with_course(answer_id)
        self._require_owner(user, course)
        return answer_option

    async def ensure_can_manage_lecture(self, lecture_id: UUID) -> Lecture:
        user = await self._require_content_manager()
        lecture, course = await self._get_lecture_with_course(lecture_id)
        self._require_owner(user, course)
        return lecture

    # ---------- Чтение ----------

    async def ensure_can_view_attempt(self, attempt: QuestionAttempt) -> None:
        user = await self.idp.get_current_user()
        if attempt.belongs_to(user.id):
            return
        _, course = await self._get_question_with_course(attempt.question_id)
        if not user.can_view_course_results(course):
            raise AccessDeniedError('User cannot view question results.')
