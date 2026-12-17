from uuid import uuid4

import pytest

from app.application.exceptions import AccessDeniedError, AuthenticationError, QuestionNotFoundError, QuestionAttemptNotFoundError
from app.application.services.course_access import CourseAccessService
from app.application.use_cases.question_attempts.get_question_attempt_result import GetQuestionAttemptResultUseCase, \
    GetQuestionAttemptResultQuery
from app.application.use_cases.question_attempts.start_question_attempt import StartQuestionAttemptUseCase, StartQuestionAttemptQuery
from app.application.use_cases.question_attempts.submit_question_answer import SubmitQuestionAnswerUseCase, SubmitQuestionAnswerCommand
from app.domain.entities import QuestionResultStatus
from app.domain.exceptions import QuestionAlreadySolvedError, QuestionAttemptLimitExceededError, InvalidQuestionResultError
from tests.unit.support.fakes import FakeIdentityProvider



async def test_start_question_attempt_returns_question_state(uow, users, content) -> None:
    student = users.get_student()

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)


    question = await content.question(
        section,
        text='Which method reads a resource?',
        max_attempts=2,
        reward_points=5,
    )
    await content.answer_option(question, text='POST', is_correct=False)
    await content.answer_option(question, text='GET', position=2, is_correct=True)


    use_case = StartQuestionAttemptUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    result = await use_case.execute(StartQuestionAttemptQuery(question_id=question.id))

    assert result.question_id == question.id
    assert result.can_submit is True
    assert result.is_solved is False
    assert result.attempts_used == 0
    assert len(result.answer_options) == 2



async def test_submit_question_answer_creates_attempt_and_updates_progress(uow, users, content) -> None:
    student = users.get_student()

    course = await content.course()
    module = await content.module(
        course,
        title='Basics',
        description='Base module'
    )
    section = await content.section(
        module,
        title='HTTP',
        description='Methods',
    )
    question = await content.question(
        section,
        text='Which method reads a resource?',
        max_attempts=2,
        reward_points=5,
    )
    correct_option = await content.answer_option(question, text='GET', is_correct=True)
    await content.answer_option(question, text='POST', is_correct=False)


    use_case = SubmitQuestionAnswerUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    result = await use_case.execute(
        SubmitQuestionAnswerCommand(
            question_id=question.id,
            selected_option_ids=[correct_option.id],
        )
    )

    progress = await uow.progress.get_by_student_and_course(student.id, course.id)

    assert result.result_status is QuestionResultStatus.CORRECT
    assert result.awarded_points == 5
    assert progress is not None
    assert question.id in progress.completed_question_ids
    assert section.id in progress.completed_section_ids
    assert module.id in progress.completed_module_ids
    assert progress.total_points == 5
    assert uow.committed is True




async def test_get_question_attempt_result_allows_owner_author(uow, users, content) -> None:
    author = users.get_author()
    student = users.get_student()

    course = await content.course(
        author_id=author.id,
        title='Course',
        description='Description',
    )
    module = await content.module(course, title='M', description='D')
    section = await content.section(module, title='S', description='D')
    question = await content.question(section, text='Q')
    attempt = await content.question_attempt(
        question,
        student_id=student.id,
        selected_option_ids=[uuid4()],
    )
    attempt.apply_result(QuestionResultStatus.CORRECT, 5)

    use_case = GetQuestionAttemptResultUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(author)))
    result = await use_case.execute(
        GetQuestionAttemptResultQuery(attempt_id=attempt.id)
    )

    assert result.attempt_id == attempt.id
    assert result.result_status is QuestionResultStatus.CORRECT




"================================================== Start =================================================="


