"""Map the ORIGINAL narration words onto speech timings, find trigger phrases, build captions / SRT.

Speech recognisers (Whisper) spell things differently from the script ("OrderService" -> "Order service",
"42" -> "forty two"), so we never match triggers against the transcript. Instead the script's own words are
aligned to the recogniser's words by character-level sequence matching, and triggers are looked up in the
script. Captions then show the script's spelling with the recogniser's timing.
"""
import difflib
import re

LEAD = 0.12
TAIL = 0.25


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _weights(tokens):
    return [max(0.5, len(norm(t))) for t in tokens]


def uniform_tokens(tokens, duration):
    """No timing information: spread tokens over the audio by character weight."""
    lead, tail = min(LEAD, duration * 0.05), min(TAIL, duration * 0.08)
    span = max(0.1, duration - lead - tail)
    w = _weights(tokens)
    total, t, out = sum(w), lead, []
    for tok, wi in zip(tokens, w):
        d = span * wi / total
        out.append({"w": tok, "s": round(t, 3), "e": round(t + d, 3)})
        t += d
    return out


def align_tokens(narration, words, duration):
    """words: [{"text","start","end"}] from the recogniser (may be empty)."""
    tokens = narration.split()
    if not tokens:
        return []
    if not words:
        return uniform_tokens(tokens, duration)

    a, a_tok = "", []
    for i, t in enumerate(tokens):
        n = norm(t)
        a += n
        a_tok += [i] * len(n)
    b, b_w = "", []
    for j, w in enumerate(words):
        n = norm(w["text"])
        b += n
        b_w += [j] * len(n)
    if not a or not b:
        return uniform_tokens(tokens, duration)

    first, last = {}, {}
    for blk in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(blk.size):
            ti, wj = a_tok[blk.a + k], b_w[blk.b + k]
            first.setdefault(ti, wj)
            last[ti] = max(last.get(ti, wj), wj)

    n = len(tokens)
    s, e = [None] * n, [None] * n
    for ti, wj in first.items():
        s[ti], e[ti] = words[wj]["start"], words[last[ti]]["end"]

    weights = _weights(tokens)
    i = 0
    while i < n:                                   # interpolate runs of unmatched tokens
        if s[i] is not None:
            i += 1
            continue
        j = i
        while j < n and s[j] is None:
            j += 1
        t0 = e[i - 1] if i > 0 else words[0]["start"]
        t1 = s[j] if j < n else max(t0, min(duration, words[-1]["end"]))
        total, t = sum(weights[i:j]), t0
        for k in range(i, j):
            d = (t1 - t0) * weights[k] / total
            s[k], e[k] = t, t + d
            t += d
        i = j

    out, prev_end = [], 0.0
    for tok, st, en in zip(tokens, s, e):
        st = max(st, prev_end - 0.05)              # keep monotonic, tolerate tiny overlaps
        en = max(en, st)
        out.append({"w": tok, "s": round(st, 3), "e": round(min(en, duration), 3)})
        prev_end = en
    return out


def find_phrase(tokens, phrase, start_token=0):
    """Index of the first token of `phrase` in `tokens` (script words), or None. Spelling and punctuation
    are ignored, and the phrase may start or end inside a token ("service sends" matches "OrderService sends")."""
    want = norm(phrase)
    if not want:
        return None
    text, owner = "", []
    for i, t in enumerate(tokens):
        n = norm(t["w"] if isinstance(t, dict) else t)      # accepts script words or aligned token dicts
        text += n
        owner += [i] * len(n)
    from_char = next((c for c, o in enumerate(owner) if o >= start_token), len(text))
    pos = text.find(want, from_char)
    if pos < 0:
        pos = text.find(want)
        if pos < 0:
            return None
    return owner[pos]


SENTENCE_END = re.compile(r"[.!?]$")


def phrases(tokens, max_words=9, min_comma_words=5):
    """Split timed tokens into caption phrases (sentence ends, commas after a few words, max length)."""
    out, cur = [], []
    for tok in tokens:
        cur.append(tok)
        w = tok["w"]
        if SENTENCE_END.search(w) or len(cur) >= max_words or (w.endswith(",") and len(cur) >= min_comma_words):
            out.append(cur)
            cur = []
    if cur:
        if out and len(cur) <= 2 and len(out[-1]) + len(cur) <= max_words + 2:
            out[-1].extend(cur)                    # no dangling 1-2 word fragments
        else:
            out.append(cur)
    return out


def caption_segments(tokens, offset):
    segs = []
    for ph in phrases(tokens):
        segs.append({
            "startSec": round(offset + ph[0]["s"], 2),
            "endSec": round(offset + ph[-1]["e"] + 0.15, 2),
            "words": [{"text": t["w"], "start": round(offset + t["s"], 2), "end": round(offset + t["e"], 2)} for t in ph],
        })
    for i in range(len(segs) - 1):                 # never overlap the next phrase
        segs[i]["endSec"] = min(segs[i]["endSec"], segs[i + 1]["startSec"])
    return segs


def srt_time(sec):
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(segments, path):
    with open(path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(segments, start=1):
            text = " ".join(w["text"] for w in seg["words"])
            f.write(f"{i}\n{srt_time(seg['startSec'])} --> {srt_time(max(seg['endSec'], seg['startSec'] + 0.3))}\n{text}\n\n")


def chapter_marks(project):
    """[(seconds, title)] from the first scene of each chapter; YouTube needs 0:00, >=3 chapters, >=10 s each."""
    starts = {}
    for sc in project["scenes"]:
        starts.setdefault(sc["chapterId"], sc.get("startSec", 0.0))
    marks = [(starts[c["id"]], c["title"]) for c in project["chapters"] if c["id"] in starts]
    if not marks:
        return []
    marks[0] = (0.0, marks[0][1])
    total = project.get("durationSec", 0)
    kept = []
    for i, (t, title) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else total
        if end - t < 10 and kept:
            continue
        kept.append((t, title))
    return kept if len(kept) >= 3 else []


def fmt_time(sec):
    sec = int(sec)
    h, rem = divmod(sec, 3600)
    m, s = divmod(rem, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def assign_times(items, tokens, lo=0.08, hi=0.92, key="trigger", label=""):
    """Give every item (a dict) an `atSec`: the moment its trigger phrase is spoken, or, without a trigger,
    an even share of the narration (by word position). Times never go backwards. Returns warnings."""
    warns, prev_tok, prev_at, n = [], 0, 0.0, len(items)
    for i, it in enumerate(items):
        if "atSec" in it:
            prev_at = max(prev_at, it["atSec"])
            continue
        pos = None
        if it.get(key):
            pos = find_phrase(tokens, it[key], prev_tok)
            if pos is None:
                warns.append(f"{label}item {i + 1}: trigger '{it[key]}' not found, spaced evenly")
        if pos is None:
            frac = lo + (hi - lo) * (i + 0.3) / max(1, n)
            pos = min(len(tokens) - 1, int(frac * len(tokens)))
        else:
            prev_tok = pos
        it["atSec"] = round(max(prev_at, tokens[pos]["s"] - LEAD), 2)
        prev_at = it["atSec"]
    return warns


def to_items(raw):
    """['text', {'text':..}] -> [{'text':..}] so every point / bullet can carry a trigger and atSec."""
    return [x if isinstance(x, dict) else {"text": x} for x in raw]
