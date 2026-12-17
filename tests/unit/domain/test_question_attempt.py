from uuid import uuid4

import pytest

from app.domain.entities.question_attempt import QuestionAttempt, QuestionResultStatus
from app.domain.exceptions import InvalidQuestionAttemptError


def test_question_attempt_rejects_duplicate_selected_options() -> None:
    option_id = uuid4()

    with pytest.raises(InvalidQuestionAttemptError, match='duplicate selected options'):
        QuestionAttempt(
            id=uuid4(),
            question_id=uuid4(),
            student_id=uuid4(),
            attempt_number=1,
            selected_option_ids=[option_id, option_id],
        )



def test_question_attempt_rejects_attempt_number_less_than_one() -> None:
    option_id = uuid4()

    with pytest.raises(InvalidQuestionAttemptError, match='number must be positive'):
        QuestionAttempt(
            id=uuid4(),
            question_id=uuid4(),
            student_id=uuid4(),
            attempt_number=0,
            selected_option_ids=[option_id],
        )



def test_question_attempt_rejects_attempt_without_selected_option_ids() -> None:
    with pytest.raises(InvalidQuestionAttemptError, match='at least one selected option'):
        QuestionAttempt(
            id=uuid4(),
            question_id=uuid4(),
            student_id=uuid4(),
            attempt_number=1,
            selected_option_ids=[],
        )


def test_question_attempt_apply_result_sets_status_points_and_checked_at() -> None:
    attempt = QuestionAttempt(
        id=uuid4(),
        question_id=uuid4(),
        student_id=uuid4(),
        attempt_number=1,
        selected_option_ids=[uuid4()],
    )

    attempt.apply_result(
        result_status=QuestionResultStatus.CORRECT,
        awarded_points=5,
    )

    assert attempt.is_correct() is True
    assert attempt.awarded_points == 5
    assert attempt.checked_at is not None



def test_question_attempt_apply_result_raises_error_when_result_is_already_defined() -> None:
    attempt = QuestionAttempt(id=uuid4(), question_id=uuid4(), student_id=uuid4(), attempt_number=1, selected_option_ids=[uuid4()])
    attempt.apply_result(result_status=QuestionResultStatus.INCORRECT, awarded_points=0)

    with pytest.raises(InvalidQuestionAttemptError, match='already defined'):
        attempt.apply_result(result_status=QuestionResultStatus.CORRECT, awarded_points=5)


def test_question_attempt_rejects_points_for_incorrect_result() -> None:
    attempt = QuestionAttempt(id=uuid4(), question_id=uuid4(), student_id=uuid4(), attempt_number=1, selected_option_ids=[uuid4()])

    with pytest.raises(InvalidQuestionAttemptError, match='cannot have awarded points'):
        attempt.apply_result(result_status=QuestionResultStatus.INCORRECT, awarded_points=5)


def test_question_attempt_belongs_to_its_student_only() -> None:
    student_id = uuid4()
    attempt = QuestionAttempt(id=uuid4(), question_id=uuid4(), student_id=student_id, attempt_number=1, selected_option_ids=[uuid4()])

    assert attempt.belongs_to(student_id) is True
    assert attempt.belongs_to(uuid4()) is False
