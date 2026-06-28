from pathlib import Path

from streamlit.testing.v1 import AppTest
from sqlmodel import SQLModel, create_engine

from app.dashboard.navigation import CONTEXT_RUN_KEY, CONTEXT_SCENARIO_KEY
from app.persistence.engine import get_engine
from app.schemas.settings import get_settings
from tests.fixtures.narrative.run_factory import build_persisted_run


def test_watch_page_renders_playback_controls_and_synchronized_scene(
    tmp_path: Path,
    monkeypatch,
) -> None:
    database_path = tmp_path / "narrative-dashboard.db"
    database_url = f"sqlite:///{database_path.as_posix()}"
    fixture = build_persisted_run(database_url=database_url)
    monkeypatch.setenv("DATABASE_URL", database_url)
    get_settings.cache_clear()
    get_engine.cache_clear()

    page = AppTest.from_file("app/dashboard/pages/run_narrative.py").run(timeout=10)

    assert not page.exception
    assert page.title[0].value == "Watch a run"
    assert page.selectbox
    assert page.slider
    labels = [button.label for button in page.button]
    assert "Play" in labels
    assert "Pause" in labels
    assert page.get("select_slider")
    assert any("Tick 1" in item.value for item in page.markdown)
    assert page.get("chat_message")
    assert page.expander
    assert any(expander.label == "Explore this run in detail" for expander in page.expander)
    assert any(expander.label == "Inspect event internals" for expander in page.expander)
    evidence_labels = [item.value for item in page.markdown]
    assert any("Goal" in value for value in evidence_labels)
    assert any("Memory influences" in value for value in evidence_labels)
    assert not any("Candidate actions" in value for value in evidence_labels)
    assert not any(value.strip() == "**Risk**" for value in evidence_labels)
    assert any("Run digest" in item.value for item in page.markdown)
    assert any("rising safety needs" in item.value.lower() for item in page.markdown)
    assert page.session_state[CONTEXT_RUN_KEY] == str(fixture.run_id)
    assert page.session_state[CONTEXT_SCENARIO_KEY] == str(fixture.scenario_id)

    next(button for button in page.button if button.label == "Play").click().run(timeout=10)
    assert not page.exception
    assert page.session_state["narrative_playback_state"].is_playing is True

    next(button for button in page.button if button.label == "Pause").click().run(timeout=10)
    assert not page.exception
    assert page.session_state["narrative_playback_state"].is_playing is False

    page.slider[0].set_value(3).run(timeout=10)
    assert not page.exception
    state = page.session_state["narrative_playback_state"]
    assert state.scene_index == 2
    assert page.expander


def test_scene_rendering_is_bounded_by_playback_window() -> None:
    from app.narrative.playback import scene_window_indices

    indices = scene_window_indices(total_scenes=500, scene_index=499, max_scenes=25)
    assert indices == list(range(475, 500))


def test_observatory_landing_prioritizes_a_completed_run(
    tmp_path: Path,
    monkeypatch,
) -> None:
    database_path = tmp_path / "narrative-landing.db"
    database_url = f"sqlite:///{database_path.as_posix()}"
    fixture = build_persisted_run(database_url=database_url)
    monkeypatch.setenv("DATABASE_URL", database_url)
    get_settings.cache_clear()
    get_engine.cache_clear()

    page = AppTest.from_file("app/dashboard/main.py").run(timeout=10)

    assert not page.exception
    assert page.title[0].value == "Behavior Lab Observatory"
    assert any(box.label == "Completed run to watch" for box in page.selectbox)
    assert any(link.label == "Watch selected run" for link in page.get("page_link"))
    assert page.session_state[CONTEXT_RUN_KEY] == str(fixture.run_id)
    assert page.session_state[CONTEXT_SCENARIO_KEY] == str(fixture.scenario_id)
    body_links = [link.label for link in page.get("page_link")]
    assert body_links == ["Watch selected run"]


def test_observatory_landing_explains_how_to_create_a_replayable_run(
    tmp_path: Path,
    monkeypatch,
) -> None:
    database_path = tmp_path / "empty-narrative-landing.db"
    database_url = f"sqlite:///{database_path.as_posix()}"
    engine = create_engine(database_url)
    SQLModel.metadata.create_all(engine)
    monkeypatch.setenv("DATABASE_URL", database_url)
    get_settings.cache_clear()
    get_engine.cache_clear()

    page = AppTest.from_file("app/dashboard/main.py").run(timeout=10)

    assert not page.exception
    messages = [item.value for item in page.info]
    assert any("Run a scenario" in message and "completed run" in message for message in messages)
    assert not page.get("page_link")
