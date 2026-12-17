from uuid import uuid4

from sqlalchemy import select, func

from app.infrastructure.database.models import QuestionAttemptModel, ProgressModel


async def test_get_question_attempt_returns_question_state(
    client,
    student_auth_headers,
    seeded_interactive_tree,
):
    response = await client.get(
        f'/api/learning/questions/{seeded_interactive_tree.question_id}/attempt',
        headers=student_auth_headers,
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload['question_id'] == seeded_interactive_tree.question_id
    assert payload['can_submit'] is True
    assert payload['is_solved'] is False
    assert len(payload['answer_options']) == 2


async def test_submit_question_answer_returns_created_attempt(
    client,
    student_auth_headers,
    seeded_interactive_tree,
):
    response = await client.post(
        f'/api/learning/questions/{seeded_interactive_tree.question_id}/attempts',
        headers=student_auth_headers,
        json={'selected_option_ids': [seeded_interactive_tree.correct_option_id]},
    )

    assert response.status_code == 201
    payload = response.json()
    assert payload['result_status'] == 'correct'
    assert payload['awarded_points'] == 5
    assert payload['selected_option_ids'] == [seeded_interactive_tree.correct_option_id]


async def test_get_question_attempt_result_returns_previous_attempt(
    client,
    student_auth_headers,
    seeded_interactive_tree,
):
    submit_response = await client.post(
        f'/api/learning/questions/{seeded_interactive_tree.question_id}/attempts',
        headers=student_auth_headers,
        json={'selected_option_ids': [seeded_interactive_tree.correct_option_id]},
    )
    attempt_id = submit_response.json()['attempt_id']

    result_response = await client.get(
        f'/api/learning/attempts/{attempt_id}/result',
        headers=student_auth_headers,
    )

    assert result_response.status_code == 200
    assert result_response.json()['attempt_id'] == attempt_id



async def test_submit_question_answer_returns_400_when_question_is_already_solved(
    client,
    student_auth_headers,
    seeded_interactive_tree,
    session_factory,
):
    first_response = await client.post(
        f'/api/learning/questions/{seeded_interactive_tree.question_id}/attempts',
        headers=student_auth_headers,
        json={'selected_option_ids': [seeded_interactive_tree.correct_option_id]},
    )
    assert first_response.status_code == 201

    response = await client.post(
        f'/api/learning/questions/{seeded_interactive_tree.question_id}/attempts',
        headers=student_auth_headers,
        json={'selected_option_ids': [seeded_interactive_tree.correct_option_id]},
    )

    assert response.status_code == 400
    assert response.json()['error'] == 'domain_error'
    async with session_factory() as session:
        assert await session.scalar(select(func.count()).select_from(QuestionAttemptModel)) == 1


async def test_submit_question_answer_returns_400_when_attempt_limit_is_reached(
    client,
    student_auth_headers,
    seeded_interactive_tree,
    session_factory,
):
    for _ in range(2):     # max_attempts = 2
        wrong_response = await client.post(
            f'/api/learning/questions/{seeded_interactive_tree.question_id}/attempts',
            headers=student_auth_headers,
            json={'selected_option_ids': [seeded_interactive_tree.wrong_option_id]},
        )
        assert wrong_response.status_code == 201

    response = await client.post(
        f'/api/learning/questions/{seeded_interactive_tree.question_id}/attempts',
        headers=student_auth_headers,
        json={'selected_option_ids': [seeded_interactive_tree.correct_option_id]},
    )

    assert response.status_code == 400
    assert response.json()['error'] == 'domain_error'
    async with session_factory() as session:
        assert await session.scalar(select(func.count()).select_from(QuestionAttemptModel)) == 2


async def test_submit_question_answer_returns_400_for_two_options_in_single_choice(
    client,
    student_auth_headers,
    seeded_interactive_tree,
    session_factory,
):
    response = await client.post(
        f'/api/learning/questions/{seeded_interactive_tree.question_id}/attempts',
        headers=student_auth_headers,
        json={'selected_option_ids': [seeded_interactive_tree.wrong_option_id, seeded_interactive_tree.correct_option_id]},
    )

    assert response.status_code == 400
    assert response.json()['error'] == 'domain_error'
    async with session_factory() as session:
        assert await session.scalar(select(func.count()).select_from(QuestionAttemptModel)) == 0


async def test_get_question_attempt_returns_404_when_question_is_missing(client, student_auth_headers):
    response = await client.get(f'/api/learning/questions/{uuid4()}/attempt', headers=student_auth_headers)

    assert response.status_code == 404
    assert response.json()['error'] == 'question_not_found'


async def test_get_question_attempt_result_returns_404_when_attempt_is_missing(client, student_auth_headers):
    response = await client.get(f'/api/learning/attempts/{uuid4()}/result', headers=student_auth_headers)

    assert response.status_code == 404
    assert response.json()['error'] == 'question_attempt_not_found'


async def test_second_correct_answer_updates_progress_in_database(
    client,
    author_auth_headers,
    student_auth_headers,
    seeded_interactive_tree,
    session_factory,
):
    question_response = await client.post(
        f'/api/admin/sections/{seeded_interactive_tree.section_id}/questions',
        headers=author_auth_headers,
        json={'text': 'Which method creates a resource?', 'position': 3, 'question_type': 'single_choice', 'max_attempts': 1,
              'reward_points': 3},
    )
    assert question_response.status_code == 201, question_response.text
    second_question_id = question_response.json()['id']
    correct_option_response = await client.post(
        f'/api/admin/questions/{second_question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'POST', 'position': 1, 'is_correct': True},
    )
    assert correct_option_response.status_code == 201, correct_option_response.text
    wrong_option_response = await client.post(
        f'/api/admin/questions/{second_question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'GET', 'position': 2, 'is_correct': False},
    )
    assert wrong_option_response.status_code == 201, wrong_option_response.text

    first_answer = await client.post(
        f'/api/learning/questions/{seeded_interactive_tree.question_id}/attempts',
        headers=student_auth_headers,
        json={'selected_option_ids': [seeded_interactive_tree.correct_option_id]},
    )
    assert first_answer.status_code == 201
    second_answer = await client.post(
        f'/api/learning/questions/{second_question_id}/attempts',
        headers=student_auth_headers,
        json={'selected_option_ids': [correct_option_response.json()['id']]},
    )
    assert second_answer.status_code == 201

    async with session_factory() as session:
        progress = (await session.execute(select(ProgressModel))).scalar_one()

    assert progress.total_points == 8
    assert sorted(progress.completed_question_ids) == sorted([seeded_interactive_tree.question_id, second_question_id])
    assert progress.completed_section_ids == [seeded_interactive_tree.section_id]
    assert progress.completed_module_ids == [seeded_interactive_tree.module_id]
