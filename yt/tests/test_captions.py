from vidlib import captions


def test_align_tokens_is_monotonic_and_bounded():
    words = [{"text": t, "start": 0.2 + i * 0.3, "end": 0.2 + i * 0.3 + 0.25} for i, t in enumerate(
        "hello world this is p99 latency".split())]
    toks = captions.align_tokens("Hello, world! This is p99 latency.", words, 2.2)
    assert [t["w"] for t in toks] == ["Hello,", "world!", "This", "is", "p99", "latency."]
    starts = [t["s"] for t in toks]
    assert starts == sorted(starts)
    assert all(0 <= t["s"] <= t["e"] <= 2.2 for t in toks)
    assert toks[0]["s"] < 0.35 and toks[-1]["e"] > 1.5


def test_align_tokens_handles_mismatched_tokenisation():
    # engine splits "end-to-end" into three words, narration has one token
    words = [{"text": t, "start": i * 0.3, "end": i * 0.3 + 0.25} for i, t in enumerate(["an", "end", "to", "end", "flow"])]
    toks = captions.align_tokens("an end-to-end flow", words, 1.6)
    assert len(toks) == 3 and toks[1]["e"] > toks[1]["s"]


def test_align_tokens_without_engine_words_spreads_evenly():
    toks = captions.align_tokens("one two three four", [], 4.0)
    assert toks[0]["s"] < 0.5 and toks[-1]["e"] > 3.0


def test_caption_cues_break_on_sentences_and_do_not_overlap():
    narr = "First sentence is here. Second one follows, and it is a bit longer than the first one was."
    words = narr.split()
    toks = [{"w": w, "s": i * 0.4, "e": i * 0.4 + 0.35} for i, w in enumerate(words)]
    cues = captions.caption_cues(toks, offset=10.0)
    assert cues[0][2] == "First sentence is here."
    assert cues[0][0] == 10.0
    for a, b in zip(cues, cues[1:]):
        assert a[1] <= b[0] + 1e-6
    assert all(len(c[2]) <= 70 for c in cues)


def test_no_dangling_fragment():
    toks = [{"w": w, "s": i * 0.3, "e": i * 0.3 + 0.25} for i, w in enumerate(
        "When a method runs, its local variables live on the stack.".split())]
    cues = captions.caption_cues(toks, 0)
    assert len(cues) == 1 and cues[0][2].endswith("on the stack.")

    # with a tight limit a short tail must not be left alone on a line
    toks2 = [{"w": w, "s": i * 0.3, "e": i * 0.3 + 0.25} for i, w in enumerate("alpha beta gamma delta epsilon eta".split())]
    tight = captions.caption_cues(toks2, 0, max_chars=30)
    assert all(len(c[2].split()) >= 3 for c in tight)


def test_srt_time_format():
    assert captions.format_srt_time(3725.5) == "01:02:05,500"
    assert captions.format_srt_time(0.0) == "00:00:00,000"
    assert captions.format_srt_time(59.9996) == "00:01:00,000"


def test_chapters():
    scenes = [{"chapter": "Hook"}, {}, {"chapter": "A"}, {"chapter": "Tiny"}, {"chapter": "B"}, {}]
    starts = [0, 20, 40, 100, 105, 150]
    out = captions.chapters(scenes, starts, 200)
    assert out[0] == (0.0, "Hook")
    assert [t for t, _ in out] == [0.0, 40, 105]          # "Tiny" (5s) folded into the previous chapter
    assert captions.fmt_chapter_time(3725) == "1:02:05"
    assert captions.fmt_chapter_time(65) == "1:05"


def test_chapters_forced_intro_and_minimum_three():
    assert captions.chapters([{}, {"chapter": "A"}, {"chapter": "B"}], [0, 30, 60], 90)[0] == (0.0, "Intro")
    assert captions.chapters([{"chapter": "A"}, {"chapter": "B"}], [0, 60], 120) == []
