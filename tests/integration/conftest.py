from collections.abc import AsyncIterator
from types import SimpleNamespace
from uuid import uuid4

import pytest
import pytest_asyncio
from dishka import Provider, Scope, from_context
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncEngine, AsyncSession, async_sessionmaker

from app.infrastructure.database.engine import build_engine
from app.infrastructure.database.models import (
    Base,
    CourseModel,
    LectureModel,
    ModuleModel,
    SectionModel,
    UserModel, AnswerOptionModel, QuestionAttemptModel, ProgressModel, QuestionModel,
)
from app.infrastructure.security.password_hasher import PwdlibPasswordHasher
from main import create_app, create_container

PASSWORD = 'strongpassword123'


class TestDatabaseProvider(Provider):
    """Перекрывает фабрику сессий из DatabaseProvider: её передаёт тест через context."""

    session_factory = from_context(provides=async_sessionmaker[AsyncSession], scope=Scope.APP)


@pytest_asyncio.fixture(scope='session')
async def test_engine(tmp_path_factory) -> AsyncIterator[AsyncEngine]:
    database_path = tmp_path_factory.mktemp('test_db') / 'test_fastapi_education.db'
    engine = build_engine(f'sqlite+aiosqlite:///{database_path}')
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest.fixture
def session_factory(test_engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(bind=test_engine, expire_on_commit=False)


@pytest_asyncio.fixture
async def app(session_factory: async_sessionmaker[AsyncSession]) -> AsyncIterator[FastAPI]:
    container = create_container(
        TestDatabaseProvider(),
        context={async_sessionmaker[AsyncSession]: session_factory},
    )
    yield create_app(container)
    await container.close()


@pytest_asyncio.fixture
async def client(app: FastAPI) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as client:
        yield client


@pytest_asyncio.fixture(autouse=True)
async def clear_database(session_factory: async_sessionmaker[AsyncSession]) -> None:
    async with session_factory() as session:
        for model in [AnswerOptionModel, QuestionAttemptModel, ProgressModel, QuestionModel, LectureModel, SectionModel, ModuleModel, CourseModel, UserModel]:
            await session.execute(delete(model))
        await session.commit()


@pytest_asyncio.fixture
async def seeded_course_tree(session_factory: async_sessionmaker[AsyncSession]):
    ids = SimpleNamespace(course_id=str(uuid4()), module_id=str(uuid4()), section_id=str(uuid4()), lecture_id=str(uuid4()), course_title='FastAPI course',
                          lecture_content='Lecture content')
    async with session_factory() as session:
        session.add_all([
            CourseModel(id=ids.course_id, title='FastAPI course', description='Clean architecture in practice.',
                        author_id=(await _seed_user(session_factory, email='example@example.com', role='admin')).id),
            ModuleModel(id=ids.module_id, course_id=ids.course_id, title='MVP stage', description='Content.', position=1),
            SectionModel(id=ids.section_id, module_id=ids.module_id, title='Auth section', description='JWT.', position=1),
            LectureModel(id=ids.lecture_id, section_id=ids.section_id, title='Bearer token', content='Lecture content', position=1),
        ])
        await session.commit()
    return ids


@pytest_asyncio.fixture
async def seeded_interactive_tree(session_factory, seeded_author_user):
    course_id = str(uuid4())
    module_id = str(uuid4())
    section_id = str(uuid4())
    lecture_id = str(uuid4())
    question_id = str(uuid4())
    wrong_option_id = str(uuid4())
    correct_option_id = str(uuid4())

    async with session_factory() as session:
        course = CourseModel(
            id=course_id,
            author_id=seeded_author_user.id,
            title='Interactive FastAPI',
            description='Course with questions inside sections.',
        )
        module = ModuleModel(
            id=module_id,
            course_id=course_id,
            title='HTTP',
            description='Methods',
            position=1,
        )
        section = SectionModel(
            id=section_id,
            module_id=module_id,
            title='Basics',
            description='Intro section',
            position=1,
        )
        lecture = LectureModel(
            id=lecture_id,
            section_id=section_id,
            title='GET and POST',
            content='Lecture content',
            position=1,
        )
        question = QuestionModel(
            id=question_id,
            section_id=section_id,
            text='Which method reads a resource?',
            position=2,
            question_type='single_choice',
            max_attempts=2,
            reward_points=5,
        )
        wrong_option = AnswerOptionModel(
            id=wrong_option_id,
            question_id=question_id,
            text='POST',
            position=1,
            is_correct=False,
        )
        correct_option = AnswerOptionModel(
            id=correct_option_id,
            question_id=question_id,
            text='GET',
            position=2,
            is_correct=True,
        )

        session.add_all(
            [
                course,
                module,
                section,
                lecture,
                question,
                wrong_option,
                correct_option,
            ]
        )
        await session.commit()

    return SimpleNamespace(
        course_id=course_id,
        module_id=module_id,
        section_id=section_id,
        lecture_id=lecture_id,
        question_id=question_id,
        wrong_option_id=wrong_option_id,
        correct_option_id=correct_option_id,
    )


async def _seed_user(session_factory, email: str, role: str) -> UserModel:
    async with session_factory() as session:
        user = UserModel(id=str(uuid4()), email=email, hashed_password=PwdlibPasswordHasher().hash(PASSWORD), role=role)
        session.add(user)
        await session.commit()
        return user


@pytest_asyncio.fixture
async def seeded_student_user(session_factory: async_sessionmaker[AsyncSession]):
    return await _seed_user(session_factory, 'student@example.com', 'student')


@pytest_asyncio.fixture
async def seeded_admin_user(session_factory: async_sessionmaker[AsyncSession]):
    return await _seed_user(session_factory, 'admin@example.com', 'admin')


@pytest_asyncio.fixture
async def seeded_author_user(session_factory: async_sessionmaker[AsyncSession]):
    return await _seed_user(session_factory, 'author@example.com', 'author')


@pytest_asyncio.fixture
async def seeded_other_author_user(session_factory: async_sessionmaker[AsyncSession]):
    return await _seed_user(session_factory, "author_other@example.com", "author")


async def _login(client: AsyncClient, email: str) -> dict[str, str]:
    response = await client.post('/api/auth/login', json={'email': email, 'password': PASSWORD})
    assert response.status_code == 200, response.text
    return {'Authorization': f"Bearer {response.json()['access_token']}"}


@pytest_asyncio.fixture
async def student_auth_headers(client: AsyncClient, seeded_student_user: UserModel):
    return await _login(client, seeded_student_user.email)


@pytest_asyncio.fixture
async def admin_auth_headers(client: AsyncClient, seeded_admin_user: UserModel):
    return await _login(client, seeded_admin_user.email)


@pytest_asyncio.fixture
async def author_auth_headers(client: AsyncClient, seeded_author_user: UserModel):
    return await _login(client, seeded_author_user.email)


@pytest_asyncio.fixture
async def other_author_auth_headers(client: AsyncClient, seeded_other_author_user: UserModel):
    return await _login(client, seeded_other_author_user.email)