async def test_start_question_attempt_shows_last_attempt(uow, users, content) -> None:
    student = users.get_student()

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section, max_attempts=2, reward_points=5)
    wrong_option = await content.answer_option(question, text='POST', is_correct=False)
    await content.answer_option(question, text='GET', is_correct=True)

    submit = SubmitQuestionAnswerUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    await submit.execute(SubmitQuestionAnswerCommand(question_id=question.id, selected_option_ids=[wrong_option.id]))

    use_case = StartQuestionAttemptUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    result = await use_case.execute(StartQuestionAttemptQuery(question_id=question.id))

    assert result.attempts_used == 1
    assert result.attempt_number == 2
    assert result.can_submit is True
    assert result.last_result_status is QuestionResultStatus.INCORRECT
    assert result.last_awarded_points == 0
    assert result.selected_option_ids == [wrong_option.id]


async def test_start_question_attempt_after_correct_answer_is_closed(uow, users, content) -> None:
    student = users.get_student()

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section, max_attempts=2, reward_points=5)
    await content.answer_option(question, text='POST', is_correct=False)
    correct_option = await content.answer_option(question, text='GET', is_correct=True)

    submit = SubmitQuestionAnswerUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    await submit.execute(SubmitQuestionAnswerCommand(question_id=question.id, selected_option_ids=[correct_option.id]))

    use_case = StartQuestionAttemptUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    result = await use_case.execute(StartQuestionAttemptQuery(question_id=question.id))

    assert result.is_solved is True
    assert result.can_submit is False


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_negative_start_question_attempt_by_author_and_admin(uow, users, content, caller) -> None:
    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)

    use_case = StartQuestionAttemptUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(AccessDeniedError):
        await use_case.execute(StartQuestionAttemptQuery(question_id=question.id))


async def test_negative_start_question_attempt_by_anon(uow, content) -> None:
    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)

    use_case = StartQuestionAttemptUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(None)))
    with pytest.raises(AuthenticationError):
        await use_case.execute(StartQuestionAttemptQuery(question_id=question.id))


async def test_start_question_attempt_raises_not_found_when_question_is_missing(uow, users) -> None:
    student = users.get_student()

    use_case = StartQuestionAttemptUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    with pytest.raises(QuestionNotFoundError):
        await use_case.execute(StartQuestionAttemptQuery(question_id=uuid4()))


"================================================== Submit =================================================="


async def test_submit_wrong_answer_saves_attempt_without_progress(uow, users, content) -> None:
    student = users.get_student()

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section, max_attempts=2, reward_points=5)
    wrong_option = await content.answer_option(question, text='POST', is_correct=False)
    await content.answer_option(question, text='GET', is_correct=True)

    use_case = SubmitQuestionAnswerUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    result = await use_case.execute(SubmitQuestionAnswerCommand(question_id=question.id, selected_option_ids=[wrong_option.id]))

    assert result.result_status is QuestionResultStatus.INCORRECT
    assert result.awarded_points == 0
    assert result.attempt_number == 1
    assert result.id in uow.question_attempts.items
    assert uow.progress.items == {}
    assert uow.committed is True


async def test_submit_numbers_attempts_one_by_one(uow, users, content) -> None:
    student = users.get_student()

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section, max_attempts=3, reward_points=5)
    wrong_option = await content.answer_option(question, text='POST', is_correct=False)
    correct_option = await content.answer_option(question, text='GET', is_correct=True)

    use_case = SubmitQuestionAnswerUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    first = await use_case.execute(SubmitQuestionAnswerCommand(question_id=question.id, selected_option_ids=[wrong_option.id]))
    second = await use_case.execute(SubmitQuestionAnswerCommand(question_id=question.id, selected_option_ids=[wrong_option.id]))
    third = await use_case.execute(SubmitQuestionAnswerCommand(question_id=question.id, selected_option_ids=[correct_option.id]))

    assert [first.attempt_number, second.attempt_number, third.attempt_number] == [1, 2, 3]
    assert third.result_status is QuestionResultStatus.CORRECT


