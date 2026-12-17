from uuid import uuid4

from sqlalchemy import select, func

from app.infrastructure.database.models import LectureModel, QuestionModel, AnswerOptionModel, QuestionAttemptModel, \
    ProgressModel


async def test_foreign_author_cannot_update_question(
    client,
    other_author_auth_headers,
    seeded_interactive_tree,
):
    response = await client.put(
        f'/api/admin/questions/{seeded_interactive_tree.question_id}',
        headers=other_author_auth_headers,
        json={
            'text': 'Changed foreign question',
            'position': 1,
            'question_type': 'single_choice',
            'max_attempts': 2,
            'reward_points': 5,
        },
    )

    assert response.status_code == 403
    assert response.json()['error'] == 'permission_denied'


async def test_create_lecture_saves_shifted_question_position(client, author_auth_headers, seeded_interactive_tree, session_factory):
    response = await client.post(
        f'/api/admin/sections/{seeded_interactive_tree.section_id}/lectures',
        headers=author_auth_headers,
        json={'title': 'Intro', 'content': 'Lecture content', 'position': 1},
    )
    assert response.status_code == 201, response.text

    async with session_factory() as session:
        new_lecture = await session.get(LectureModel, response.json()['id'])
        old_lecture = await session.get(LectureModel, seeded_interactive_tree.lecture_id)
        question = await session.get(QuestionModel, seeded_interactive_tree.question_id)

    assert (new_lecture.position, old_lecture.position, question.position) == (1, 2, 3)


async def test_create_question_saves_shifted_positions(client, author_auth_headers, seeded_interactive_tree, session_factory):
    response = await client.post(
        f'/api/admin/sections/{seeded_interactive_tree.section_id}/questions',
        headers=author_auth_headers,
        json={'text': 'New question', 'position': 1, 'question_type': 'single_choice', 'max_attempts': 1, 'reward_points': 1},
    )
    assert response.status_code == 201, response.text

    async with session_factory() as session:
        new_question = await session.get(QuestionModel, response.json()['id'])
        lecture = await session.get(LectureModel, seeded_interactive_tree.lecture_id)
        question = await session.get(QuestionModel, seeded_interactive_tree.question_id)

    assert (new_question.position, lecture.position, question.position) == (1, 2, 3)


async def test_update_question_position_saves_shifted_lecture_position(client, author_auth_headers, seeded_interactive_tree,
                                                                       session_factory):
    response = await client.put(
        f'/api/admin/questions/{seeded_interactive_tree.question_id}',
        headers=author_auth_headers,
        json={'text': 'Which method reads a resource?', 'position': 1, 'question_type': 'single_choice', 'max_attempts': 2,
              'reward_points': 5},
    )
    assert response.status_code == 200, response.text

    async with session_factory() as session:
        lecture = await session.get(LectureModel, seeded_interactive_tree.lecture_id)
        question = await session.get(QuestionModel, seeded_interactive_tree.question_id)

    assert (question.position, lecture.position) == (1, 2)


async def test_delete_lecture_saves_shifted_question_position(client, author_auth_headers, seeded_interactive_tree, session_factory):
    response = await client.delete(f'/api/admin/lectures/{seeded_interactive_tree.lecture_id}', headers=author_auth_headers)
    assert response.status_code == 204

    async with session_factory() as session:
        question = await session.get(QuestionModel, seeded_interactive_tree.question_id)

    assert question.position == 1


async def test_create_answer_option_saves_shifted_option_positions(client, author_auth_headers, seeded_interactive_tree, session_factory):
    response = await client.post(
        f'/api/admin/questions/{seeded_interactive_tree.question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'PUT', 'position': 1, 'is_correct': False},
    )
    assert response.status_code == 201, response.text

    async with session_factory() as session:
        new_option = await session.get(AnswerOptionModel, response.json()['id'])
        wrong_option = await session.get(AnswerOptionModel, seeded_interactive_tree.wrong_option_id)
        correct_option = await session.get(AnswerOptionModel, seeded_interactive_tree.correct_option_id)

    assert (new_option.position, wrong_option.position, correct_option.position) == (1, 2, 3)


