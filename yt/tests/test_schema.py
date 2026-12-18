import copy
import json
import os

from vidlib import schema

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLE = os.path.join(os.path.dirname(HERE), "configuration", "cache_stampede.json")


def load():
    with open(SAMPLE) as f:
        return json.load(f)


def test_sample_project_is_valid():
    errors, warnings, info = schema.validate_project(load())
    assert errors == []
    assert 3 * 60 < info["estimated_seconds"] < 9 * 60


def test_unknown_edge_id_is_reported_with_scene_title():
    raw = load()
    raw["scenes"][2]["edges"][0]["to"] = "ghost"
    errors, _, _ = schema.validate_project(raw)
    assert len(errors) == 1
    assert "ghost" in errors[0] and "scenes[3]" in errors[0] and "Cache-aside" in errors[0]


def test_unknown_layout_lists_valid_layouts():
    raw = load()
    raw["scenes"][1]["layout"] = "bogus"
    errors, _, _ = schema.validate_project(raw)
    assert len(errors) == 1 and "unknown layout" in errors[0]


def test_typo_field_is_flagged_once():
    raw = load()
    raw["scenes"][-1]["pointz"] = []
    errors, _, _ = schema.validate_project(raw)
    assert errors == [e for e in errors if "pointz" in e] and len(errors) == 1


def test_bad_color_and_speech_rate():
    raw = load()
    raw["speech_rate"] = "fast"
    raw["scenes"][2]["nodes"][0]["color"] = "pink"
    errors, _, _ = schema.validate_project(raw)
    assert any("speech_rate" in e for e in errors) and any("color" in e for e in errors)


def test_highlight_line_out_of_range():
    raw = load()
    code = next(s for s in raw["scenes"] if s["layout"] == "code")
    code["highlights"][0]["lines"] = [99]
    errors, _, _ = schema.validate_project(raw)
    assert any("outside 1.." in e for e in errors)


def test_lint_warnings():
    raw = copy.deepcopy(load())
    arch = raw["scenes"][2]
    arch["nodes"][0]["label"] = "A label that is far too long"
    arch["nodes"][1]["x"] = arch["nodes"][0]["x"] + 1
    arch["edges"][0]["cue"] = "words that are never spoken"
    raw["scenes"][1]["narration"] = "Short."  # also trips min_length validation? (10 chars) -> keep valid
    raw["scenes"][1]["narration"] = "Too short narration here."
    _, warnings, _ = schema.validate_project(raw)
    text = "\n".join(warnings)
    assert "longer than 18" in text
    assert "too close" in text
    assert "never spoken" in text
    assert "only" in text and "words" in text


def test_missing_chapters_warns():
    raw = load()
    for s in raw["scenes"]:
        s.pop("chapter", None)
    _, warnings, _ = schema.validate_project(raw)
    assert any("chapter" in w for w in warnings)


def test_length_outside_target_warns():
    raw = load()
    raw["target_minutes"] = [10, 12]
    _, warnings, _ = schema.validate_project(raw)
    assert any("outside the 10-12 min target" in w for w in warnings)
