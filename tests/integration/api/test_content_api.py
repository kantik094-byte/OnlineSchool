from uuid import uuid4

from sqlalchemy import event

from app.infrastructure.database.models import CourseModel, ModuleModel, SectionModel, LectureModel


async def test_get_courses_returns_public_list(client, seeded_course_tree):
    response = await client.get('/api/courses')

    assert response.status_code == 200
    payload = response.json()
    assert len(payload) == 1
    assert payload[0]['title'] == seeded_course_tree.course_title



async def test_get_course_returns_single_course(client, seeded_course_tree):
    response = await client.get(f'/api/courses/{seeded_course_tree.course_id}')

    assert response.status_code == 200
    payload = response.json()
    assert payload['id'] == seeded_course_tree.course_id
    assert payload['title'] == seeded_course_tree.course_title



async def test_get_course_returns_404_when_course_is_missing(client):
    response = await client.get(f'/api/courses/{uuid4()}')

    assert response.status_code == 404
    payload = response.json()
    assert payload['error'] == 'course_not_found'



async def test_get_course_structure_returns_modules_sections_and_lectures(client, seeded_course_tree):
    response = await client.get(f'/api/courses/{seeded_course_tree.course_id}/structure')

    assert response.status_code == 200
    payload = response.json()
    assert payload['title'] == seeded_course_tree.course_title
    assert len(payload['modules']) == 1
    assert len(payload['modules'][0]['sections']) == 1
    assert len(payload['modules'][0]['sections'][0]['lectures']) == 1



async def test_get_lecture_returns_full_content(client, seeded_course_tree):
    response = await client.get(f'/api/lectures/{seeded_course_tree.lecture_id}')

    assert response.status_code == 200
    payload = response.json()
    assert payload['id'] == seeded_course_tree.lecture_id
    assert payload['content'] == seeded_course_tree.lecture_content




async def test_get_course_structure_query_count_does_not_grow_with_course_size(client, session_factory, test_engine, seeded_author_user):
    small_course_id = str(uuid4())     # 1 модуль × 1 секция × 1 лекция
    big_course_id = str(uuid4())       # 3 × 3 × 3
    async with session_factory() as session:
        for course_id, size in [(small_course_id, 1), (big_course_id, 3)]:
            session.add(CourseModel(id=course_id, title='Course', description='Description', author_id=seeded_author_user.id))
            for m in range(1, size + 1):
                module_id = str(uuid4())
                session.add(ModuleModel(id=module_id, course_id=course_id, title=f'Module {m}', description='Description', position=m))
                for s in range(1, size + 1):
                    section_id = str(uuid4())
                    session.add(SectionModel(id=section_id, module_id=module_id, title=f'Section {s}', description='Description', position=s))
                    for lecture in range(1, size + 1):
                        session.add(LectureModel(id=str(uuid4()), section_id=section_id, title=f'Lecture {lecture}', content='Content',
                                                 position=lecture))
        await session.commit()

    selects = []

    def count_select(conn, cursor, statement, *args):
        if statement.lstrip().upper().startswith('SELECT'):
            selects.append(statement)

    event.listen(test_engine.sync_engine, 'before_cursor_execute', count_select)
    try:
        small_response = await client.get(f'/api/courses/{small_course_id}/structure')
        small_count = len(selects)
        selects.clear()
        big_response = await client.get(f'/api/courses/{big_course_id}/structure')
        big_count = len(selects)
    finally:
        event.remove(test_engine.sync_engine, 'before_cursor_execute', count_select)

    assert small_response.status_code == 200
    assert big_response.status_code == 200
    assert len(big_response.json()['modules']) == 3
    assert big_count == small_count     # нет N+1: запросов столько же, сколько у маленького курса
    assert big_count <= 8
