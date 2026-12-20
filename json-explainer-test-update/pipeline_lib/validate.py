"""Validate a topic JSON before spending minutes on TTS and rendering.

validate(project) -> (errors, warnings). Errors would crash or silently break the render; warnings are
quality lint (unmatched triggers, text that will not fit, narration length, estimated video length).
"""
import os
import re

from pipeline_lib.align import find_phrase, norm

LAYOUTS = {"chapter", "split", "diagram", "matrix", "title", "stats", "sequence", "chart", "bullets", "comparison", "timeline", "outro", "screenshot"}
COLORS = {"default", "green", "yellow", "red", "blue"}
ICONS = {"globe", "server", "db", "queue", "cloud", "lock", "code", "shield"}
ROW_STATES = {"pending", "committed", "rolledback", "info"}
TONES = {"allows", "prevents", "neutral", "warn"}
WORDS_PER_SECOND = 2.6


def _tokens(text):
    return str(text).split()


def _items(raw):
    return [x if isinstance(x, dict) else {"text": x} for x in raw or []]


def _check_triggers(tag, items, narration, W):
    toks, last = _tokens(narration), 0
    for i, it in enumerate(items, start=1):
        trig = it.get("trigger")
        if not trig or "atSec" in it:
            continue
        pos = find_phrase(toks, trig, last)
        if pos is None:
            W(f"{tag} item {i}: trigger '{trig}' does not appear in the narration; it will be spaced evenly")
        else:
            if pos < last:
                W(f"{tag} item {i}: trigger '{trig}' comes before the previous item's trigger")
            last = max(last, pos)


