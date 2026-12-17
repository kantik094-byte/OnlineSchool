from uuid import uuid4

import pytest

from app.application.exceptions import AccessDeniedError, AuthenticationError, CourseNotFoundError, CourseModuleNotFoundError, \
    SectionNotFoundError, LectureNotFoundError, QuestionNotFoundError, QuestionAlreadyUsedError, AnswerOptionNotFoundError
from app.application.services.course_access import CourseAccessService
from app.application.use_cases.answer_options.delete_answer_option import DeleteAnswerOptionUseCase, DeleteAnswerOptionCommand
from app.application.use_cases.courses.delete_course import DeleteCourseUseCase, CourseDeleteCommand
from app.application.use_cases.lectures.delete_lecture import DeleteLectureUseCase, DeleteLectureCommand
from app.application.use_cases.modules.delete_module import DeleteModuleUseCase, DeleteModuleCommand
from app.application.use_cases.questions.delete_question import DeleteQuestionUseCase, DeleteQuestionCommand
from app.application.use_cases.sections.delete_section import DeleteSectionUseCase, DeleteSectionCommand
from app.domain.entities.question import QuestionType
from app.domain.exceptions import InvalidQuestionError
from tests.unit.support.assertions import positions, section_positions, option_positions
from tests.unit.support.fakes import FakeIdentityProvider




@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_delete_course_by_admin_or_author(uow, content, users, caller):

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())

    use_case = DeleteCourseUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    await use_case.execute(CourseDeleteCommand(course_id=course.id))

    assert uow.courses.items == {}
    assert uow.committed is True



@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_delete_course_by_student_and_anon(uow, users, content, caller, exception):
    course = await content.course()
    user = users.get_student() if caller == "student" else None

    use_case = DeleteCourseUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(exception):
        await use_case.execute(CourseDeleteCommand(course_id=course.id))

    assert course.id in uow.courses.items
    assert uow.committed is False


async def test_negative_delete_course_by_foreign_author(uow, users, content):
    course = await content.course()
    user = users.get_author()     # автор, но курс не его

    use_case = DeleteCourseUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(AccessDeniedError):
        await use_case.execute(CourseDeleteCommand(course_id=course.id))

    assert course.id in uow.courses.items
    assert uow.committed is False


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_delete_course_raises_not_found_when_course_is_missing(uow, users, caller):
    user = users.get_admin() if caller == "admin" else users.get_author()

    use_case = DeleteCourseUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(CourseNotFoundError):
        await use_case.execute(CourseDeleteCommand(course_id=uuid4()))

    assert uow.committed is False


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_delete_course_when_course_is_missing_by_student_and_anon(uow, users, caller, exception):
    user = users.get_student() if caller == "student" else None

    use_case = DeleteCourseUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(exception):
        await use_case.execute(CourseDeleteCommand(course_id=uuid4()))

    assert uow.committed is False



@pytest.mark.parametrize(("caller"), ["author", "admin"])
@pytest.mark.parametrize(
    ("deleted", "expected"),
    [
        ("Module 1", ["Module 2", "Module 3"]),
        ("Module 2", ["Module 1", "Module 3"]),
        ("Module 3", ["Module 1", "Module 2"]),
    ]
)
async def test_delete_module(uow, users, content, deleted, expected, caller) -> None:
    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    modules = {m.title: m for m in [await content.module(course) for _ in range(3)]}
    target = modules[deleted]

    use_case = DeleteModuleUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    await use_case.execute(DeleteModuleCommand(module_id=target.id))

    assert positions(uow.modules, course.module_ids) == [(title, i) for i, title in enumerate(expected, start=1)]

    assert target.id not in uow.modules.items
    assert uow.committed is True



@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_delete_module_by_student_and_anon(uow, users, content, caller, exception):
    course = await content.course()
    module = await content.module(course)
    user = users.get_student() if caller == "student" else None

    use_case = DeleteModuleUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(exception):
        await use_case.execute(DeleteModuleCommand(module_id=module.id))

    assert module.id in uow.modules.items
    assert uow.committed is False


async def test_negative_delete_module_by_foreign_author(uow, users, content):
    course = await content.course()
    module = await content.module(course)
    user = users.get_author()     # автор, но курс не его

    use_case = DeleteModuleUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(AccessDeniedError):
        await use_case.execute(DeleteModuleCommand(module_id=module.id))

    assert module.id in uow.modules.items
    assert uow.committed is False


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_delete_module_raises_not_found_when_module_is_missing(uow, users, caller):
    user = users.get_admin() if caller == "admin" else users.get_author()

    use_case = DeleteModuleUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(CourseModuleNotFoundError):
        await use_case.execute(DeleteModuleCommand(module_id=uuid4()))

    assert uow.committed is False


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_delete_module_when_module_is_missing_by_student_and_anon(uow, users, caller, exception):
    user = users.get_student() if caller == "student" else None

    use_case = DeleteModuleUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(exception):
        await use_case.execute(DeleteModuleCommand(module_id=uuid4()))

    assert uow.committed is False



