class ApplicationError(Exception):
    """Base exception for application-layer errors."""


class CourseNotFoundError(ApplicationError):
    pass


class LectureNotFoundError(ApplicationError):
    pass


class CourseModuleNotFoundError(ApplicationError):
    pass


class SectionNotFoundError(ApplicationError):
    pass


class UserAlreadyExistsError(ApplicationError):
    pass


class InvalidCredentialsError(ApplicationError):
    pass


class UserNotFoundError(ApplicationError):
    pass


class AccessDeniedError(ApplicationError):
    """Пользователь аутентифицирован, но прав на операцию нет."""


class InvalidTokenError(ApplicationError):
    """Контракт TokenService: токен не удалось проверить."""


class AuthenticationError(ApplicationError):
    pass


class QuestionNotFoundError(ApplicationError):
    pass


class AnswerOptionNotFoundError(ApplicationError):
    pass


class QuestionAlreadyUsedError(ApplicationError):
    pass


class QuestionAttemptNotFoundError(ApplicationError):
    pass