async def test_negative_submit_after_question_is_solved(uow, users, content) -> None:
    student = users.get_student()

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section, max_attempts=3, reward_points=5)
    await content.answer_option(question, text='POST', is_correct=False)
    correct_option = await content.answer_option(question, text='GET', is_correct=True)

    use_case = SubmitQuestionAnswerUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    await use_case.execute(SubmitQuestionAnswerCommand(question_id=question.id, selected_option_ids=[correct_option.id]))
    uow.committed = False

    with pytest.raises(QuestionAlreadySolvedError):
        await use_case.execute(SubmitQuestionAnswerCommand(question_id=question.id, selected_option_ids=[correct_option.id]))

    assert len(uow.question_attempts.items) == 1
    assert uow.committed is False


async def test_negative_submit_when_attempt_limit_is_reached(uow, users, content) -> None:
    student = users.get_student()

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section, max_attempts=1, reward_points=5)
    wrong_option = await content.answer_option(question, text='POST', is_correct=False)
    correct_option = await content.answer_option(question, text='GET', is_correct=True)

    use_case = SubmitQuestionAnswerUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    await use_case.execute(SubmitQuestionAnswerCommand(question_id=question.id, selected_option_ids=[wrong_option.id]))
    uow.committed = False

    with pytest.raises(QuestionAttemptLimitExceededError):
        await use_case.execute(SubmitQuestionAnswerCommand(question_id=question.id, selected_option_ids=[correct_option.id]))

    assert len(uow.question_attempts.items) == 1
    assert uow.committed is False


async def test_negative_submit_two_options_for_single_choice_does_not_spend_attempt(uow, users, content) -> None:
    student = users.get_student()

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section, max_attempts=1, reward_points=5)
    wrong_option = await content.answer_option(question, text='POST', is_correct=False)
    correct_option = await content.answer_option(question, text='GET', is_correct=True)

    use_case = SubmitQuestionAnswerUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    with pytest.raises(InvalidQuestionResultError):
        await use_case.execute(
            SubmitQuestionAnswerCommand(question_id=question.id, selected_option_ids=[wrong_option.id, correct_option.id])
        )

    assert uow.question_attempts.items == {}
    assert uow.committed is False

    # попытка не потрачена: единственная разрешённая попытка ещё доступна
    result = await use_case.execute(SubmitQuestionAnswerCommand(question_id=question.id, selected_option_ids=[correct_option.id]))
    assert result.attempt_number == 1


async def test_section_is_completed_only_when_all_its_questions_are_solved(uow, users, content) -> None:
    student = users.get_student()

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    first_question = await content.question(section, max_attempts=1, reward_points=3)
    await content.answer_option(first_question, text='POST', is_correct=False)
    first_correct = await content.answer_option(first_question, text='GET', is_correct=True)
    second_question = await content.question(section, max_attempts=1, reward_points=4)
    await content.answer_option(second_question, text='GET', is_correct=False)
    second_correct = await content.answer_option(second_question, text='POST', is_correct=True)

    use_case = SubmitQuestionAnswerUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))

    await use_case.execute(SubmitQuestionAnswerCommand(question_id=first_question.id, selected_option_ids=[first_correct.id]))
    progress = await uow.progress.get_by_student_and_course(student.id, course.id)
    assert progress.completed_section_ids == []
    assert progress.completed_module_ids == []
    assert progress.total_points == 3

    await use_case.execute(SubmitQuestionAnswerCommand(question_id=second_question.id, selected_option_ids=[second_correct.id]))
    assert progress.completed_section_ids == [section.id]
    assert progress.completed_module_ids == [module.id]
    assert progress.total_points == 7


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_negative_submit_by_author_and_admin(uow, users, content, caller) -> None:
    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    await content.answer_option(question, text='POST', is_correct=False)
    correct_option = await content.answer_option(question, text='GET', is_correct=True)

    use_case = SubmitQuestionAnswerUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(AccessDeniedError):
        await use_case.execute(SubmitQuestionAnswerCommand(question_id=question.id, selected_option_ids=[correct_option.id]))

    assert uow.question_attempts.items == {}


