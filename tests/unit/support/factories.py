from uuid import uuid4, UUID

from app.domain.entities import User, UserRole, Question, AnswerOption, QuestionAttempt
from app.domain.entities.course import Course
from app.domain.entities.lecture import Lecture
from app.domain.entities.module import Module
from app.domain.entities.question import QuestionType
from app.domain.entities.section import Section
from tests.unit.support.fakes import FakeUnitOfWork


class UserFactory:

    def get_admin(self, **fields) -> User:
        return User(**{'id': uuid4(), 'email': 'admin@example.com', 'hashed_password': 'hashed::x', 'role': UserRole.ADMIN, **fields})

    def get_student(self, **fields) -> User:
        return User(**{'id': uuid4(), 'email': 'student@example.com', 'hashed_password': 'hashed::x', 'role': UserRole.STUDENT, **fields})

    def get_author(self, **fields) -> User:
        return User(**{'id': uuid4(), 'email': 'author@example.com', 'hashed_password': 'hashed::x', 'role': UserRole.AUTHOR, **fields})



class ContentFactory:
    """Создаёт сущности прямо в FakeUnitOfWork и сразу связывает их с родителем.

    Позиция по умолчанию — следующая свободная, заголовок — по порядку.
    Любое поле можно переопределить: await content.module(course, position=1, title="Intro").
    """

    def __init__(self, uow: FakeUnitOfWork) -> None:
        self.uow = uow

    async def course(self, **fields) -> Course:
        course = Course(**{'id': uuid4(), 'title': 'Course', 'description': 'Description', 'author_id': uuid4(), **fields})

        await self.uow.courses.add(course)
        return course

    async def module(self, course: Course, **fields) -> Module:
        position = len(course.module_ids) + 1 if 'position' not in fields else fields['position']
        module = Module(**{'id': uuid4(), 'course_id': course.id, 'title': f'Module {position}',
                           'description': 'Description', 'position': position, **fields})

        course.add_module(module.id)
        await self.uow.modules.add(module)
        await self.uow.courses.update(course)
        return module

    async def section(self, module: Module, **fields) -> Section:
        position = len(module.section_ids) + 1 if 'position' not in fields else fields['position']
        section = Section(**{'id': uuid4(), 'module_id': module.id, 'title': f'Section {position}',
                             'description': 'Description', 'position': position, **fields})

        module.add_section(section.id)
        await self.uow.sections.add(section)
        await self.uow.modules.update(module)
        return section

    async def lecture(self, section: Section, **fields) -> Lecture:
        position = len(section.lecture_ids) + len(section.question_ids) + 1 if 'position' not in fields else fields['position']
        lecture = Lecture(**{'id': uuid4(), 'section_id': section.id, 'title': f'Lecture {position}',
                             'content': 'Content', 'position': position, **fields})

        section.add_lecture(lecture.id)
        await self.uow.lectures.add(lecture)
        await self.uow.sections.update(section)
        return lecture

    async def question(self, section: Section, **fields) -> Question:
        position = len(section.lecture_ids) + len(section.question_ids) + 1 if 'position' not in fields else fields['position']
        question = Question(**{'id': uuid4(), 'section_id': section.id, 'text': f'Question {position}', 'position': position,
                               'question_type': QuestionType.SINGLE_CHOICE, **fields})

        section.add_question(question.id)
        await self.uow.questions.add(question)
        await self.uow.sections.update(section)
        return question

    async def answer_option(self, question: Question, **fields) -> AnswerOption:
        position = len(question.answer_option_ids) + 1 if 'position' not in fields else fields['position']
        answer_option = AnswerOption(**{'id': uuid4(), 'question_id': question.id, 'text': f'Answer {position}', 'position': position, **fields})

        question.add_answer_option(answer_option.id)
        await self.uow.answer_options.add(answer_option)
        await self.uow.questions.update(question)

        return answer_option

    async def question_attempt(self, question: Question, student_id: UUID, *, attempts: list[QuestionAttempt] | None = None, **fields) -> QuestionAttempt:
        if attempts is None:
            attempts = await self.uow.question_attempts.get_by_student_and_question(student_id=student_id, question_id=question.id)
        question_attempt = QuestionAttempt(**{'id': uuid4(), 'question_id': question.id, 'attempt_number': len(attempts) + 1,
                                              'student_id': student_id, **fields})
        await self.uow.question_attempts.add(question_attempt)
        return question_attempt