async def test_update_question_returns_400_when_question_has_attempts(client, author_auth_headers, student_auth_headers,
                                                                     seeded_interactive_tree):
    answer_response = await client.post(
        f'/api/learning/questions/{seeded_interactive_tree.question_id}/attempts',
        headers=student_auth_headers,
        json={'selected_option_ids': [seeded_interactive_tree.wrong_option_id]},
    )
    assert answer_response.status_code == 201

    response = await client.put(
        f'/api/admin/questions/{seeded_interactive_tree.question_id}',
        headers=author_auth_headers,
        json={'text': 'Changed', 'position': 2, 'question_type': 'single_choice', 'max_attempts': 2, 'reward_points': 5},
    )

    assert response.status_code == 400
    assert response.json()['error'] == 'application_error'


async def test_create_question_returns_400_when_position_is_out_of_range(client, author_auth_headers, seeded_interactive_tree):
    response = await client.post(
        f'/api/admin/sections/{seeded_interactive_tree.section_id}/questions',
        headers=author_auth_headers,
        json={'text': 'New question', 'position': 4, 'question_type': 'single_choice', 'max_attempts': 1, 'reward_points': 1},
    )

    assert response.status_code == 400
    assert response.json()['error'] == 'domain_error'


async def test_create_question_returns_404_when_section_is_missing(client, author_auth_headers):
    response = await client.post(
        f'/api/admin/sections/{uuid4()}/questions',
        headers=author_auth_headers,
        json={'text': 'New question', 'position': 1, 'question_type': 'single_choice', 'max_attempts': 1, 'reward_points': 1},
    )

    assert response.status_code == 404
    assert response.json()['error'] == 'section_not_found'


async def test_update_answer_option_returns_404_when_option_is_missing(client, author_auth_headers):
    response = await client.put(
        f'/api/admin/answer-options/{uuid4()}',
        headers=author_auth_headers,
        json={'text': 'GET', 'position': 1, 'is_correct': True},
    )

    assert response.status_code == 404
    assert response.json()['error'] == 'answer_option_not_found'



async def test_delete_question_removes_question_and_its_answer_options(client, author_auth_headers, seeded_interactive_tree,
                                                                       session_factory):
    response = await client.delete(f'/api/admin/questions/{seeded_interactive_tree.question_id}', headers=author_auth_headers)
    assert response.status_code == 204, response.text

    async with session_factory() as session:
        question = await session.get(QuestionModel, seeded_interactive_tree.question_id)
        answer_options_count = await session.scalar(select(func.count()).select_from(AnswerOptionModel))

    assert question is None
    assert answer_options_count == 0


async def test_delete_question_saves_shifted_positions(client, author_auth_headers, seeded_interactive_tree, session_factory):
    create_response = await client.post(
        f'/api/admin/sections/{seeded_interactive_tree.section_id}/questions',
        headers=author_auth_headers,
        json={'text': 'New question', 'position': 1, 'question_type': 'single_choice', 'max_attempts': 1, 'reward_points': 1},
    )
    assert create_response.status_code == 201, create_response.text

    response = await client.delete(f'/api/admin/questions/{create_response.json()["id"]}', headers=author_auth_headers)
    assert response.status_code == 204, response.text

    async with session_factory() as session:
        lecture = await session.get(LectureModel, seeded_interactive_tree.lecture_id)
        question = await session.get(QuestionModel, seeded_interactive_tree.question_id)

    assert (lecture.position, question.position) == (1, 2)


