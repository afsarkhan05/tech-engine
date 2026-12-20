import copy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from pipeline_lib import align, validate  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
TOPICS = os.path.join(os.path.dirname(HERE), "topics")


def load(name):
    with open(os.path.join(TOPICS, name)) as f:
        return json.load(f)


# ------------------------------------------------------------------ alignment
def words(spec):
    return [{"text": t, "start": s, "end": e} for t, s, e in spec]


def test_whisper_spelling_differences_still_align_to_script_words():
    narration = "When OrderService sends 42 events, Kafka appends them."
    # Whisper split the camelCase word and spelled the number out
    heard = words([("When", 0.1, 0.3), ("Order", 0.4, 0.6), ("service", 0.6, 0.9), ("sends", 1.0, 1.3),
                   ("forty", 1.4, 1.6), ("two", 1.6, 1.8), ("events", 1.9, 2.3), ("Kafka", 2.4, 2.8),
                   ("appends", 2.9, 3.3), ("them", 3.3, 3.5)])
    toks = align.align_tokens(narration, heard, 3.8)
    assert [t["w"] for t in toks] == narration.split()           # captions keep the script's spelling
    by = {t["w"]: t for t in toks}
    assert abs(by["OrderService"]["s"] - 0.4) < 0.05 and abs(by["OrderService"]["e"] - 0.9) < 0.05
    assert by["sends"]["s"] == 1.0
    assert 1.3 <= by["42"]["s"] <= 1.5 and by["42"]["e"] >= 1.5   # interpolated inside "forty two"
    starts = [t["s"] for t in toks]
    assert starts == sorted(starts)
    assert all(t["s"] <= t["e"] <= 3.8 for t in toks)


def test_alignment_without_recogniser_words_spreads_evenly():
    toks = align.align_tokens("one two three four five six", [], 6.0)
    assert toks[0]["s"] < 0.5 and toks[-1]["e"] > 5.0
    assert [t["s"] for t in toks] == sorted(t["s"] for t in toks)


def test_extra_and_missing_recogniser_words_do_not_break_alignment():
    narration = "Redis is healthy but the database is on fire"
    heard = words([("Redis", 0.1, 0.4), ("is", 0.5, 0.6), ("really", 0.6, 0.9), ("healthy", 1.0, 1.4),
                   ("the", 1.8, 1.9), ("database", 2.0, 2.5), ("fire", 3.1, 3.4)])   # "but", "is", "on" missed
    toks = align.align_tokens(narration, heard, 3.6)
    by = {t["w"]: t for t in toks}
    assert by["Redis"]["s"] == 0.1 and by["database"]["s"] == 2.0 and by["fire"]["s"] == 3.1
    assert 1.4 <= by["but"]["s"] < 1.8                         # interpolated between healthy and the
    assert [t["s"] for t in toks] == sorted(t["s"] for t in toks)


def test_find_phrase_ignores_case_punctuation_and_token_boundaries():
    toks = "When OrderService sends an event, Kafka appends it.".split()
    assert align.find_phrase(toks, "sends an event") == 2
    assert align.find_phrase(toks, "service sends") == 1           # starts inside a token
    assert align.find_phrase(toks, "KAFKA appends") == 5
    assert align.find_phrase(toks, "never said") is None
    toks2 = "first the cache then the cache again".split()
    assert align.find_phrase(toks2, "the cache") == 1
    assert align.find_phrase(toks2, "the cache", start_token=2) == 4   # later occurrence, order-aware


def test_find_phrase_works_on_aligned_token_dicts_like_the_pipeline_uses_it():
    toks = align.align_tokens("When OrderService sends an event, Kafka appends it.", [], 6.0)
    pos = align.find_phrase(toks, "sends an event")
    assert pos == 2 and toks[pos]["w"] == "sends" and toks[pos]["s"] > 0


def test_caption_phrases_and_srt(tmp_path):
    narration = "One two three four five six seven eight nine ten eleven. Tail end."
    toks = align.align_tokens(narration, [], 8.0)
    segs = align.caption_segments(toks, offset=10.0)
    assert segs[0]["startSec"] >= 10.0
    assert all(len(s["words"]) <= 11 for s in segs)
    assert all(a["endSec"] <= b["startSec"] + 1e-6 for a, b in zip(segs, segs[1:]))
    srt = tmp_path / "x.srt"
    align.write_srt(segs, str(srt))
    assert "00:00:10," in srt.read_text()
    assert align.srt_time(3725.5) == "01:02:05,500"


def test_chapter_marks_start_at_zero_and_need_three():
    project = {"durationSec": 100, "chapters": [{"id": "a", "title": "A"}, {"id": "b", "title": "B"}, {"id": "c", "title": "C"}],
               "scenes": [{"chapterId": "a", "startSec": 2.0}, {"chapterId": "b", "startSec": 40.0}, {"chapterId": "c", "startSec": 80.0}]}
    assert align.chapter_marks(project) == [(0.0, "A"), (40.0, "B"), (80.0, "C")]
    project["chapters"] = project["chapters"][:2]
    assert align.chapter_marks(project) == []


