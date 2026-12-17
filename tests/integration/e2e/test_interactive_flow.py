from sqlalchemy import select

from app.infrastructure.database.models import ProgressModel, QuestionAttemptModel, AnswerOptionModel, QuestionModel


async def test_interactive_flow_from_author_setup_to_student_progress(
    client,
    author_auth_headers,
    student_auth_headers,
    session_factory,
):
    course_response = await client.post(
        '/api/admin/courses',
        headers=author_auth_headers,
        json={
            'title': 'Interactive FastAPI',
            'description': 'Course with questions inside sections.',
        },
    )
    assert course_response.status_code == 201, course_response.text
    course_id = course_response.json()['id']

    module_response = await client.post(
        f'/api/admin/courses/{course_id}/modules',
        headers=author_auth_headers,
        json={'title': 'HTTP', 'description': 'Methods', 'position': 1},
    )
    assert module_response.status_code == 201, module_response.text
    module_id = module_response.json()['id']

    section_response = await client.post(
        f'/api/admin/modules/{module_id}/sections',
        headers=author_auth_headers,
        json={'title': 'Basics', 'description': 'Intro', 'position': 1},
    )
    assert section_response.status_code == 201, section_response.text
    section_id = section_response.json()['id']

    question_response = await client.post(
        f'/api/admin/sections/{section_id}/questions',
        headers=author_auth_headers,
        json={
            'text': 'Which method reads a resource?',
            'position': 1,
            'question_type': 'single_choice',
            'max_attempts': 2,
            'reward_points': 5,
        },
    )
    assert question_response.status_code == 201, question_response.text
    question_id = question_response.json()['id']

    wrong_option_response = await client.post(
        f'/api/admin/questions/{question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'POST', 'position': 1, 'is_correct': False},
    )
    assert wrong_option_response.status_code == 201, wrong_option_response.text
    correct_option_response = await client.post(
        f'/api/admin/questions/{question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'GET', 'position': 2, 'is_correct': True},
    )
    assert correct_option_response.status_code == 201, correct_option_response.text
    correct_option_id = correct_option_response.json()['id']

    start_response = await client.get(
        f'/api/learning/questions/{question_id}/attempt',
        headers=student_auth_headers,
    )
    assert start_response.status_code == 200

    submit_response = await client.post(
        f'/api/learning/questions/{question_id}/attempts',
        headers=student_auth_headers,
        json={'selected_option_ids': [correct_option_id]},
    )
    assert submit_response.status_code == 201

    async with session_factory() as session:
        attempts = (await session.execute(select(QuestionAttemptModel))).scalars().all()
        progress_items = (await session.execute(select(ProgressModel))).scalars().all()

    assert len(attempts) == 1
    assert attempts[0].result_status == 'correct'
    assert len(progress_items) == 1
    assert progress_items[0].course_id == course_id
    assert progress_items[0].total_points == 5
    assert progress_items[0].completed_question_ids == [question_id]
    assert progress_items[0].completed_section_ids == [section_id]
    assert progress_items[0].completed_module_ids == [module_id]