def _validate_extra_layouts(sc, layout, tag, E, W, root=None):
    narration = sc.get("narration", "") if isinstance(sc.get("narration", ""), str) else ""
    status_ok = lambda v: v is None or v in COLORS  # noqa: E731

    def check_status(items, what):
        for it in items:
            if not status_ok(it.get("status")):
                E(f"{tag}: {what} '{it.get('label') or it.get('text') or it.get('value')}' unknown status '{it.get('status')}'")

    if sc.get("footer") and len(sc["footer"]) > 70:
        W(f"{tag}: footer is longer than 70 chars")
    if layout == "title":
        if not sc.get("title"):
            E(f"{tag}: title layout needs title")
        if len(sc.get("tags") or []) > 5:
            W(f"{tag}: more than 5 tags")
        for ic in sc.get("icons") or []:
            if ic not in ICONS:
                E(f"{tag}: unknown icon '{ic}' (valid: {', '.join(sorted(ICONS))})")
    elif layout == "stats":
        stats = sc.get("stats") or []
        if not 1 <= len(stats) <= 4:
            E(f"{tag}: stats needs 1 to 4 cards")
        for st in stats:
            if not st.get("value"):
                E(f"{tag}: every stat needs a value")
        check_status(stats, "stat")
        _check_triggers(tag, stats, narration, W)
    elif layout == "sequence":
        actors, msgs = sc.get("actors") or [], sc.get("messages") or []
        ids = {a.get("id") for a in actors}
        if not 2 <= len(actors) <= 5:
            E(f"{tag}: sequence needs 2 to 5 actors")
        if not msgs:
            E(f"{tag}: sequence needs messages")
        if len(msgs) > 7:
            W(f"{tag}: more than 7 messages; text gets small")
        for m in msgs:
            for end in ("from", "to"):
                if m.get(end) not in ids:
                    E(f"{tag}: message {end} '{m.get(end)}' is not an actor id {sorted(i for i in ids if i)}")
            if len(m.get("label", "")) > 26:
                W(f"{tag}: message label '{m['label']}' is longer than 26 chars")
        check_status(msgs, "message")
        _check_triggers(tag, msgs, narration, W)
    elif layout == "chart":
        mode = sc.get("mode", "bar")
        if mode not in ("bar", "line"):
            E(f"{tag}: chart mode must be 'bar' or 'line'")
        if mode == "bar" and not sc.get("bars"):
            E(f"{tag}: bar chart needs bars [{{label, value}}]")
        if mode == "line" and not sc.get("series"):
            E(f"{tag}: line chart needs series [{{name, values}}]")
        for b in sc.get("bars") or []:
            if not isinstance(b.get("value"), (int, float)):
                E(f"{tag}: bar '{b.get('label')}' needs a numeric value")
        for se in sc.get("series") or []:
            vals = se.get("values") or []
            if len(vals) < 2 or not all(isinstance(v, (int, float)) for v in vals):
                E(f"{tag}: series '{se.get('name')}' needs 2+ numeric values")
            if sc.get("xLabels") and len(sc["xLabels"]) != len(vals):
                E(f"{tag}: series '{se.get('name')}' has {len(vals)} values but xLabels has {len(sc['xLabels'])}")
        check_status(sc.get("bars") or [], "bar")
        check_status(sc.get("series") or [], "series")
        _check_triggers(tag, (sc.get("bars") or []) + (sc.get("series") or []), narration, W)
    elif layout == "bullets":
        pts = _items(sc.get("points"))
        if not pts:
            E(f"{tag}: bullets needs points")
        if len(pts) > 5:
            W(f"{tag}: more than 5 points")
        for p in pts:
            if len(p.get("text", "")) > 70:
                W(f"{tag}: point '{p['text'][:30]}...' is longer than 70 chars")
        _check_triggers(tag, pts, narration, W)
    elif layout == "comparison":
        cols = sc.get("columns") or []
        if not 2 <= len(cols) <= 3:
            E(f"{tag}: comparison needs 2 or 3 columns")
        check_status(cols, "column")
        for c in cols:
            if not c.get("heading"):
                E(f"{tag}: every column needs a heading")
            if not c.get("items"):
                E(f"{tag}: column '{c.get('heading')}' needs items")
    elif layout == "screenshot":
        img = sc.get("image")
        if not img:
            E(f"{tag}: screenshot layout needs image (a file under public/, e.g. images/dashboard.png)")
        elif root and not re.match(r"https?://", img) and not os.path.exists(os.path.join(root, "public", img)):
            E(f"{tag}: image file public/{img} not found")
        if sc.get("frame", "browser") not in ("browser", "window", "none"):
            E(f"{tag}: frame must be browser, window or none")
        calls = sc.get("callouts") or []
        for i, c in enumerate(calls, start=1):
            if c.get("reset"):
                continue
            for k in ("x", "y", "w", "h"):
                if not isinstance(c.get(k), (int, float)) or not 0 <= c[k] <= 100:
                    E(f"{tag}: callout {i} needs {k} as a percent 0-100 of the image")
            if all(isinstance(c.get(k), (int, float)) for k in ("x", "y", "w", "h")):
                if c["x"] + c["w"] > 100.5 or c["y"] + c["h"] > 100.5:
                    W(f"{tag}: callout {i} extends past the edge of the image")
            if len(c.get("label", "")) > 32:
                W(f"{tag}: callout {i} label is longer than 32 chars")
        check_status(calls, "callout")
        _check_triggers(tag, calls, narration, W)
    elif layout == "timeline":
        lanes, events = sc.get("lanes") or [], sc.get("events") or []
        lane_ids = {l.get("id") for l in lanes}
        if not lanes:
            E(f"{tag}: timeline needs lanes")
        for ev in events:
            if ev.get("lane") not in lane_ids:
                E(f"{tag}: event '{ev.get('label')}' lane '{ev.get('lane')}' is not a lane id {sorted(i for i in lane_ids if i)}")
            if ev.get("start", 0) + ev.get("width", 0.25) > 0.98:
                W(f"{tag}: event '{ev.get('label')}' start + width exceeds 0.98")
        check_status(events, "event")
        _check_triggers(tag, events, narration, W)


