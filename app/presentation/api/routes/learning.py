from uuid import UUID

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter
from starlette import status

from app.application.use_cases.question_attempts.get_question_attempt_result import GetQuestionAttemptResultQuery, \
    GetQuestionAttemptResultUseCase
from app.application.use_cases.question_attempts.start_question_attempt import StartQuestionAttemptUseCase, StartQuestionAttemptQuery
from app.application.use_cases.question_attempts.submit_question_answer import SubmitQuestionAnswerUseCase, SubmitQuestionAnswerCommand
from app.presentation.api.schemas import StartQuestionAttemptResponse, QuestionAttemptResultResponse, ErrorResponse, \
    SubmitQuestionAnswerRequest
from app.presentation.api.security import AUTH_REQUIRED, STUDENT_RESPONSES

router = APIRouter(
    prefix='/learning',
    tags=['Learning'],
    route_class=DishkaRoute,
    dependencies=AUTH_REQUIRED,
    responses=STUDENT_RESPONSES,
)



@router.get(
    '/questions/{question_id}/attempt',
    response_model=StartQuestionAttemptResponse,
    summary='Get question attempt context',
    description='Returns all data required before the student submits a new answer.',
)
async def start_question_attempt(question_id: UUID, use_case: FromDishka[StartQuestionAttemptUseCase]) -> StartQuestionAttemptResponse:
    result = await use_case.execute(
        StartQuestionAttemptQuery(
            question_id=question_id,
        )
    )
    return StartQuestionAttemptResponse.model_validate(result)



@router.post(
    '/questions/{question_id}/attempts',
    response_model=QuestionAttemptResultResponse,
    status_code=status.HTTP_201_CREATED,
    summary='Submit question answer',
    description='Creates a new question attempt and immediately applies the result.',
    responses={
        400: {
            'description': (
                'The answer cannot be submitted, for example because '
                'the question is already solved or the attempt limit is reached.'
            ),
            'model': ErrorResponse,
        },
    },
)
async def submit_question_answer(question_id: UUID, request: SubmitQuestionAnswerRequest, use_case: FromDishka[SubmitQuestionAnswerUseCase]) -> QuestionAttemptResultResponse:
    result = await use_case.execute(
        SubmitQuestionAnswerCommand(
            question_id=question_id,
            selected_option_ids=request.selected_option_ids,
        )
    )
    return QuestionAttemptResultResponse(
        attempt_id=result.id,
        question_id=result.question_id,
        attempt_number=result.attempt_number,
        result_status=result.result_status,
        awarded_points=result.awarded_points,
        checked_at=result.checked_at,
        selected_option_ids=list(result.selected_option_ids),
    )



@router.get(
    '/attempts/{attempt_id}/result',
    response_model=QuestionAttemptResultResponse,
    summary='Get question attempt result',
    description='Returns a previously stored result of the selected question attempt.',
)
async def get_question_attempt_result(attempt_id: UUID, use_case: FromDishka[GetQuestionAttemptResultUseCase]) -> QuestionAttemptResultResponse:
    result = await use_case.execute(
        GetQuestionAttemptResultQuery(
            attempt_id=attempt_id,
        )
    )
    return QuestionAttemptResultResponse.model_validate(result)