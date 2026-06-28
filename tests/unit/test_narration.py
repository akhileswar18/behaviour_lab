from __future__ import annotations

import re
from pathlib import Path

from app.narrative.narration import narrate
from app.narrative.service import get_run_timeline
from tests.fixtures.narrative.run_factory import build_persisted_run

GOLDEN = Path("tests/fixtures/narrative/representative_narration.txt")
NUMERIC_TOKEN = re.compile(r"(?<![A-Za-z])\d+(?:\.\d+)?")


def _golden_bytes() -> bytes:
    return GOLDEN.read_text(encoding="utf-8").replace("\r\n", "\n").encode("utf-8")


def _lines(timeline) -> list[str]:
    return [event.narration for scene in timeline.scenes for event in scene.events]


def test_narration_is_built_from_structured_fields_only() -> None:
    fixture = build_persisted_run()
    timeline = get_run_timeline(fixture.run_id, engine=fixture.engine)

    for scene in timeline.scenes:
        for event in scene.events:
            line = narrate(event)
            assert line == event.narration
            assert line.endswith(".")
            assert not NUMERIC_TOKEN.search(line)
            if event.normalized_content:
                assert event.normalized_content not in line
            assert not re.search(r"\b(\w+)\s+(warns?|proposes?):\s*\1\s+\2\b", line, re.I)

    assert "Ari's safety need rose." in _lines(timeline)
    assert "The simulation run began." in _lines(timeline)
    assert "The simulation run ended." in _lines(timeline)
    assert "Ari's state changed." not in _lines(timeline)


def test_narration_is_byte_identical_across_reconstruction() -> None:
    first_fixture = build_persisted_run()
    second_fixture = build_persisted_run()

    first = "\n".join(
        _lines(get_run_timeline(first_fixture.run_id, engine=first_fixture.engine))
    ) + "\n"
    second = "\n".join(
        _lines(get_run_timeline(second_fixture.run_id, engine=second_fixture.engine))
    ) + "\n"

    assert first.encode("utf-8") == second.encode("utf-8")
    assert first.encode("utf-8") == _golden_bytes()