async def test_negative_submit_by_anon(uow, content) -> None:
    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    await content.answer_option(question, text='POST', is_correct=False)
    correct_option = await content.answer_option(question, text='GET', is_correct=True)

    use_case = SubmitQuestionAnswerUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(None)))
    with pytest.raises(AuthenticationError):
        await use_case.execute(SubmitQuestionAnswerCommand(question_id=question.id, selected_option_ids=[correct_option.id]))

    assert uow.question_attempts.items == {}


async def test_submit_raises_not_found_when_question_is_missing(uow, users) -> None:
    student = users.get_student()

    use_case = SubmitQuestionAnswerUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    with pytest.raises(QuestionNotFoundError):
        await use_case.execute(SubmitQuestionAnswerCommand(question_id=uuid4(), selected_option_ids=[uuid4()]))


"================================================== Result =================================================="


async def test_get_question_attempt_result_allows_student_who_answered(uow, users, content) -> None:
    student = users.get_student()

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    attempt = await content.question_attempt(question, student_id=student.id, selected_option_ids=[uuid4()])
    attempt.apply_result(QuestionResultStatus.CORRECT, 5)

    use_case = GetQuestionAttemptResultUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    result = await use_case.execute(GetQuestionAttemptResultQuery(attempt_id=attempt.id))

    assert result.attempt_id == attempt.id
    assert result.awarded_points == 5


async def test_get_question_attempt_result_allows_admin(uow, users, content) -> None:
    admin = users.get_admin()

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    attempt = await content.question_attempt(question, student_id=users.get_student().id, selected_option_ids=[uuid4()])
    attempt.apply_result(QuestionResultStatus.CORRECT, 5)

    use_case = GetQuestionAttemptResultUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(admin)))
    result = await use_case.execute(GetQuestionAttemptResultQuery(attempt_id=attempt.id))

    assert result.attempt_id == attempt.id


async def test_negative_get_question_attempt_result_by_other_student(uow, users, content) -> None:
    other_student = users.get_student(email='other@example.com')

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    attempt = await content.question_attempt(question, student_id=users.get_student().id, selected_option_ids=[uuid4()])
    attempt.apply_result(QuestionResultStatus.CORRECT, 5)

    use_case = GetQuestionAttemptResultUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(other_student)))
    with pytest.raises(AccessDeniedError):
        await use_case.execute(GetQuestionAttemptResultQuery(attempt_id=attempt.id))


async def test_negative_get_question_attempt_result_by_foreign_author(uow, users, content) -> None:
    author = users.get_author()     # автор, но курс не его

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    attempt = await content.question_attempt(question, student_id=users.get_student().id, selected_option_ids=[uuid4()])
    attempt.apply_result(QuestionResultStatus.CORRECT, 5)

    use_case = GetQuestionAttemptResultUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(author)))
    with pytest.raises(AccessDeniedError):
        await use_case.execute(GetQuestionAttemptResultQuery(attempt_id=attempt.id))


async def test_negative_get_question_attempt_result_by_anon(uow, users, content) -> None:
    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    attempt = await content.question_attempt(question, student_id=users.get_student().id, selected_option_ids=[uuid4()])
    attempt.apply_result(QuestionResultStatus.CORRECT, 5)

    use_case = GetQuestionAttemptResultUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(None)))
    with pytest.raises(AuthenticationError):
        await use_case.execute(GetQuestionAttemptResultQuery(attempt_id=attempt.id))


async def test_get_question_attempt_result_raises_not_found_when_attempt_is_missing(uow, users) -> None:
    student = users.get_student()

    use_case = GetQuestionAttemptResultUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(student)))
    with pytest.raises(QuestionAttemptNotFoundError):
        await use_case.execute(GetQuestionAttemptResultQuery(attempt_id=uuid4()))