@pytest.mark.parametrize(("caller"), ["author", "admin"])
@pytest.mark.parametrize(
    ("deleted", "expected"),
    [
        ("Section 1", ["Section 2", "Section 3"]),
        ("Section 2", ["Section 1", "Section 3"]),
        ("Section 3", ["Section 1", "Section 2"]),
    ]
)
async def test_delete_section(uow, users, content, deleted, expected, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    sections = {m.title: m for m in [await content.section(module) for _ in range(3)]}
    target = sections[deleted]

    use_case = DeleteSectionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    await use_case.execute(DeleteSectionCommand(section_id=target.id))

    assert positions(uow.sections, module.section_ids) == [(title, i) for i, title in enumerate(expected, start=1)]

    assert target.id not in uow.sections.items
    assert uow.committed is True



@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_delete_section_by_student_and_anon(uow, users, content, caller, exception):
    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    user = users.get_student() if caller == "student" else None

    use_case = DeleteSectionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(exception):
        await use_case.execute(DeleteSectionCommand(section_id=section.id))

    assert section.id in uow.sections.items
    assert uow.committed is False


async def test_negative_delete_section_by_foreign_author(uow, users, content):
    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    user = users.get_author()     # автор, но курс не его

    use_case = DeleteSectionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(AccessDeniedError):
        await use_case.execute(DeleteSectionCommand(section_id=section.id))

    assert section.id in uow.sections.items
    assert uow.committed is False


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_delete_section_raises_not_found_when_section_is_missing(uow, users, caller):
    user = users.get_admin() if caller == "admin" else users.get_author()

    use_case = DeleteSectionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(SectionNotFoundError):
        await use_case.execute(DeleteSectionCommand(section_id=uuid4()))

    assert uow.committed is False


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_delete_section_when_section_is_missing_by_student_and_anon(uow, users, caller, exception):
    user = users.get_student() if caller == "student" else None

    use_case = DeleteSectionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(exception):
        await use_case.execute(DeleteSectionCommand(section_id=uuid4()))

    assert uow.committed is False



@pytest.mark.parametrize(("caller"), ["author", "admin"])
@pytest.mark.parametrize(
    ("deleted", "expected"),
    [
        ("Lecture 1", ["Lecture 2", "Lecture 3"]),
        ("Lecture 2", ["Lecture 1", "Lecture 3"]),
        ("Lecture 3", ["Lecture 1", "Lecture 2"]),
    ]
)
async def test_delete_lecture(uow, users, content, deleted, expected, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    lectures = {l.title: l for l in [await content.lecture(section) for _ in range(3)]}
    target = lectures[deleted]

    use_case = DeleteLectureUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    await use_case.execute(DeleteLectureCommand(lecture_id=target.id))

    assert positions(uow.lectures, section.lecture_ids) == [(title, i) for i, title in enumerate(expected, start=1)]

    assert target.id not in uow.lectures.items
    assert uow.committed is True


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_delete_lecture_in_section_with_question(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    lecture = await content.lecture(section)     # Lecture 1
    await content.question(section)              # Question 2
    await content.lecture(section)               # Lecture 3

    use_case = DeleteLectureUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    await use_case.execute(DeleteLectureCommand(lecture_id=lecture.id))

    assert section_positions(uow, section) == [("Question 2", 1), ("Lecture 3", 2)]
    assert uow.committed is True



@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_delete_lecture_by_student_and_anon(uow, users, content, caller, exception):
    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    lecture = await content.lecture(section)
    user = users.get_student() if caller == "student" else None

    use_case = DeleteLectureUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(exception):
        await use_case.execute(DeleteLectureCommand(lecture_id=lecture.id))

    assert lecture.id in uow.lectures.items
    assert uow.committed is False


async def test_negative_delete_lecture_by_foreign_author(uow, users, content):
    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    lecture = await content.lecture(section)
    user = users.get_author()     # автор, но курс не его

    use_case = DeleteLectureUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(AccessDeniedError):
        await use_case.execute(DeleteLectureCommand(lecture_id=lecture.id))

    assert lecture.id in uow.lectures.items
    assert uow.committed is False


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_delete_lecture_raises_not_found_when_lecture_is_missing(uow, users, caller):
    user = users.get_admin() if caller == "admin" else users.get_author()

    use_case = DeleteLectureUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(LectureNotFoundError):
        await use_case.execute(DeleteLectureCommand(lecture_id=uuid4()))

    assert uow.committed is False


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_delete_lecture_when_lecture_is_missing_by_student_and_anon(uow, users, caller, exception):
    user = users.get_student() if caller == "student" else None

    use_case = DeleteLectureUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(exception):
        await use_case.execute(DeleteLectureCommand(lecture_id=uuid4()))

    assert uow.committed is False


"================================================== Question =================================================="


@pytest.mark.parametrize(("caller"), ["author", "admin"])
@pytest.mark.parametrize(
    ("deleted", "expected"),
    [
        ("Question 1", ["Question 2", "Question 3"]),
        ("Question 2", ["Question 1", "Question 3"]),
        ("Question 3", ["Question 1", "Question 2"]),
    ]
)
async def test_delete_question_by_admin_and_author(uow, users, content, caller, deleted, expected):

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    questions = {q.text: q for q in [await content.question(section) for _ in range(3)]}
    target = questions[deleted]

    use_case = DeleteQuestionUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))

    await use_case.execute(DeleteQuestionCommand(question_id=target.id))

    assert section_positions(uow, section) == [(text, i) for i, text in enumerate(expected, start=1)]

    assert target.id not in uow.questions.items
    assert uow.committed is True



@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_delete_question_in_section_with_lecture(uow, users, content, caller) -> None:

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)     # Question 1
    await content.lecture(section)              # Lecture 2
    await content.question(section)               # Question 3

    use_case = DeleteQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    await use_case.execute(DeleteQuestionCommand(question_id=question.id))

    assert section_positions(uow, section) == [("Lecture 2", 1), ("Question 3", 2)]
    assert uow.committed is True


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_delete_question_by_student_and_anon(uow, users, content, caller, exception):
    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    user = users.get_student() if caller == "student" else None

    use_case = DeleteQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(exception):
        await use_case.execute(DeleteQuestionCommand(question_id=question.id))

    assert question.id in uow.questions.items
    assert uow.committed is False