async def test_interactive_flow_delete_answer_options_and_question(client, author_auth_headers, session_factory):
    course_response = await client.post(
        '/api/admin/courses',
        headers=author_auth_headers,
        json={
            'title': 'Interactive FastAPI',
            'description': 'Course with questions inside sections.',
        },
    )
    assert course_response.status_code == 201, course_response.text
    course_id = course_response.json()['id']

    module_response = await client.post(
        f'/api/admin/courses/{course_id}/modules',
        headers=author_auth_headers,
        json={'title': 'HTTP', 'description': 'Methods', 'position': 1},
    )
    assert module_response.status_code == 201, module_response.text
    module_id = module_response.json()['id']

    section_response = await client.post(
        f'/api/admin/modules/{module_id}/sections',
        headers=author_auth_headers,
        json={'title': 'Basics', 'description': 'Intro', 'position': 1},
    )
    assert section_response.status_code == 201, section_response.text
    section_id = section_response.json()['id']

    question_response = await client.post(
        f'/api/admin/sections/{section_id}/questions',
        headers=author_auth_headers,
        json={
            'text': 'Test Question',
            'position': 1,
            'question_type': 'single_choice',
            'max_attempts': 2,
            'reward_points': 5,
        },
    )
    assert question_response.status_code == 201, question_response.text
    question_id = question_response.json()['id']


    wrong_option_response_one = await client.post(
        f'/api/admin/questions/{question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'Answer 1', 'position': 1, 'is_correct': False},
    )
    assert wrong_option_response_one.status_code == 201, wrong_option_response_one.text
    wrong_option_one_id = wrong_option_response_one.json()['id']

    wrong_option_response_two = await client.post(
        f'/api/admin/questions/{question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'Answer 2', 'position': 2, 'is_correct': False},
    )
    assert wrong_option_response_two.status_code == 201, wrong_option_response_two.text
    wrong_option_two_id = wrong_option_response_two.json()['id']

    correct_option_response = await client.post(
        f'/api/admin/questions/{question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'Answer 3', 'position': 3, 'is_correct': True},
    )
    assert correct_option_response.status_code == 201, correct_option_response.text
    correct_option_id = correct_option_response.json()['id']

    delete_wrong_option_response = await client.delete(
        f'/api/admin/answer-options/{wrong_option_one_id}',
        headers=author_auth_headers,
    )
    assert delete_wrong_option_response.status_code == 204, delete_wrong_option_response.text
    async with session_factory() as session:
        answer_options = (await session.execute(select(AnswerOptionModel))).scalars().all()

    assert len(answer_options) == 2
    assert wrong_option_one_id not in [answer_option.id for answer_option in answer_options]
    assert sorted((option.position, option.id, option.is_correct) for option in answer_options) == [
        (1, wrong_option_two_id, False),
        (2, correct_option_id, True),
    ]

    delete_question_response = await client.delete(
        f'/api/admin/questions/{question_id}',
        headers=author_auth_headers,
    )
    assert delete_question_response.status_code == 204, delete_question_response.text

    course_structure_response = await client.get(
        f'/api/courses/{course_id}/structure',
    )
    assert course_structure_response.status_code == 200, course_structure_response.text

    assert question_id not in course_structure_response.json()['modules'][0]['sections'][0]['question_ids']

    async with session_factory() as session:
        question = await session.get(QuestionModel, question_id)
        answer_options = (await session.execute(select(AnswerOptionModel))).scalars().all()

    assert question is None
    assert answer_options == []



async def test_interactive_flow_try_delete_answer_option_and_question_with_student_attempt(client, author_auth_headers,
                                                                                                       session_factory,
                                                                                                       student_auth_headers):
    course_response = await client.post(
        '/api/admin/courses',
        headers=author_auth_headers,
        json={
            'title': 'Interactive FastAPI',
            'description': 'Course with questions inside sections.',
        },
    )
    assert course_response.status_code == 201, course_response.text
    course_id = course_response.json()['id']

    module_response = await client.post(
        f'/api/admin/courses/{course_id}/modules',
        headers=author_auth_headers,
        json={'title': 'HTTP', 'description': 'Methods', 'position': 1},
    )
    assert module_response.status_code == 201, module_response.text
    module_id = module_response.json()['id']

    section_response = await client.post(
        f'/api/admin/modules/{module_id}/sections',
        headers=author_auth_headers,
        json={'title': 'Basics', 'description': 'Intro', 'position': 1},
    )
    assert section_response.status_code == 201, section_response.text
    section_id = section_response.json()['id']

    question_response = await client.post(
        f'/api/admin/sections/{section_id}/questions',
        headers=author_auth_headers,
        json={
            'text': 'Test Question',
            'position': 1,
            'question_type': 'single_choice',
            'max_attempts': 2,
            'reward_points': 5,
        },
    )
    assert question_response.status_code == 201, question_response.text
    question_id = question_response.json()['id']


    wrong_option_response_one = await client.post(
        f'/api/admin/questions/{question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'Answer 1', 'position': 1, 'is_correct': False},
    )
    assert wrong_option_response_one.status_code == 201, wrong_option_response_one.text
    wrong_option_one_id = wrong_option_response_one.json()['id']

    wrong_option_response_two = await client.post(
        f'/api/admin/questions/{question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'Answer 2', 'position': 2, 'is_correct': False},
    )
    assert wrong_option_response_two.status_code == 201, wrong_option_response_two.text
    wrong_option_two_id = wrong_option_response_two.json()['id']

    correct_option_response = await client.post(
        f'/api/admin/questions/{question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'Answer 3', 'position': 3, 'is_correct': True},
    )
    assert correct_option_response.status_code == 201, correct_option_response.text
    correct_option_id = correct_option_response.json()['id']

    start_response = await client.get(
        f'/api/learning/questions/{question_id}/attempt',
        headers=student_auth_headers,
    )
    assert start_response.status_code == 200

    submit_response = await client.post(
        f'/api/learning/questions/{question_id}/attempts',
        headers=student_auth_headers,
        json={'selected_option_ids': [correct_option_id]},
    )
    assert submit_response.status_code == 201

    delete_wrong_option_response = await client.delete(
        f'/api/admin/answer-options/{wrong_option_one_id}',
        headers=author_auth_headers,
    )
    assert delete_wrong_option_response.status_code == 400, delete_wrong_option_response.text
    assert delete_wrong_option_response.json() == {'error': 'application_error',
                                                   'message': 'Question already has student attempts and cannot be deleted safely.'}

    delete_question_response = await client.delete(
        f'/api/admin/questions/{question_id}',
        headers=author_auth_headers,
    )
    assert delete_question_response.status_code == 400, delete_question_response.text
    assert delete_question_response.json() == {'error': 'application_error',
                                               'message': 'Question already has student attempts and cannot be deleted safely.'}


    async with session_factory() as session:
        question = await session.get(QuestionModel, question_id)
        answer_options = (await session.execute(select(AnswerOptionModel))).scalars().all()
        attempts = (await session.execute(select(QuestionAttemptModel))).scalars().all()
        progress = (await session.execute(select(ProgressModel))).scalar_one()

    assert question is not None
    assert {option.id for option in answer_options} == {wrong_option_one_id, wrong_option_two_id, correct_option_id}
    assert [attempt.selected_option_ids for attempt in attempts] == [[correct_option_id]]
    assert progress.total_points == 5
    assert progress.completed_question_ids == [question_id]



