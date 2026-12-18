"""Word timing alignment, SRT captions and YouTube chapters."""
import re

SENTENCE_END = re.compile(r"[.!?]$")


def _weight(token):
    return len(re.sub(r"[^A-Za-z0-9]", "", token))


def align_tokens(narration, words, duration):
    """Map the ORIGINAL narration tokens onto TTS word-boundary timings.

    `words` is a list of {"text","start","end"} from the TTS engine (may be empty). The two
    tokenisations rarely match 1:1 ("p99," vs "p99", "end-to-end"), so tokens are placed by their
    cumulative alphanumeric character position, interpolated across the engine's word spans.
    """
    tokens = narration.split()
    if not tokens:
        return []
    if not words:
        lead, tail = min(0.15, duration * 0.05), min(0.25, duration * 0.08)
        words = [{"text": "x" * max(1, sum(_weight(t) for t in tokens)), "start": lead, "end": max(lead + 0.1, duration - tail)}]
    marks, cum = [], 0
    for w in words:
        n = max(1, _weight(w["text"]))
        marks.append((cum, cum + n, w["start"], w["end"]))
        cum += n
    total = cum
    tok_total = sum(_weight(t) for t in tokens) or 1
    scale = total / tok_total

    def at(pos, want_start):
        for c0, c1, t0, t1 in marks:
            hit = (c0 <= pos < c1) if want_start else (c0 < pos <= c1)
            if hit:
                return t0 + (pos - c0) / (c1 - c0) * (t1 - t0)
        return marks[-1][3] if not want_start else marks[0][2]

    out, p = [], 0.0
    for tok in tokens:
        w = _weight(tok) * scale
        s, e = at(p, True), at(p + w, False)
        if e < s:
            e = s
        out.append({"w": tok, "s": round(s, 3), "e": round(min(e, duration), 3)})
        p += w
    return out


def format_srt_time(seconds):
    ms_total = int(round(seconds * 1000))
    h, rem = divmod(ms_total, 3600000)
    m, rem = divmod(rem, 60000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def caption_cues(tokens, offset, max_chars=58, max_seconds=5.0):
    """Group timed tokens into subtitle lines: break on sentences, commas (when long), length or time."""
    cues, cur = [], []

    def flush():
        if cur:
            cues.append([offset + cur[0]["s"], offset + cur[-1]["e"], " ".join(t["w"] for t in cur)])
            cur.clear()

    for tok in tokens:
        if cur:
            text_len = len(" ".join(t["w"] for t in cur)) + 1 + len(tok["w"])
            if text_len > max_chars or (tok["e"] - cur[0]["s"]) > max_seconds:
                flush()
        cur.append(tok)
        text = " ".join(t["w"] for t in cur)
        if SENTENCE_END.search(tok["w"]) or (tok["w"].endswith(",") and len(text) > 26):
            flush()
    flush()
    # avoid dangling fragments such as 'on the stack.' alone on a line
    merged = []
    for cue in cues:
        if merged and len(cue[2].split()) <= 3 and not SENTENCE_END.search(merged[-1][2]) \
                and len(merged[-1][2]) + 1 + len(cue[2]) <= max_chars + 8:
            merged[-1][1] = cue[1]
            merged[-1][2] += " " + cue[2]
        else:
            merged.append(cue)
    cues = merged
    for i in range(len(cues) - 1):          # never overlap the next line
        cues[i][1] = min(cues[i][1] + 0.12, cues[i + 1][0])
    return cues


def write_srt(cues, path):
    with open(path, "w", encoding="utf-8") as f:
        for i, (s, e, text) in enumerate(cues, start=1):
            f.write(f"{i}\n{format_srt_time(s)} --> {format_srt_time(max(e, s + 0.3))}\n{text}\n\n")


def fmt_chapter_time(seconds):
    seconds = int(seconds)
    h, rem = divmod(seconds, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def chapters(scenes, starts, total, min_len=10):
    """YouTube chapters from scenes that have a "chapter" field. Always starts at 0:00."""
    marks = [(starts[i], s["chapter"]) for i, s in enumerate(scenes) if s.get("chapter")]
    if not marks:
        return []
    if marks[0][0] > 0.01:
        marks.insert(0, (0.0, "Intro"))
    marks[0] = (0.0, marks[0][1])
    merged = []
    for i, (t, title) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else total
        if end - t < min_len and merged:   # YouTube ignores chapters under 10s: fold into previous
            continue
        merged.append((t, title))
    return merged if len(merged) >= 3 else []