async def test_negative_delete_question_by_foreign_author(uow, users, content):
    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    user = users.get_author()     # автор, но курс не его

    use_case = DeleteQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(AccessDeniedError):
        await use_case.execute(DeleteQuestionCommand(question_id=question.id))

    assert question.id in uow.questions.items
    assert uow.committed is False


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_delete_question_raises_not_found_when_question_is_missing(uow, users, caller):
    user = users.get_admin() if caller == "admin" else users.get_author()

    use_case = DeleteQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(QuestionNotFoundError):
        await use_case.execute(DeleteQuestionCommand(question_id=uuid4()))

    assert uow.committed is False


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_delete_question_when_question_is_missing_by_student_and_anon(uow, users, caller, exception):
    user = users.get_student() if caller == "student" else None

    use_case = DeleteQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(exception):
        await use_case.execute(DeleteQuestionCommand(question_id=uuid4()))

    assert uow.committed is False


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_negative_try_delete_question_with_question_attempt(uow, users, content, caller):
    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    await content.answer_option(question, is_correct=True)
    target_answer_option = await content.answer_option(question)

    await content.question_attempt(question, student_id=uuid4(), selected_option_ids=[target_answer_option.id])

    use_case = DeleteQuestionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(QuestionAlreadyUsedError):
        await use_case.execute(DeleteQuestionCommand(question_id=question.id))

    assert question.id in uow.questions.items
    assert question.id in section.question_ids
    assert uow.committed is False


"================================================== Answer option =================================================="


@pytest.mark.parametrize(("caller"), ["author", "admin"])
@pytest.mark.parametrize("question_mode", [QuestionType.SINGLE_CHOICE, QuestionType.MULTIPLE_CHOICE])
@pytest.mark.parametrize(
    ("deleted", "expected"),
    [
        ("Answer 1", ["Answer 2", "Answer 3", "Answer 4"]),
        ("Answer 2", ["Answer 1", "Answer 3", "Answer 4"]),
        ("Answer 3", ["Answer 1", "Answer 2", "Answer 4"]),
        ("Answer 4", ["Answer 1", "Answer 2", "Answer 3"]),
    ]
)
async def test_delete_answer_option_by_admin_and_author(uow, users, content, caller, question_mode,
                                                        deleted, expected):

    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section, question_type=question_mode)
    answer_options = {a.text: a for a in [await content.answer_option(question) for i in range(4)]}
    target = answer_options[deleted]
    corrects = [answer_options[expected[0]]]
    if question_mode == QuestionType.MULTIPLE_CHOICE:
        corrects.append(answer_options[expected[1]])

    for answer_option in corrects:
        answer_option.is_correct = True

    await uow.answer_options.update_many(corrects)

    use_case = DeleteAnswerOptionUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    await use_case.execute(DeleteAnswerOptionCommand(answer_option_id=target.id))

    assert option_positions(uow, question) == [(text, i) for i, text in enumerate(expected, start=1)]

    assert target.id not in uow.answer_options.items
    assert uow.committed is True