async def test_interactive_flow_try_delete_one_correct_answer_option(client, author_auth_headers, session_factory):
    course_response = await client.post(
        '/api/admin/courses',
        headers=author_auth_headers,
        json={
            'title': 'Interactive FastAPI',
            'description': 'Course with questions inside sections.',
        },
    )
    assert course_response.status_code == 201, course_response.text
    course_id = course_response.json()['id']

    module_response = await client.post(
        f'/api/admin/courses/{course_id}/modules',
        headers=author_auth_headers,
        json={'title': 'HTTP', 'description': 'Methods', 'position': 1},
    )
    assert module_response.status_code == 201, module_response.text
    module_id = module_response.json()['id']

    section_response = await client.post(
        f'/api/admin/modules/{module_id}/sections',
        headers=author_auth_headers,
        json={'title': 'Basics', 'description': 'Intro', 'position': 1},
    )
    assert section_response.status_code == 201, section_response.text
    section_id = section_response.json()['id']

    question_response = await client.post(
        f'/api/admin/sections/{section_id}/questions',
        headers=author_auth_headers,
        json={
            'text': 'Test Question',
            'position': 1,
            'question_type': 'single_choice',
            'max_attempts': 2,
            'reward_points': 5,
        },
    )
    assert question_response.status_code == 201, question_response.text
    question_id = question_response.json()['id']

    wrong_option_response_one = await client.post(
        f'/api/admin/questions/{question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'Answer 1', 'position': 1, 'is_correct': False},
    )
    assert wrong_option_response_one.status_code == 201, wrong_option_response_one.text
    wrong_option_one_id = wrong_option_response_one.json()['id']

    wrong_option_response_two = await client.post(
        f'/api/admin/questions/{question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'Answer 2', 'position': 2, 'is_correct': False},
    )
    assert wrong_option_response_two.status_code == 201, wrong_option_response_two.text
    wrong_option_two_id = wrong_option_response_two.json()['id']

    correct_option_response = await client.post(
        f'/api/admin/questions/{question_id}/answer-options',
        headers=author_auth_headers,
        json={'text': 'Answer 3', 'position': 3, 'is_correct': True},
    )
    assert correct_option_response.status_code == 201, correct_option_response.text
    correct_option_id = correct_option_response.json()['id']

    delete_correct_option_response = await client.delete(
        f'/api/admin/answer-options/{correct_option_id}',
        headers=author_auth_headers,
    )
    assert delete_correct_option_response.status_code == 400, delete_correct_option_response.text
    assert delete_correct_option_response.json() == {'error': 'domain_error',
                                                     'message': 'Question must have at least one correct answer option.'}
    async with session_factory() as session:
        answer_options = (await session.execute(select(AnswerOptionModel))).scalars().all()

    assert {option.id for option in answer_options} == {wrong_option_one_id, wrong_option_two_id, correct_option_id}