# ------------------------------------------------------------------ validation
def test_samples_are_valid():
    for name in ("kafka-example.json", "cache-aside.json"):
        errors, _ = validate.validate(load(name))
        assert errors == [], (name, errors)


def test_validator_reports_broken_references():
    p = load("kafka-example.json")
    step = p["scenes"][1]["steps"][0]
    step["nodeUpdates"]["ghost"] = {"status": "green"}
    step["edgeUpdates"]["e9"] = {"pulse": True}
    step["highlightLines"] = [99]
    p["scenes"][1]["edges"][0]["to"] = "nowhere"
    p["scenes"][0]["chapterId"] = "missing"
    errors, _ = validate.validate(p)
    text = "\n".join(errors)
    for needle in ("ghost", "e9", "outside the code", "nowhere", "chapterId 'missing'"):
        assert needle in text, needle


def test_validator_warns_about_unmatched_and_misordered_triggers():
    p = load("kafka-example.json")
    steps = p["scenes"][1]["steps"]
    steps[0]["trigger"] = "words that are never spoken"
    _, warnings = validate.validate(p)
    assert any("does not appear in the narration" in w for w in warnings)
    p = load("kafka-example.json")
    steps = p["scenes"][1]["steps"]
    steps[0]["trigger"], steps[1]["trigger"] = steps[1]["trigger"], steps[0]["trigger"]
    _, warnings = validate.validate(p)
    assert any("before the previous step" in w for w in warnings)


def test_matrix_cell_count_and_grid_collisions():
    p = load("kafka-example.json")
    p["scenes"][2]["matrixRows"][0]["cells"].pop()
    p["scenes"][1]["nodes"][1]["col"], p["scenes"][1]["nodes"][1]["row"] = 0, 0
    errors, _ = validate.validate(p)
    assert any("cells but there are" in e for e in errors)
    assert any("share the grid cell" in e for e in errors)


def test_unknown_layout_and_enums():
    p = load("kafka-example.json")
    p["scenes"][0]["layout"] = "bogus"
    p["scenes"][1]["nodes"][0]["icon"] = "rocket"
    errors, _ = validate.validate(p)
    assert any("unknown layout" in e for e in errors) and any("unknown icon" in e for e in errors)


# ------------------------------------------------------------------ new layouts
def test_cache_stampede_sample_is_valid_and_has_no_lint():
    errors, warnings = validate.validate(load("cache-stampede.json"))
    assert errors == [] and warnings == []


def test_assign_times_uses_triggers_then_spreads_evenly_and_never_goes_backwards():
    toks = align.align_tokens("Alpha beta gamma delta epsilon zeta eta theta iota kappa.", [], 10.0)
    items = [{"trigger": "gamma delta"}, {}, {"trigger": "not in the narration"}, {"trigger": "iota"}]
    warns = align.assign_times(items, toks)
    times = [i["atSec"] for i in items]
    assert times == sorted(times) and len(warns) == 1
    assert abs(times[0] - (toks[2]["s"] - align.LEAD)) < 0.02


def test_new_layout_validation_errors():
    p = load("cache-stampede.json")
    scenes = {s["id"]: s for s in p["scenes"]}
    scenes["sequence"]["messages"][0]["to"] = "ghost"
    scenes["pool"]["events"][0]["lane"] = "nope"
    scenes["cpu"]["xLabels"] = ["a", "b"]
    scenes["numbers"]["stats"][0]["status"] = "purple"
    scenes["latency"]["bars"][0]["value"] = "many"
    scenes["defenses"]["columns"] = scenes["defenses"]["columns"][:1]
    errors, _ = validate.validate(p)
    text = "\n".join(errors)
    for needle in ("ghost", "nope", "xLabels", "unknown status 'purple'", "numeric value", "2 or 3 columns"):
        assert needle in text, needle


def test_new_layout_trigger_warnings():
    p = load("cache-stampede.json")
    scenes = {s["id"]: s for s in p["scenes"]}
    scenes["checklist"]["points"][1]["trigger"] = "never spoken words"
    _, warnings = validate.validate(p)
    assert any("never spoken words" in w for w in warnings)


def test_screenshot_layout_validation():
    root = os.path.dirname(HERE)
    p = load("cache-stampede.json")
    assert validate.validate(p, root)[0] == []
    sc = next(s for s in p["scenes"] if s["id"] == "dashboard")
    sc["image"] = "images/missing.png"
    sc["callouts"][0]["w"] = 140
    sc["callouts"][1]["status"] = "purple"
    sc["frame"] = "phone"
    errors, _ = validate.validate(p, root)
    text = "\n".join(errors)
    for needle in ("not found", "needs w as a percent", "unknown status 'purple'", "frame must be"):
        assert needle in text, needle
