from uuid import UUID

from app.application.interfaces.unit_of_work import UnitOfWork
from app.domain.entities import Lecture, Question, Section

SectionItem = Lecture | Question


class SectionItems:
    """Лекции и вопросы одной секции. У них общая нумерация позиций: «лекция 1, вопрос 2, лекция 3»."""

    def __init__(self, uow: UnitOfWork, lectures: list[Lecture], questions: list[Question]) -> None:
        self._uow = uow
        self.lectures = lectures
        self.questions = questions

    @classmethod
    async def load(cls, uow: UnitOfWork, section: Section) -> 'SectionItems':
        """Загружает всех детей секции. Вызывать после sections.get_for_update."""
        lectures = await uow.lectures.get_by_ids(section.lecture_ids)
        questions = await uow.questions.get_by_ids(section.question_ids)
        return cls(uow, lectures, questions)

    @property
    def all(self) -> list[SectionItem]:
        return [*self.lectures, *self.questions]

    def without(self, item_id: UUID) -> list[SectionItem]:
        """Соседи элемента — все, кроме него самого (для move_position и check_insert_position)."""
        return [item for item in self.all if item.id != item_id]

    def find_lecture(self, lecture_id: UUID) -> Lecture | None:
        return next((item for item in self.lectures if item.id == lecture_id), None)

    def find_question(self, question_id: UUID) -> Question | None:
        return next((item for item in self.questions if item.id == question_id), None)

    async def save_positions(self, changed: list[SectionItem]) -> None:
        """Сохраняет сдвинутые элементы: лекции — своим репозиторием, вопросы — своим."""
        await self._uow.lectures.update_many([item for item in changed if isinstance(item, Lecture)])
        await self._uow.questions.update_many([item for item in changed if isinstance(item, Question)])