from collections.abc import AsyncIterator

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import async_sessionmaker

from app.captures.models import Capture, Item
from app.captures.service import Wardrobe, save_capture
from app.config import Settings, get_settings
from app.database import Base, create_engine, create_sessionmaker
from app.main import create_app


def _settings(tmp_path) -> Settings:
    return Settings(database_url=f"sqlite+aiosqlite:///{tmp_path / 'test.db'}")


@pytest.fixture
async def search_client(tmp_path) -> AsyncIterator[tuple[AsyncClient, async_sessionmaker]]:
    settings = _settings(tmp_path)
    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield client, app.state.sessionmaker


async def _save(sessionmaker: async_sessionmaker, *items: tuple[str, str, str]) -> None:
    """Save one capture with items given as (name, category, description)."""
    wardrobe = Wardrobe.model_validate(
        {
            "items": [
                {"name": n, "category": c, "description": d, "best_frame_seconds": 0}
                for n, c, d in items
            ]
        },
        context={"frame_count": 1},
    )
    async with sessionmaker() as session:
        await save_capture(session, wardrobe.items, [b"frame"])


async def _names(client: AsyncClient, **params: str) -> list[str]:
    response = await client.get("/captures/items", params=params)
    assert response.status_code == 200
    return [item["name"] for item in response.json()]


async def test_a_spelling_variant_finds_the_other_spelling(search_client):
    client, sessionmaker = search_client
    await _save(
        sessionmaker,
        ("grey graphic T-shirt", "top", "Heather-grey crew neck"),
        ("black T-shirt", "top", "Plain black crew neck"),
    )

    assert await _names(client, search="gray") == ["grey graphic T-shirt"]
    assert await _names(client, search="grey") == ["grey graphic T-shirt"]


@pytest.mark.parametrize("query", ["tee", "tshirt", "t-shirt", "T shirt", "black tee"])
async def test_t_shirt_synonyms_find_a_t_shirt(search_client, query: str):
    client, sessionmaker = search_client
    await _save(
        sessionmaker,
        ("black T-shirt", "top", "Plain black crew neck"),
        ("blue plaid shirt", "top", "Button-up with a collar"),
    )

    assert await _names(client, search=query) == ["black T-shirt"]


async def test_a_t_in_t_shirt_does_not_match_every_word_starting_with_t(search_client):
    client, sessionmaker = search_client
    await _save(
        sessionmaker,
        ("black T-shirt", "top", "Plain"),
        ("tan shirt", "top", "Tone on tone"),
    )

    assert await _names(client, search="t-shirt") == ["black T-shirt"]


async def test_the_last_word_matches_as_a_prefix_while_typing(search_client):
    client, sessionmaker = search_client
    await _save(sessionmaker, ("brown jacket", "outerwear", "Camp collar"))

    assert await _names(client, search="brown jack") == ["brown jacket"]
    # Only the last word is a prefix: a finished earlier word must match whole.
    assert await _names(client, search="bro jacket") == []


async def test_every_word_must_match(search_client):
    client, sessionmaker = search_client
    await _save(
        sessionmaker,
        ("black T-shirt", "top", "Plain"),
        ("black trousers", "pants", "Slim fit"),
    )

    assert await _names(client, search="black trousers") == ["black trousers"]
    # "pants" is a synonym of "trousers" and also the category.
    assert await _names(client, search="black pants") == ["black trousers"]


async def test_a_word_in_the_name_ranks_above_the_same_word_in_a_description(search_client):
    client, sessionmaker = search_client
    await _save(
        sessionmaker,
        ("plain shirt", "top", "Worn with green trousers"),
        ("green shirt", "top", "Sage"),
        # Filler without "green", so the word is rare enough for BM25 to weigh it.
        ("red scarf", "accessory", "Wool"),
        ("blue sock", "socks", "Cotton"),
        ("white cap", "accessory", "Cotton"),
    )

    assert await _names(client, search="green", sort="relevance") == [
        "green shirt",
        "plain shirt",
    ]


async def test_a_name_match_ranks_above_a_rarer_synonym_in_a_description(search_client):
    client, sessionmaker = search_client
    await _save(
        sessionmaker,
        ("black T-shirt", "top", "Plain crew neck"),
        ("grey T-shirt", "top", "Crew neck"),
        # "tee" is rarer than "t shirt" here, so plain BM25 scores this item highest.
        ("brown overshirt", "outerwear", "Layered over a black tee"),
    )

    names = await _names(client, search="tee", sort="relevance")
    assert sorted(names[:2]) == ["black T-shirt", "grey T-shirt"]
    assert names[2] == "brown overshirt"


async def test_relevance_without_a_search_lists_newest_first(search_client):
    client, sessionmaker = search_client
    await _save(sessionmaker, ("black T-shirt", "top", "Plain"))
    await _save(sessionmaker, ("red scarf", "accessory", "Wool"))

    assert await _names(client, sort="relevance") == ["red scarf", "black T-shirt"]


async def test_query_and_category_filter_combine(search_client):
    client, sessionmaker = search_client
    await _save(
        sessionmaker,
        ("black T-shirt", "top", "Plain"),
        ("black socks", "socks", "Ankle"),
    )

    assert await _names(client, search="black", category="socks") == ["black socks"]


@pytest.mark.parametrize("query", ['"', "*", "(", "-", ":", "it's", 'NOT "x', "AND OR"])
async def test_search_syntax_in_the_query_never_errors(search_client, query: str):
    client, sessionmaker = search_client
    await _save(sessionmaker, ("black T-shirt", "top", "Plain"))

    response = await client.get("/captures/items", params={"search": query})

    assert response.status_code == 200


async def test_a_search_without_words_matches_nothing(search_client):
    client, sessionmaker = search_client
    await _save(sessionmaker, ("black T-shirt", "top", "Plain"), ("red scarf", "accessory", "Wool"))

    assert await _names(client, search="!!!") == []


async def test_a_deleted_item_is_not_found_under_a_reused_id(search_client):
    client, sessionmaker = search_client
    await _save(sessionmaker, ("red scarf", "accessory", "Wool"))
    async with sessionmaker() as session:
        await session.execute(delete(Capture))
        await session.commit()
    # SQLite gives the next row the highest id plus one, so this reuses the scarf's id.
    await _save(sessionmaker, ("blue sock", "socks", "Cotton"))

    assert await _names(client, search="scarf") == []
    assert await _names(client, search="sock") == ["blue sock"]


async def test_items_saved_before_the_index_existed_are_searchable(tmp_path):
    settings = _settings(tmp_path)
    # A database from before search: tables only, no index or triggers.
    engine = create_engine(settings.database_url)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with create_sessionmaker(engine)() as session:
        session.add(
            Capture(
                items=[
                    Item(
                        name="grey T-shirt",
                        description="Plain",
                        category="top",
                        seconds=0,
                        image=b"frame",
                    )
                ]
            )
        )
        await session.commit()
    await engine.dispose()

    app = create_app(settings)
    app.dependency_overrides[get_settings] = lambda: settings
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            assert await _names(client, search="gray tee") == ["grey T-shirt"]
    # A second startup on the same file must not index the item twice.
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            assert await _names(client, search="gray tee") == ["grey T-shirt"]
