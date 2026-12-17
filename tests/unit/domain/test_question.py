from uuid import uuid4

import pytest

from app.domain.entities.answer_option import AnswerOption
from app.domain.entities.question import Question, QuestionType
from app.domain.entities.question_attempt import QuestionResultStatus
from app.domain.exceptions import InvalidQuestionError, InvalidQuestionResultError, QuestionAlreadySolvedError, \
    QuestionAttemptLimitExceededError


def test_question_is_created_with_valid_data() -> None:
    question = Question(
        id=uuid4(),
        section_id=uuid4(),
        text='What does GET usually do?',
        position=1,
        question_type=QuestionType.SINGLE_CHOICE,
        max_attempts=2,
        reward_points=5,
    )

    assert question.text == 'What does GET usually do?'
    assert question.max_attempts == 2
    assert question.reward_points == 5


def test_question_raises_error_when_text_is_blank() -> None:
    with pytest.raises(InvalidQuestionError, match='text cannot be empty'):
        Question(
            id=uuid4(),
            section_id=uuid4(),
            text='   ',
            position=1,
        )


def test_single_choice_question_requires_exactly_one_correct_option() -> None:
    question = Question(
        id=uuid4(),
        section_id=uuid4(),
        text='Choose one',
        position=1,
        question_type=QuestionType.SINGLE_CHOICE,
    )
    options = [
        AnswerOption(id=uuid4(), question_id=question.id, text='A', position=1, is_correct=True),
        AnswerOption(id=uuid4(), question_id=question.id, text='B', position=2, is_correct=True),
    ]

    with pytest.raises(InvalidQuestionError, match='exactly one correct'):
        question.validate_answer_options_configuration(options)


def test_question_resolves_correct_status_and_points() -> None:
    correct_option_id = uuid4()
    wrong_option_id = uuid4()
    question = Question(
        id=uuid4(),
        section_id=uuid4(),
        text='What method reads a resource?',
        position=1,
        question_type=QuestionType.SINGLE_CHOICE,
        answer_option_ids=[wrong_option_id, correct_option_id],
        reward_points=5,
    )
    options = [
        AnswerOption(id=wrong_option_id, question_id=question.id, text='POST', position=1, is_correct=False),
        AnswerOption(id=correct_option_id, question_id=question.id, text='GET', position=2, is_correct=True),
    ]

    assert question.resolve_result_status([correct_option_id], options) is QuestionResultStatus.CORRECT
    assert question.resolve_awarded_points([correct_option_id], options) == 5
    assert question.resolve_awarded_points([wrong_option_id], options) == 0


def test_question_requires_at_least_one_correct_option() -> None:
    question = Question(
        id=uuid4(),
        section_id=uuid4(),
        text='Choose one',
        position=1,
        question_type=QuestionType.SINGLE_CHOICE,
    )
    options = [
        AnswerOption(id=uuid4(), question_id=question.id, text='A', position=1, is_correct=False),
        AnswerOption(id=uuid4(), question_id=question.id, text='B', position=2, is_correct=False),
    ]

    with pytest.raises(InvalidQuestionError, match='at least one correct'):
        question.validate_answer_options_configuration(options)


@pytest.mark.parametrize('question_type', [QuestionType.SINGLE_CHOICE, QuestionType.MULTIPLE_CHOICE])
@pytest.mark.parametrize("correct", [True, False])
def test_requires_more_than_one_answer_option(correct, question_type) -> None:
    question = Question(
        id=uuid4(),
        section_id=uuid4(),
        text='Choose one',
        position=1,
        question_type=question_type,
    )
    options = [
        AnswerOption(id=uuid4(), question_id=question.id, text='A', position=1, is_correct=correct),
    ]

    with pytest.raises(InvalidQuestionError, match='at least two answer options'):
        question.validate_answer_options_configuration(options)



def test_multiple_choice_question_requires_two_correct_answers_at_least() -> None:
    correct_ids = [uuid4(), uuid4()]
    wrong_id = uuid4()
    question = Question(
        id=uuid4(),
        section_id=uuid4(),
        text='Choose Two',
        position=1,
        question_type=QuestionType.MULTIPLE_CHOICE,
        answer_option_ids=correct_ids + [wrong_id],
        reward_points=5,
    )
    options = [
        AnswerOption(id=correct_ids[0], question_id=question.id, text='A', position=1, is_correct=True),
        AnswerOption(id=correct_ids[1], question_id=question.id, text='B', position=2, is_correct=True),
        AnswerOption(id=wrong_id, question_id=question.id, text='C', position=3, is_correct=False),
    ]

    assert question.resolve_result_status(correct_ids, options) is QuestionResultStatus.CORRECT
    assert question.resolve_awarded_points(correct_ids, options) == 5
    assert question.resolve_awarded_points([wrong_id], options) == 0



@pytest.mark.parametrize(
    ('field', 'message'),
    [('position', 'position must be positive'), ('max_attempts', 'max_attempts must be positive'), ('reward_points', 'reward_points must be positive')],
)
def test_question_raises_error_when_number_is_not_positive(field, message) -> None:
    with pytest.raises(InvalidQuestionError, match=message):
        Question(**{'id': uuid4(), 'section_id': uuid4(), 'text': 'Choose one', 'position': 1, field: 0})


