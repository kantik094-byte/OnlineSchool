from uuid import uuid4

import pytest

from app.application.exceptions import AccessDeniedError, AuthenticationError, SectionNotFoundError, QuestionNotFoundError, \
    AnswerOptionNotFoundError, QuestionAlreadyUsedError
from app.application.services.course_access import CourseAccessService
from app.application.use_cases.answer_options.create_answer_option import CreateAnswerOptionUseCase, CreateAnswerOptionCommand
from app.application.use_cases.answer_options.update_answer_option import UpdateAnswerOptionUseCase, UpdateAnswerOptionCommand
from app.application.use_cases.questions.create_question import CreateQuestionUseCase, CreateQuestionCommand
from app.application.use_cases.questions.update_question import UpdateQuestionUseCase, UpdateQuestionCommand
from app.domain.entities.question import QuestionType
from app.domain.exceptions import InvalidPositionError
from tests.unit.support.assertions import section_positions, option_positions
from tests.unit.support.fakes import FakeIdentityProvider

"================================================== Question =================================================="


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_create_question_adds_question_to_section_and_commits(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)

    use_case = CreateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    result = await use_case.execute(
        CreateQuestionCommand(
            section_id=section.id,
            text="Which method reads a resource?",
            position=1,
            question_type=QuestionType.SINGLE_CHOICE,
            max_attempts=2,
            reward_points=5,
        )
    )

    assert result.id in uow.questions.items
    assert result.id in section.question_ids
    assert result.max_attempts == 2
    assert result.reward_points == 5
    assert uow.committed is True


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_create_question_with_existing_position(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    await content.lecture(section)
    await content.lecture(section)

    use_case = CreateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    await use_case.execute(
        CreateQuestionCommand(section_id=section.id, text="New question", position=1, question_type=QuestionType.SINGLE_CHOICE,
                              max_attempts=1, reward_points=1)
    )

    assert section_positions(uow, section) == [("New question", 1), ("Lecture 1", 2), ("Lecture 2", 3)]
    assert uow.committed is True


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_add_question_n_plus_1(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    await content.lecture(section)
    await content.lecture(section)

    use_case = CreateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    await use_case.execute(
        CreateQuestionCommand(section_id=section.id, text="New question", position=3, question_type=QuestionType.SINGLE_CHOICE,
                              max_attempts=1, reward_points=1)
    )

    assert section_positions(uow, section) == [("Lecture 1", 1), ("Lecture 2", 2), ("New question", 3)]
    assert uow.committed is True


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_negative_add_question_n_plus_2(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    await content.lecture(section)
    await content.question(section)

    use_case = CreateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(InvalidPositionError):
        await use_case.execute(
            CreateQuestionCommand(section_id=section.id, text="New question", position=4, question_type=QuestionType.SINGLE_CHOICE,
                                  max_attempts=1, reward_points=1)
        )


@pytest.mark.parametrize(("caller"), ["author", "admin"])
@pytest.mark.parametrize(
    ("new_position", "expected"),
    [
        (1, ["Question 2", "Lecture 1", "Lecture 3"]),
        (3, ["Lecture 1", "Lecture 3", "Question 2"]),
        (2, ["Lecture 1", "Question 2", "Lecture 3"]),
    ],
    ids=["2->1", "2->3", "2->2 same place"],
)
async def test_update_question_position(uow, users, content, new_position, expected, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    await content.lecture(section)                 # Lecture 1
    question = await content.question(section)     # Question 2
    await content.lecture(section)                 # Lecture 3

    use_case = UpdateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    await use_case.execute(
        UpdateQuestionCommand(
            question_id=question.id,
            text=question.text,
            position=new_position,
            question_type=question.question_type,
            max_attempts=question.max_attempts,
            reward_points=question.reward_points,
        )
    )

    assert section_positions(uow, section) == [(title, i) for i, title in enumerate(expected, start=1)]


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_negative_update_question_position_out_of_range(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    await content.lecture(section)
    question = await content.question(section)

    use_case = UpdateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(InvalidPositionError):
        await use_case.execute(
            UpdateQuestionCommand(
                question_id=question.id,
                text=question.text,
                position=3,
                question_type=question.question_type,
                max_attempts=question.max_attempts,
                reward_points=question.reward_points,
            )
        )

    assert section_positions(uow, section) == [("Lecture 1", 1), ("Question 2", 2)]


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_create_question_by_student_and_anon(uow, users, content, caller, exception) -> None:

    user = users.get_student() if caller == "student" else None

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)

    use_case = CreateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(exception):
        await use_case.execute(
            CreateQuestionCommand(section_id=section.id, text="New question", position=1, question_type=QuestionType.SINGLE_CHOICE,
                                  max_attempts=1, reward_points=1)
        )

    assert uow.questions.items == {}
    assert uow.committed is False


async def test_negative_create_question_by_foreign_author(uow, users, content) -> None:

    user = users.get_author()     # автор, но курс не его

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)

    use_case = CreateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(AccessDeniedError):
        await use_case.execute(
            CreateQuestionCommand(section_id=section.id, text="New question", position=1, question_type=QuestionType.SINGLE_CHOICE,
                                  max_attempts=1, reward_points=1)
        )

    assert uow.questions.items == {}
    assert uow.committed is False


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_create_question_raises_not_found_when_section_is_missing(uow, users, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    use_case = CreateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(SectionNotFoundError):
        await use_case.execute(
            CreateQuestionCommand(section_id=uuid4(), text="New question", position=1, question_type=QuestionType.SINGLE_CHOICE,
                                  max_attempts=1, reward_points=1)
        )

    assert uow.questions.items == {}
    assert uow.committed is False


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_create_question_when_section_is_missing_by_student_and_anon(uow, users, caller, exception) -> None:

    user = users.get_student() if caller == "student" else None

    use_case = CreateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(exception):
        await use_case.execute(
            CreateQuestionCommand(section_id=uuid4(), text="New question", position=1, question_type=QuestionType.SINGLE_CHOICE,
                                  max_attempts=1, reward_points=1)
        )

    assert uow.questions.items == {}
    assert uow.committed is False


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_update_question_changes_existing_question(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section, text="Old question")

    use_case = UpdateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    result = await use_case.execute(
        UpdateQuestionCommand(
            question_id=question.id,
            text="New question",
            position=1,
            question_type=QuestionType.MULTIPLE_CHOICE,
            max_attempts=3,
            reward_points=7,
        )
    )

    assert result.text == "New question"
    assert result.question_type is QuestionType.MULTIPLE_CHOICE
    assert result.max_attempts == 3
    assert result.reward_points == 7
    assert uow.committed is True


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_negative_update_question_with_attempts(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section, text="Old question")
    wrong_option = await content.answer_option(question, text="POST", is_correct=False)
    await content.answer_option(question, text="GET", is_correct=True)
    await content.question_attempt(question, student_id=users.get_student().id, selected_option_ids=[wrong_option.id])

    use_case = UpdateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(QuestionAlreadyUsedError):
        await use_case.execute(
            UpdateQuestionCommand(
                question_id=question.id,
                text="New question",
                position=question.position,
                question_type=question.question_type,
                max_attempts=question.max_attempts,
                reward_points=question.reward_points,
            )
        )

    question_in_storage = await uow.questions.get_by_id(question.id)

    assert question_in_storage.text == "Old question"
    assert uow.committed is False


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_update_question_changes_existing_question_by_student_and_anon(uow, users, content, caller, exception) -> None:

    user = users.get_student() if caller == "student" else None

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section, text="Old question")

    use_case = UpdateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(exception):
        await use_case.execute(
            UpdateQuestionCommand(
                question_id=question.id,
                text="New question",
                position=1,
                question_type=QuestionType.SINGLE_CHOICE,
                max_attempts=1,
                reward_points=1,
            )
        )

    question_in_storage = await uow.questions.get_by_id(question.id)

    assert question_in_storage.text == "Old question"
    assert uow.committed is False


async def test_negative_update_question_changes_existing_question_by_foreign_author(uow, users, content) -> None:

    user = users.get_author()     # автор, но курс не его

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section, text="Old question")

    use_case = UpdateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(AccessDeniedError):
        await use_case.execute(
            UpdateQuestionCommand(
                question_id=question.id,
                text="New question",
                position=1,
                question_type=QuestionType.SINGLE_CHOICE,
                max_attempts=1,
                reward_points=1,
            )
        )

    question_in_storage = await uow.questions.get_by_id(question.id)

    assert question_in_storage.text == "Old question"
    assert uow.committed is False


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_update_question_raises_not_found_when_question_is_missing(uow, users, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    use_case = UpdateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(QuestionNotFoundError):
        await use_case.execute(
            UpdateQuestionCommand(question_id=uuid4(), text="New question", position=1, question_type=QuestionType.SINGLE_CHOICE,
                                  max_attempts=1, reward_points=1)
        )

    assert uow.committed is False


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_update_question_when_question_is_missing_by_student_and_anon(uow, users, caller, exception) -> None:

    user = users.get_student() if caller == "student" else None

    use_case = UpdateQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(exception):
        await use_case.execute(
            UpdateQuestionCommand(question_id=uuid4(), text="New question", position=1, question_type=QuestionType.SINGLE_CHOICE,
                                  max_attempts=1, reward_points=1)
        )

    assert uow.committed is False


"================================================== Answer option =================================================="


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_create_answer_option_adds_option_to_question_and_commits(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)

    use_case = CreateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    result = await use_case.execute(
        CreateAnswerOptionCommand(question_id=question.id, text="GET", position=1, is_correct=True)
    )

    assert result.id in uow.answer_options.items
    assert result.id in question.answer_option_ids
    assert result.is_correct is True
    assert uow.committed is True


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_create_answer_option_with_existing_position(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    await content.answer_option(question)     # Answer 1
    await content.answer_option(question)     # Answer 2

    use_case = CreateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    await use_case.execute(CreateAnswerOptionCommand(question_id=question.id, text="New answer", position=1))

    assert option_positions(uow, question) == [("New answer", 1), ("Answer 1", 2), ("Answer 2", 3)]
    assert uow.committed is True


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_add_answer_option_n_plus_1(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    await content.answer_option(question)
    await content.answer_option(question)

    use_case = CreateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    await use_case.execute(CreateAnswerOptionCommand(question_id=question.id, text="New answer", position=3))

    assert option_positions(uow, question) == [("Answer 1", 1), ("Answer 2", 2), ("New answer", 3)]
    assert uow.committed is True


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_negative_add_answer_option_n_plus_2(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    await content.answer_option(question)
    await content.answer_option(question)

    use_case = CreateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(InvalidPositionError):
        await use_case.execute(CreateAnswerOptionCommand(question_id=question.id, text="New answer", position=4))


@pytest.mark.parametrize(("caller"), ["author", "admin"])
@pytest.mark.parametrize(
    ("moved", "new_position", "expected"),
    [
        ("Answer 1", 3, ["Answer 2", "Answer 3", "Answer 1"]),
        ("Answer 3", 1, ["Answer 3", "Answer 1", "Answer 2"]),
        ("Answer 2", 2, ["Answer 1", "Answer 2", "Answer 3"]),
    ],
    ids=["1->3", "3->1", "2->2 same place"],
)
async def test_update_answer_option_position(uow, users, content, moved, new_position, expected, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    options = {o.text: o for o in [await content.answer_option(question) for _ in range(3)]}
    target = options[moved]

    use_case = UpdateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    await use_case.execute(
        UpdateAnswerOptionCommand(answer_option_id=target.id, text=target.text, position=new_position, is_correct=target.is_correct)
    )

    assert option_positions(uow, question) == [(text, i) for i, text in enumerate(expected, start=1)]


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_negative_update_answer_option_position_out_of_range(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    options = [await content.answer_option(question) for _ in range(3)]

    use_case = UpdateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(InvalidPositionError):
        await use_case.execute(
            UpdateAnswerOptionCommand(answer_option_id=options[0].id, text=options[0].text, position=4, is_correct=False)
        )

    assert option_positions(uow, question) == [("Answer 1", 1), ("Answer 2", 2), ("Answer 3", 3)]


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_update_answer_option_changes_existing_option(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    option = await content.answer_option(question, text="POST", is_correct=False)

    use_case = UpdateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    result = await use_case.execute(
        UpdateAnswerOptionCommand(answer_option_id=option.id, text="GET", position=1, is_correct=True)
    )

    assert result.text == "GET"
    assert result.is_correct is True
    assert uow.committed is True


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_negative_create_answer_option_when_question_has_attempts(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    wrong_option = await content.answer_option(question, text="POST", is_correct=False)
    correct_option = await content.answer_option(question, text="GET", is_correct=True)
    await content.question_attempt(question, student_id=users.get_student().id, selected_option_ids=[wrong_option.id])

    use_case = CreateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(QuestionAlreadyUsedError):
        await use_case.execute(CreateAnswerOptionCommand(question_id=question.id, text="PUT", position=3))

    assert question.answer_option_ids == [wrong_option.id, correct_option.id]
    assert uow.committed is False


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_negative_update_answer_option_when_question_has_attempts(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    wrong_option = await content.answer_option(question, text="POST", is_correct=False)
    await content.answer_option(question, text="GET", is_correct=True)
    await content.question_attempt(question, student_id=users.get_student().id, selected_option_ids=[wrong_option.id])

    use_case = UpdateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(QuestionAlreadyUsedError):
        await use_case.execute(
            UpdateAnswerOptionCommand(answer_option_id=wrong_option.id, text="PUT", position=1, is_correct=True)
        )

    option_in_storage = await uow.answer_options.get_by_id(wrong_option.id)

    assert option_in_storage.text == "POST"
    assert option_in_storage.is_correct is False
    assert uow.committed is False


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_create_answer_option_by_student_and_anon(uow, users, content, caller, exception) -> None:

    user = users.get_student() if caller == "student" else None

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)

    use_case = CreateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(exception):
        await use_case.execute(CreateAnswerOptionCommand(question_id=question.id, text="GET", position=1))

    assert uow.answer_options.items == {}
    assert uow.committed is False


async def test_negative_create_answer_option_by_foreign_author(uow, users, content) -> None:

    user = users.get_author()     # автор, но курс не его

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)

    use_case = CreateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(AccessDeniedError):
        await use_case.execute(CreateAnswerOptionCommand(question_id=question.id, text="GET", position=1))

    assert uow.answer_options.items == {}
    assert uow.committed is False


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_create_answer_option_raises_not_found_when_question_is_missing(uow, users, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    use_case = CreateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(QuestionNotFoundError):
        await use_case.execute(CreateAnswerOptionCommand(question_id=uuid4(), text="GET", position=1))

    assert uow.answer_options.items == {}
    assert uow.committed is False


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_create_answer_option_when_question_is_missing_by_student_and_anon(uow, users, caller, exception) -> None:

    user = users.get_student() if caller == "student" else None

    use_case = CreateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(exception):
        await use_case.execute(CreateAnswerOptionCommand(question_id=uuid4(), text="GET", position=1))

    assert uow.answer_options.items == {}
    assert uow.committed is False


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_update_answer_option_changes_existing_option_by_student_and_anon(uow, users, content, caller, exception) -> None:

    user = users.get_student() if caller == "student" else None

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    option = await content.answer_option(question, text="POST")

    use_case = UpdateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(exception):
        await use_case.execute(UpdateAnswerOptionCommand(answer_option_id=option.id, text="GET", position=1, is_correct=True))

    option_in_storage = await uow.answer_options.get_by_id(option.id)

    assert option_in_storage.text == "POST"
    assert uow.committed is False


async def test_negative_update_answer_option_changes_existing_option_by_foreign_author(uow, users, content) -> None:

    user = users.get_author()     # автор, но курс не его

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    option = await content.answer_option(question, text="POST")

    use_case = UpdateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(AccessDeniedError):
        await use_case.execute(UpdateAnswerOptionCommand(answer_option_id=option.id, text="GET", position=1, is_correct=True))

    option_in_storage = await uow.answer_options.get_by_id(option.id)

    assert option_in_storage.text == "POST"
    assert uow.committed is False


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_update_answer_option_raises_not_found_when_option_is_missing(uow, users, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    use_case = UpdateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(AnswerOptionNotFoundError):
        await use_case.execute(UpdateAnswerOptionCommand(answer_option_id=uuid4(), text="GET", position=1, is_correct=True))

    assert uow.committed is False


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_update_answer_option_when_option_is_missing_by_student_and_anon(uow, users, caller, exception) -> None:

    user = users.get_student() if caller == "student" else None

    use_case = UpdateAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    with pytest.raises(exception):
        await use_case.execute(UpdateAnswerOptionCommand(answer_option_id=uuid4(), text="GET", position=1, is_correct=True))

    assert uow.committed is False
