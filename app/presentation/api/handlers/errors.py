from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from app.application.exceptions import (
    AccessDeniedError,
    ApplicationError,
    CourseNotFoundError,
    LectureNotFoundError,
    CourseModuleNotFoundError,
    SectionNotFoundError, AuthenticationError, QuestionNotFoundError, AnswerOptionNotFoundError, QuestionAlreadyUsedError,
    QuestionAttemptNotFoundError,
)
from app.domain.exceptions import DomainError, QuestionAlreadySolvedError, QuestionAttemptLimitExceededError
from app.presentation.api.schemas import ErrorResponse


def build_error_response(error: str, message: str, status_code: int) -> JSONResponse:
    payload = ErrorResponse(error=error, message=message)
    return JSONResponse(status_code=status_code, content=payload.model_dump())


async def domain_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return build_error_response(
        error="domain_error",
        message=str(exc),
        status_code=status.HTTP_400_BAD_REQUEST,
    )


async def application_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return build_error_response(
        error="application_error",
        message=str(exc),
        status_code=status.HTTP_400_BAD_REQUEST,
    )


async def course_not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    return build_error_response(
        error="course_not_found",
        message=str(exc),
        status_code=status.HTTP_404_NOT_FOUND,
    )


async def module_not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    return build_error_response(
        error="module_not_found",
        message=str(exc),
        status_code=status.HTTP_404_NOT_FOUND,
    )


async def section_not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    return build_error_response(
        error="section_not_found",
        message=str(exc),
        status_code=status.HTTP_404_NOT_FOUND,
    )


async def question_not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    return build_error_response(
        error="question_not_found",
        message=str(exc),
        status_code=status.HTTP_404_NOT_FOUND,
    )


async def answer_option_not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    return build_error_response(
        error="answer_option_not_found",
        message=str(exc),
        status_code=status.HTTP_404_NOT_FOUND,
    )


async def lecture_not_found_handler(request: Request, exc: Exception) -> JSONResponse:
    return build_error_response(
        error="lecture_not_found",
        message=str(exc),
        status_code=status.HTTP_404_NOT_FOUND,
    )


async def authentication_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return build_error_response(
        error='authentication_error',
        message=str(exc),
        status_code=status.HTTP_401_UNAUTHORIZED,
    )


async def permission_denied_handler(request: Request, exc: Exception) -> JSONResponse:
    return build_error_response(
        error='permission_denied',
        message=str(exc),
        status_code=status.HTTP_403_FORBIDDEN,
    )


async def question_already_used_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return build_error_response(
        error='question_already_used',
        message=str(exc),
        status_code=status.HTTP_409_CONFLICT,
    )


async def question_already_solved_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return build_error_response(
        error='question_already_solved',
        message=str(exc),
        status_code=status.HTTP_409_CONFLICT,
    )


async def question_attempt_limit_exceeded_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return build_error_response(
        error='question_attempt_limit_exceeded',
        message=str(exc),
        status_code=status.HTTP_409_CONFLICT,
    )


async def question_attempt_not_found_error_handler(request: Request, exc: Exception) -> JSONResponse:
    return build_error_response(
        error='question_attempt_not_found',
        message=str(exc),
        status_code=status.HTTP_404_NOT_FOUND,
    )



def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(DomainError, domain_error_handler)
    app.add_exception_handler(ApplicationError, application_error_handler)
    app.add_exception_handler(AuthenticationError, authentication_error_handler)
    app.add_exception_handler(AccessDeniedError, permission_denied_handler)
    app.add_exception_handler(CourseNotFoundError, course_not_found_handler)
    app.add_exception_handler(CourseModuleNotFoundError, module_not_found_handler)
    app.add_exception_handler(SectionNotFoundError, section_not_found_handler)
    app.add_exception_handler(LectureNotFoundError, lecture_not_found_handler)
    app.add_exception_handler(QuestionNotFoundError, question_not_found_handler)
    app.add_exception_handler(AnswerOptionNotFoundError, answer_option_not_found_handler)
    # app.add_exception_handler(QuestionAlreadyUsedError, question_already_used_error_handler)
    # app.add_exception_handler(QuestionAlreadySolvedError, question_already_solved_error_handler)
    # app.add_exception_handler(QuestionAttemptLimitExceededError, question_attempt_limit_exceeded_error_handler)
    app.add_exception_handler(QuestionAttemptNotFoundError, question_attempt_not_found_error_handler)