def test_multiple_choice_question_requires_at_least_two_correct_options() -> None:
    question = Question(
        id=uuid4(),
        section_id=uuid4(),
        text='Choose two',
        position=1,
        question_type=QuestionType.MULTIPLE_CHOICE,
    )
    options = [
        AnswerOption(id=uuid4(), question_id=question.id, text='A', position=1, is_correct=True),
        AnswerOption(id=uuid4(), question_id=question.id, text='B', position=2, is_correct=False),
    ]

    with pytest.raises(InvalidQuestionError, match='at least two correct'):
        question.validate_answer_options_configuration(options)


def test_single_choice_question_requires_exactly_one_selected_option() -> None:
    question = Question(id=uuid4(), section_id=uuid4(), text='Choose one', position=1, question_type=QuestionType.SINGLE_CHOICE)

    with pytest.raises(InvalidQuestionResultError, match='exactly one selected option'):
        question.validate_selection([uuid4(), uuid4()])


def test_multiple_choice_question_allows_several_selected_options() -> None:
    question = Question(id=uuid4(), section_id=uuid4(), text='Choose two', position=1, question_type=QuestionType.MULTIPLE_CHOICE)

    question.validate_selection([uuid4(), uuid4()])


def test_multiple_choice_question_gives_no_points_for_partial_selection() -> None:
    correct_ids = [uuid4(), uuid4()]
    wrong_id = uuid4()
    question = Question(
        id=uuid4(),
        section_id=uuid4(),
        text='Choose two',
        position=1,
        question_type=QuestionType.MULTIPLE_CHOICE,
        answer_option_ids=correct_ids + [wrong_id],
        reward_points=5,
    )
    options = [
        AnswerOption(id=correct_ids[0], question_id=question.id, text='A', position=1, is_correct=True),
        AnswerOption(id=correct_ids[1], question_id=question.id, text='B', position=2, is_correct=True),
        AnswerOption(id=wrong_id, question_id=question.id, text='C', position=3, is_correct=False),
    ]

    assert question.resolve_result_status([correct_ids[0]], options) is QuestionResultStatus.INCORRECT
    assert question.resolve_awarded_points(correct_ids + [wrong_id], options) == 0


def test_question_rejects_selected_option_of_another_question() -> None:
    option_id = uuid4()
    question = Question(id=uuid4(), section_id=uuid4(), text='Choose one', position=1, answer_option_ids=[option_id])
    options = [AnswerOption(id=option_id, question_id=question.id, text='A', position=1, is_correct=True)]

    with pytest.raises(InvalidQuestionResultError, match='unknown ids'):
        question.resolve_result_status([uuid4()], options)


def test_question_rejects_answer_options_that_do_not_match_configuration() -> None:
    question = Question(id=uuid4(), section_id=uuid4(), text='Choose one', position=1, answer_option_ids=[uuid4()])
    options = [AnswerOption(id=uuid4(), question_id=question.id, text='A', position=1, is_correct=True)]

    with pytest.raises(InvalidQuestionResultError, match='do not match question configuration'):
        question.resolve_result_status([options[0].id], options)


@pytest.mark.parametrize(
    ('attempts_used', 'has_correct_attempt', 'expected'),
    [(0, False, True), (1, False, True), (2, False, False), (1, True, False)],
)
def test_question_can_start_attempt(attempts_used, has_correct_attempt, expected) -> None:
    question = Question(id=uuid4(), section_id=uuid4(), text='Choose one', position=1, max_attempts=2)

    assert question.can_start_attempt(attempts_used, has_correct_attempt) is expected


def test_question_ensure_attempt_available_raises_when_already_solved() -> None:
    question = Question(id=uuid4(), section_id=uuid4(), text='Choose one', position=1, max_attempts=3)

    with pytest.raises(QuestionAlreadySolvedError):
        question.ensure_attempt_available(1, has_correct_attempt=True)


def test_question_ensure_attempt_available_raises_when_limit_is_reached() -> None:
    question = Question(id=uuid4(), section_id=uuid4(), text='Choose one', position=1, max_attempts=2)

    with pytest.raises(QuestionAttemptLimitExceededError):
        question.ensure_attempt_available(2)


def test_remove_answer_option_from_question() -> None:
    question = Question(id=uuid4(), section_id=uuid4(), text='Choose one', position=1, question_type=QuestionType.SINGLE_CHOICE)

    for i in range(3):
        answer_option = AnswerOption(
            id=uuid4(),
            question_id=question.id,
            text=f'Answer {i}',
            position=i+1,
            is_correct=True if i == 1 else False,
        )
        question.add_answer_option(answer_option.id)

    assert len(question.answer_option_ids) == 3

    last_answer_option_id = question.answer_option_ids[-1]
    question.remove_answer_option(last_answer_option_id)

    assert len(question.answer_option_ids) == 2
    assert last_answer_option_id not in question.answer_option_ids
