from uuid import UUID

from dishka import FromDishka
from dishka.integrations.fastapi import DishkaRoute
from fastapi import APIRouter
from starlette import status

from app.application.use_cases import (CreateAnswerOptionUseCase, CreateAnswerOptionCommand, UpdateAnswerOptionUseCase, UpdateAnswerOptionCommand,
                                       CreateQuestionUseCase, CreateQuestionCommand, DeleteQuestionUseCase, DeleteQuestionCommand,
                                       UpdateQuestionUseCase, UpdateQuestionCommand, DeleteAnswerOptionUseCase, DeleteAnswerOptionCommand
                                       )
from app.presentation.api.schemas import QuestionResponse, CreateQuestionRequest, ErrorResponse, UpdateQuestionRequest, \
    AnswerOptionResponse, CreateAnswerOptionRequest, UpdateAnswerOptionRequest
from app.presentation.api.security import AUTH_REQUIRED, ADMIN_RESPONSES

router = APIRouter(
    prefix="/admin",
    tags=["Admin"],
    route_class=DishkaRoute,
    dependencies=AUTH_REQUIRED,
    responses=ADMIN_RESPONSES,
)


@router.post(
    '/sections/{section_id}/questions',
    response_model=QuestionResponse,
    status_code=status.HTTP_201_CREATED,
    summary='Create question',
    description='Creates a new interactive question inside the selected section.',
)
async def create_question(section_id: UUID, request: CreateQuestionRequest, use_case: FromDishka[CreateQuestionUseCase]) -> QuestionResponse:
    result = await use_case.execute(
        CreateQuestionCommand(
            section_id=section_id,
            text=request.text,
            position=request.position,
            question_type=request.question_type,
            max_attempts=request.max_attempts,
            reward_points=request.reward_points,
        )
    )
    return QuestionResponse.model_validate(result)



@router.put(
    '/questions/{question_id}',
    response_model=QuestionResponse,
    summary='Update question',
    description='Updates an existing question if it can still be changed safely.',
    responses={
        400: {
            'description': (
                'The question already has attempts and cannot be changed safely.'
            ),
            'model': ErrorResponse,
        },
    },
)
async def update_question(question_id: UUID, request: UpdateQuestionRequest, use_case: FromDishka[UpdateQuestionUseCase]) -> QuestionResponse:
    result = await use_case.execute(
        UpdateQuestionCommand(
            question_id=question_id,
            text=request.text,
            position=request.position,
            question_type=request.question_type,
            max_attempts=request.max_attempts,
            reward_points=request.reward_points,
        )
    )
    return QuestionResponse.model_validate(result)



@router.delete(
    "/questions/{question_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete question",
    description='Delete a question if it can still be deleted safely.',
    responses={
        400: {
            'description': (
                'The question already has attempts and cannot be deleted safely.'
            ),
            'model': ErrorResponse,
        },
    },
)
async def delete_question(question_id: UUID, use_case: FromDishka[DeleteQuestionUseCase]) -> None:
    await use_case.execute(DeleteQuestionCommand(question_id=question_id))


@router.post(
    '/questions/{question_id}/answer-options',
    response_model=AnswerOptionResponse,
    status_code=status.HTTP_201_CREATED,
    summary='Create answer option',
    description='Adds a new answer option to the selected question.',
)
async def create_answer_option(question_id: UUID, request: CreateAnswerOptionRequest, use_case: FromDishka[CreateAnswerOptionUseCase]) -> AnswerOptionResponse:
    result = await use_case.execute(
        CreateAnswerOptionCommand(
            question_id=question_id,
            text=request.text,
            position=request.position,
            is_correct=request.is_correct,
        )
    )
    return AnswerOptionResponse.model_validate(result)



@router.put(
    '/answer-options/{answer_option_id}',
    response_model=AnswerOptionResponse,
    summary='Update answer option',
    description='Updates an existing answer option if the question was not used yet.',
)
async def update_answer_option(answer_option_id: UUID, request: UpdateAnswerOptionRequest, use_case: FromDishka[UpdateAnswerOptionUseCase]) -> AnswerOptionResponse:
    result = await use_case.execute(
        UpdateAnswerOptionCommand(
            answer_option_id=answer_option_id,
            text=request.text,
            position=request.position,
            is_correct=request.is_correct,
        )
    )
    return AnswerOptionResponse.model_validate(result)


@router.delete(
    '/answer-options/{answer_option_id}',
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete answer option",
    description='Delete an answer option if it can still be deleted safely.',
    responses={
        400: {
            'description': (
                    'The question already has attempts and cannot be deleted safely.'
            ),
            'model': ErrorResponse,
        },
    },
)
async def delete_answer_option(answer_option_id: UUID, use_case: FromDishka[DeleteAnswerOptionUseCase]) -> None:
    await use_case.execute(DeleteAnswerOptionCommand(answer_option_id=answer_option_id))