def validate(project, root=None):
    errors, warnings = [], []
    E, W = errors.append, warnings.append

    if not isinstance(project, dict):
        return ["the file must contain a JSON object"], []
    if not isinstance(project.get("topic"), str) or not project["topic"].strip():
        E("topic: required string")
    if project.get("theme", "dark") not in ("dark", "light"):
        E("theme must be 'dark' or 'light'")
    if not isinstance(project.get("showCaptions", False), bool):
        E("showCaptions must be true or false")
    if not 0.5 <= project.get("kokoroSpeed", 1.0) <= 1.6:
        E("kokoroSpeed must be between 0.5 and 1.6")
    if not 0 <= project.get("kokoroPause", 0.28) <= 1.0:
        E("kokoroPause must be between 0 and 1 second")
    if project.get("tts", "auto") not in ("auto", "kokoro", "edge", "none", "recorded"):
        E("tts must be one of auto, kokoro, edge, none, recorded")
    if isinstance(project.get("voiceDenoise", 12), bool) or not 0 <= project.get("voiceDenoise", 12) <= 30:
        E("voiceDenoise must be a number between 0 (off) and 30 (dB of noise reduction; 10-15 sounds natural)")
    for key in ("voiceTrim", "voiceNormalize"):
        if not isinstance(project.get(key, True), bool):
            E(f"{key} must be true or false")
    chapters = project.get("chapters")
    chapter_ids = set()
    if not isinstance(chapters, list) or not chapters:
        E("chapters: needs at least one {id, title}")
        chapters = []
    for i, c in enumerate(chapters):
        if not isinstance(c, dict) or not c.get("id") or not c.get("title"):
            E(f"chapters[{i}]: needs id and title")
        else:
            chapter_ids.add(c["id"])
    scenes = project.get("scenes")
    if not isinstance(scenes, list) or not scenes:
        E("scenes: needs at least one scene")
        return errors, warnings

    seen_ids, used_chapters, total_words = set(), set(), 0
    for si, sc in enumerate(scenes, start=1):
        sid = sc.get("id", f"#{si}") if isinstance(sc, dict) else f"#{si}"
        tag = f"scene {si} '{sid}'"
        if not isinstance(sc, dict):
            E(f"scene {si}: must be an object")
            continue
        if "audio" in sc and not (isinstance(sc["audio"], str) and sc["audio"].strip()):
            E(f"{tag}: audio must be a file path string")
        if not sc.get("id"):
            E(f"{tag}: missing id")
        elif sc["id"] in seen_ids:
            E(f"{tag}: duplicate scene id")
        seen_ids.add(sc.get("id"))
        if sc.get("chapterId") not in chapter_ids:
            E(f"{tag}: chapterId '{sc.get('chapterId')}' is not in chapters {sorted(chapter_ids)}")
        else:
            used_chapters.add(sc["chapterId"])
        layout = sc.get("layout")
        if layout not in LAYOUTS:
            E(f"{tag}: unknown layout '{layout}' (valid: {', '.join(sorted(LAYOUTS))})")
            continue
        narration = sc.get("narration", "")
        if not isinstance(narration, str):
            E(f"{tag}: narration must be a string")
            narration = ""
        words = len(_tokens(narration))
        total_words += words
        if not words:
            W(f"{tag}: no narration, it will be a silent 3 second scene")
        elif layout != "chapter" and words < 12:
            W(f"{tag}: narration is only {words} words")
        elif words > 95:
            W(f"{tag}: narration is {words} words (about {words / WORDS_PER_SECOND:.0f}s); split it so visuals keep changing")
        if re.search(r"[^\x20-\x7E]|[*_#`<>{}\[\]|\\^~]", narration):
            W(f"{tag}: narration has symbols/emoji/non-ASCII that TTS may mispronounce")

        nodes = sc.get("nodes") or []
        edges = sc.get("edges") or []
        groups = sc.get("groups") or []
        node_ids, edge_ids, group_ids = set(), set(), set()

        if layout == "chapter" and not sc.get("chapterTitle"):
            E(f"{tag}: chapter layout needs chapterTitle")
        if layout == "split" and not sc.get("initialCode"):
            E(f"{tag}: split layout needs initialCode (list of lines)")
        if layout == "diagram" and not nodes:
            E(f"{tag}: diagram layout needs nodes")
        if layout == "matrix":
            cols, rows = sc.get("matrixColumns") or [], sc.get("matrixRows") or []
            if not cols or not rows:
                E(f"{tag}: matrix layout needs matrixColumns and matrixRows")
            for ri, r in enumerate(rows):
                cells = r.get("cells", [])
                if len(cells) != len(cols):
                    E(f"{tag}: matrixRows[{ri}] '{r.get('label')}' has {len(cells)} cells but there are {len(cols)} columns")
                for c in cells:
                    if c.get("tone") not in (None, *TONES):
                        E(f"{tag}: matrixRows[{ri}] unknown tone '{c.get('tone')}' (valid: {', '.join(sorted(TONES))})")

        _validate_extra_layouts(sc, layout, tag, E, W, root)

        for n in nodes:
            nid = n.get("id")
            if not nid:
                E(f"{tag}: node without id")
                continue
            if nid in node_ids:
                E(f"{tag}: duplicate node id '{nid}'")
            node_ids.add(nid)
            if not n.get("title"):
                E(f"{tag}: node '{nid}' needs a title")
            for key in ("col", "row"):
                if not isinstance(n.get(key), int) or n[key] < 0:
                    E(f"{tag}: node '{nid}' needs integer {key} >= 0")
            if n.get("status", "default") not in COLORS:
                E(f"{tag}: node '{nid}' unknown status '{n.get('status')}'")
            if n.get("icon") not in (None, *ICONS):
                E(f"{tag}: node '{nid}' unknown icon '{n.get('icon')}' (valid: {', '.join(sorted(ICONS))})")
            if len(n.get("title", "")) > 22:
                W(f"{tag}: node title '{n['title']}' is longer than 22 chars and may wrap")
        if len(nodes) > 6:
            W(f"{tag}: {len(nodes)} nodes; more than 6 gets crowded")
        spots = {}
        for n in nodes:
            spots.setdefault((n.get("col"), n.get("row")), []).append(n.get("id"))
        for spot, ids in spots.items():
            if len(ids) > 1:
                E(f"{tag}: nodes {ids} share the grid cell col={spot[0]} row={spot[1]}")

        for e in edges:
            eid = e.get("id")
            if not eid:
                E(f"{tag}: edge without id")
                continue
            if eid in edge_ids:
                E(f"{tag}: duplicate edge id '{eid}'")
            edge_ids.add(eid)
            for end in ("from", "to"):
                if e.get(end) not in node_ids:
                    E(f"{tag}: edge '{eid}' {end} '{e.get(end)}' is not a node id {sorted(node_ids)}")
            if len(e.get("label", "")) > 16:
                W(f"{tag}: edge label '{e['label']}' is longer than 16 chars")
        for g in groups:
            group_ids.add(g.get("id"))
            for nid in g.get("nodeIds", []):
                if nid not in node_ids:
                    E(f"{tag}: group '{g.get('id')}' references unknown node '{nid}'")

        code = list(sc.get("initialCode") or [])
        if layout == "split":
            if len(code) > 9:
                W(f"{tag}: {len(code)} code lines; more than 9 gets small")
            if any(len(l) > 52 for l in code):
                W(f"{tag}: a code line is longer than 52 chars")

        tokens, last_tok = _tokens(narration), 0
        for ti, st in enumerate(sc.get("steps") or [], start=1):
            stag = f"{tag} step {ti}"
            if "atSec" not in st:
                trig = st.get("trigger", "")
                if not trig:
                    W(f"{stag}: no trigger, it will be spaced evenly (add a phrase from the narration)")
                else:
                    pos = find_phrase(tokens, trig, last_tok)
                    if pos is None:
                        W(f"{stag}: trigger '{trig}' does not appear in the narration; it will be spaced evenly")
                    else:
                        if pos < last_tok:
                            W(f"{stag}: trigger '{trig}' comes before the previous step's trigger in the narration")
                        last_tok = max(last_tok, pos)
            if st.get("code"):
                code = list(st["code"])
            for ln in st.get("highlightLines", []) or []:
                if not isinstance(ln, int) or not 1 <= ln <= len(code):
                    E(f"{stag}: highlightLines {ln} is outside the code (1..{len(code)})")
            if st.get("highlightColor", "green") not in COLORS:
                E(f"{stag}: unknown highlightColor '{st.get('highlightColor')}'")
            for nid, upd in (st.get("nodeUpdates") or {}).items():
                if nid not in node_ids:
                    E(f"{stag}: nodeUpdates references unknown node '{nid}'")
                if upd.get("status", "default") not in COLORS:
                    E(f"{stag}: nodeUpdates '{nid}' unknown status '{upd.get('status')}'")
                for r in upd.get("rows", []) or []:
                    if r.get("state") not in ROW_STATES:
                        E(f"{stag}: nodeUpdates '{nid}' row state '{r.get('state')}' (valid: {', '.join(sorted(ROW_STATES))})")
            for eid, upd in (st.get("edgeUpdates") or {}).items():
                if eid not in edge_ids:
                    E(f"{stag}: edgeUpdates references unknown edge '{eid}'")
                if upd.get("status", "default") not in COLORS:
                    E(f"{stag}: edgeUpdates '{eid}' unknown status '{upd.get('status')}'")
            for gid in (st.get("groupUpdates") or {}):
                if gid not in group_ids:
                    E(f"{stag}: groupUpdates references unknown group '{gid}'")

    for c in chapters:
        if isinstance(c, dict) and c.get("id") and c["id"] not in used_chapters:
            W(f"chapter '{c['id']}' has no scenes")

    lo, hi = project.get("targetMinutes", [0, 99])
    est = total_words / WORDS_PER_SECOND + 0.4 * len(scenes)
    if est < lo * 60 * 0.9 or est > hi * 60 * 1.1:
        W(f"estimated length {est / 60:.1f} min is outside the {lo}-{hi} min target")
    return errors, warnings


def estimated_seconds(project):
    words = sum(len(_tokens(s.get("narration", ""))) for s in project.get("scenes", []))
    return words / WORDS_PER_SECOND + 0.4 * len(project.get("scenes", []))


__all__ = ["validate", "estimated_seconds", "norm"]