@pytest.mark.parametrize(("caller"), ["author", "admin"])
@pytest.mark.parametrize(
    ("question_mode", "correct_flags", "deleted", "message"),
    [
        (QuestionType.SINGLE_CHOICE, [True, False], "Answer 2", "at least two answer options"),
        (QuestionType.SINGLE_CHOICE, [True, False, False], "Answer 1", "at least one correct"),
        (QuestionType.MULTIPLE_CHOICE, [True, True, False], "Answer 1", "at least two correct"),
        (QuestionType.SINGLE_CHOICE, [True, True, True, False], "Answer 1", "exactly one correct"),
    ],
    ids=["less than two options", "no correct option", "multiple: less than two correct", "single: not exactly one correct"],
)
async def test_negative_delete_answer_option_breaks_question_configuration(uow, users, content, caller, question_mode,
                                                                          correct_flags, deleted, message):
    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section, question_type=question_mode)
    answer_options = {a.text: a for a in [await content.answer_option(question, is_correct=flag) for flag in correct_flags]}
    target = answer_options[deleted]

    use_case = DeleteAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(InvalidQuestionError, match=message):
        await use_case.execute(DeleteAnswerOptionCommand(answer_option_id=target.id))

    assert target.id in uow.answer_options.items
    assert uow.committed is False


@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_delete_answer_option_by_student_and_anon(uow, users, content, caller, exception):

    user = users.get_student() if caller == "student" else None

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    target_answer_option = await content.answer_option(question)

    use_case = DeleteAnswerOptionUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(exception):
        await use_case.execute(DeleteAnswerOptionCommand(answer_option_id=target_answer_option.id))

    assert target_answer_option.id in uow.answer_options.items
    assert uow.committed is False


async def test_negative_delete_answer_option_by_foreign_author(uow, users, content):
    user = users.get_author()

    course = await content.course()
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    target_answer_option = await content.answer_option(question)

    use_case = DeleteAnswerOptionUseCase(uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(AccessDeniedError):
        await use_case.execute(DeleteAnswerOptionCommand(answer_option_id=target_answer_option.id))

    assert target_answer_option.id in uow.answer_options.items
    assert uow.committed is False



@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_delete_answer_option_raises_not_found_when_answer_option_is_missing(uow, users, caller):
    user = users.get_admin() if caller == "admin" else users.get_author()

    use_case = DeleteAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(AnswerOptionNotFoundError):
        await use_case.execute(DeleteAnswerOptionCommand(answer_option_id=uuid4()))

    assert uow.committed is False



@pytest.mark.parametrize(("caller", "exception"), [("student", AccessDeniedError), ("anon", AuthenticationError)])
async def test_negative_delete_answer_option_when_answer_option_is_missing_by_student_and_anon(uow, users, caller, exception):
    user = users.get_student() if caller == "student" else None

    use_case = DeleteAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(exception):
        await use_case.execute(DeleteAnswerOptionCommand(answer_option_id=uuid4()))

    assert uow.committed is False


@pytest.mark.parametrize(("caller"), ["author", "admin"])
async def test_negative_try_delete_answer_option_with_question_attempt(uow, users, content, caller):
    user = users.get_admin() if caller == "admin" else users.get_author()

    course = await content.course(author_id=user.id if user.is_author() else uuid4())
    module = await content.module(course)
    section = await content.section(module)
    question = await content.question(section)
    await content.answer_option(question, is_correct=True)
    target_answer_option = await content.answer_option(question)

    await content.question_attempt(question, student_id=uuid4(), selected_option_ids=[target_answer_option.id])

    use_case = DeleteAnswerOptionUseCase(uow=uow, access=CourseAccessService(uow, FakeIdentityProvider(user)))
    with pytest.raises(QuestionAlreadyUsedError):
        await use_case.execute(DeleteAnswerOptionCommand(answer_option_id=target_answer_option.id))

    assert target_answer_option.id in uow.answer_options.items
    assert target_answer_option.id in question.answer_option_ids
    assert uow.committed is False