async def test_delete_question_returns_400_when_question_has_attempts(client, author_auth_headers, student_auth_headers,
                                                                     seeded_interactive_tree, session_factory):
    answer_response = await client.post(
        f'/api/learning/questions/{seeded_interactive_tree.question_id}/attempts',
        headers=student_auth_headers,
        json={'selected_option_ids': [seeded_interactive_tree.correct_option_id]},
    )
    assert answer_response.status_code == 201

    response = await client.delete(f'/api/admin/questions/{seeded_interactive_tree.question_id}', headers=author_auth_headers)

    assert response.status_code == 400
    assert response.json()['error'] == 'application_error'
    async with session_factory() as session:
        question = await session.get(QuestionModel, seeded_interactive_tree.question_id)
        attempts_count = await session.scalar(select(func.count()).select_from(QuestionAttemptModel))
        progress = (await session.execute(select(ProgressModel))).scalar_one()

    assert question is not None
    assert attempts_count == 1
    assert progress.total_points == 5
    assert progress.completed_question_ids == [seeded_interactive_tree.question_id]


async def test_delete_question_returns_404_when_question_is_missing(client, author_auth_headers):
    response = await client.delete(f'/api/admin/questions/{uuid4()}', headers=author_auth_headers)

    assert response.status_code == 404
    assert response.json()['error'] == 'question_not_found'


async def test_delete_answer_option_saves_shifted_option_positions(client, author_auth_headers, seeded_interactive_tree,
                                                                   session_factory):
    create_response = await client.post(
        f'/api/admin/questions/{seeded_interactive_tree.question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'PUT', 'position': 3, 'is_correct': False},
    )
    assert create_response.status_code == 201, create_response.text

    response = await client.delete(f'/api/admin/answer-options/{seeded_interactive_tree.wrong_option_id}', headers=author_auth_headers)
    assert response.status_code == 204, response.text

    async with session_factory() as session:
        deleted_option = await session.get(AnswerOptionModel, seeded_interactive_tree.wrong_option_id)
        correct_option = await session.get(AnswerOptionModel, seeded_interactive_tree.correct_option_id)
        new_option = await session.get(AnswerOptionModel, create_response.json()['id'])

    assert deleted_option is None
    assert (correct_option.position, new_option.position) == (1, 2)


async def test_delete_answer_option_returns_400_when_question_would_become_invalid(client, author_auth_headers,
                                                                                   seeded_interactive_tree, session_factory):
    response = await client.delete(f'/api/admin/answer-options/{seeded_interactive_tree.wrong_option_id}', headers=author_auth_headers)

    assert response.status_code == 400
    assert response.json()['error'] == 'domain_error'
    async with session_factory() as session:
        option = await session.get(AnswerOptionModel, seeded_interactive_tree.wrong_option_id)

    assert option is not None


async def test_delete_answer_option_returns_400_when_question_has_attempts(client, author_auth_headers, student_auth_headers,
                                                                          seeded_interactive_tree, session_factory):
    create_response = await client.post(
        f'/api/admin/questions/{seeded_interactive_tree.question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'PUT', 'position': 3, 'is_correct': False},
    )
    assert create_response.status_code == 201, create_response.text
    answer_response = await client.post(
        f'/api/learning/questions/{seeded_interactive_tree.question_id}/attempts',
        headers=student_auth_headers,
        json={'selected_option_ids': [seeded_interactive_tree.wrong_option_id]},
    )
    assert answer_response.status_code == 201

    response = await client.delete(f'/api/admin/answer-options/{create_response.json()["id"]}', headers=author_auth_headers)

    assert response.status_code == 400
    assert response.json()['error'] == 'application_error'
    async with session_factory() as session:
        option = await session.get(AnswerOptionModel, create_response.json()['id'])
        attempts_count = await session.scalar(select(func.count()).select_from(QuestionAttemptModel))

    assert option is not None
    assert attempts_count == 1


async def test_delete_answer_option_returns_404_when_option_is_missing(client, author_auth_headers):
    response = await client.delete(f'/api/admin/answer-options/{uuid4()}', headers=author_auth_headers)

    assert response.status_code == 404
    assert response.json()['error'] == 'answer_option_not_found'
