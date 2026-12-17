from uuid import uuid4

import pytest

from app.domain.entities.module import Module
from app.domain.entities.progress import Progress
from app.domain.entities.question_attempt import QuestionAttempt, QuestionResultStatus
from app.domain.entities.section import Section
from app.domain.exceptions import InvalidProgressError


def test_progress_applies_correct_attempt_only_once() -> None:
    student_id = uuid4()
    question_id = uuid4()
    progress = Progress(id=uuid4(), student_id=student_id, course_id=uuid4())
    attempt = QuestionAttempt(
        id=uuid4(),
        question_id=question_id,
        student_id=student_id,
        attempt_number=1,
        selected_option_ids=[uuid4()],
    )
    attempt.apply_result(QuestionResultStatus.CORRECT, 5)

    assert progress.apply_correct_attempt(attempt) is True
    assert progress.apply_correct_attempt(attempt) is False
    assert progress.completed_question_ids == [question_id]
    assert progress.total_points == 5


def test_progress_syncs_section_and_module_completion() -> None:
    question_id = uuid4()
    section = Section(
        id=uuid4(),
        module_id=uuid4(),
        title='HTTP',
        description='Methods',
        position=1,
        question_ids=[question_id],
    )
    module = Module(
        id=uuid4(),
        course_id=uuid4(),
        title='Basics',
        description='Base module',
        position=1,
        section_ids=[section.id],
    )
    progress = Progress(
        id=uuid4(),
        student_id=uuid4(),
        course_id=module.course_id,
        completed_question_ids=[question_id],
    )

    assert progress.sync_section_completion(section) is True
    assert progress.sync_module_completion(module) is True
    assert progress.completed_section_ids == [section.id]
    assert progress.completed_module_ids == [module.id]



def test_progress_ignores_incorrect_attempt() -> None:
    student_id = uuid4()
    progress = Progress(id=uuid4(), student_id=student_id, course_id=uuid4())
    attempt = QuestionAttempt(id=uuid4(), question_id=uuid4(), student_id=student_id, attempt_number=1, selected_option_ids=[uuid4()])
    attempt.apply_result(QuestionResultStatus.INCORRECT, 0)

    assert progress.apply_correct_attempt(attempt) is False
    assert progress.completed_question_ids == []
    assert progress.total_points == 0


def test_progress_rejects_attempt_of_another_student() -> None:
    progress = Progress(id=uuid4(), student_id=uuid4(), course_id=uuid4())
    attempt = QuestionAttempt(id=uuid4(), question_id=uuid4(), student_id=uuid4(), attempt_number=1, selected_option_ids=[uuid4()])
    attempt.apply_result(QuestionResultStatus.CORRECT, 5)

    with pytest.raises(InvalidProgressError, match='does not belong'):
        progress.apply_correct_attempt(attempt)

    assert progress.total_points == 0


def test_progress_does_not_complete_section_until_all_questions_are_solved() -> None:
    solved_question_id = uuid4()
    section = Section(
        id=uuid4(),
        module_id=uuid4(),
        title='HTTP',
        description='Methods',
        position=1,
        question_ids=[solved_question_id, uuid4()],
    )
    progress = Progress(id=uuid4(), student_id=uuid4(), course_id=uuid4(), completed_question_ids=[solved_question_id])

    assert progress.sync_section_completion(section) is False
    assert progress.completed_section_ids == []
