from uuid import uuid4

import pytest

from app.domain.entities.section import Section
from app.domain.exceptions import InvalidSectionError, SectionQuestionAlreadyAttachedError, SectionQuestionNotAttachedError


def test_section_is_created_with_valid_data() -> None:
    section = Section(
        id=uuid4(),
        module_id=uuid4(),
        title='Section 1',
        description='Description',
        position=1,
    )

    assert section.title == 'Section 1'
    assert section.description == 'Description'
    assert section.lecture_ids == []


def test_add_lecture_to_section() -> None:
    section = Section(
        id=uuid4(),
        module_id=uuid4(),
        title='Section 1',
        description='Description',
        position=1,
    )

    lecture_id = uuid4()
    section.add_lecture(lecture_id=lecture_id)

    assert len(section.lecture_ids) == 1
    assert lecture_id in section.lecture_ids



def test_remove_lecture_from_section() -> None:
    section = Section(
        id=uuid4(),
        module_id=uuid4(),
        title='Section 1',
        description='Description',
        position=1,
    )

    lecture_id = uuid4()
    section.add_lecture(lecture_id=lecture_id)

    section.remove_lecture(lecture_id)

    assert len(section.lecture_ids) == 0



def test_remove_lecture_raises_error_when_lecture_id_is_not_exist() -> None:
    section = Section(
        id=uuid4(),
        module_id=uuid4(),
        title='Section 1',
        description='Description',
        position=1,
    )

    lecture_id = uuid4()
    section.add_lecture(lecture_id=lecture_id)

    deleting_id = uuid4()
    with pytest.raises(InvalidSectionError):
        section.remove_lecture(deleting_id)

    assert len(section.lecture_ids) == 1
    assert lecture_id in section.lecture_ids



def test_section_raises_error_when_title_is_blank() -> None:
    with pytest.raises(InvalidSectionError):
        Section(
            id=uuid4(),
            module_id=uuid4(),
            title='   ',
            description='Description',
            position=1,
        )


def test_section_raises_error_when_position_is_not_positive() -> None:
    with pytest.raises(InvalidSectionError):
        Section(
            id=uuid4(),
            module_id=uuid4(),
            title='Section 1',
            description='Description',
            position=0,
        )



def test_add_and_remove_question_in_section() -> None:
    section = Section(id=uuid4(), module_id=uuid4(), title='Section 1', description='Description', position=1)

    question_id = uuid4()
    section.add_question(question_id)
    assert section.question_ids == [question_id]

    section.remove_question(question_id)
    assert section.question_ids == []


def test_add_question_raises_error_when_question_is_already_attached() -> None:
    question_id = uuid4()
    section = Section(id=uuid4(), module_id=uuid4(), title='Section 1', description='Description', position=1, question_ids=[question_id])

    with pytest.raises(SectionQuestionAlreadyAttachedError):
        section.add_question(question_id)

    assert section.question_ids == [question_id]


def test_remove_question_raises_error_when_question_is_not_attached() -> None:
    section = Section(id=uuid4(), module_id=uuid4(), title='Section 1', description='Description', position=1)

    with pytest.raises(SectionQuestionNotAttachedError):
        section.remove_question(uuid4())


def test_section_is_completed_only_when_all_questions_are_completed() -> None:
    first_id, second_id = uuid4(), uuid4()
    section = Section(id=uuid4(), module_id=uuid4(), title='Section 1', description='Description', position=1,
                      question_ids=[first_id, second_id])

    assert section.is_completed_by([first_id]) is False
    assert section.is_completed_by([first_id, second_id]) is True


def test_section_without_questions_cannot_be_completed() -> None:
    section = Section(id=uuid4(), module_id=uuid4(), title='Section 1', description='Description', position=1, lecture_ids=[uuid4()])

    assert section.can_be_completed() is False
    assert section.is_completed_by([]) is False
