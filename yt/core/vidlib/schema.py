"""Validation for project JSON files.

`validate_project(raw)` returns (errors, warnings, info). Errors would crash or silently break a
render (unknown ids, bad enums, missing fields). Warnings are quality lint (overlap risks,
text that is too long, narration that TTS will stumble on, video length outside the target).
"""
import re
from typing import Annotated, Literal, Optional, Union

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from vidlib.theme import COLOR_NAMES

Color = Literal[COLOR_NAMES]  # type: ignore[valid-type]
Icon = Literal["", "db", "server", "client", "queue", "cache", "cloud", "user"]
WORDS_PER_SECOND = 2.55   # Edge neural voices at +0% (about 155 wpm)


class Base(BaseModel):
    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class Node(Base):
    id: str
    label: str
    sublabel: str = ""
    color: Color = "blue"
    x: float = 0.0
    y: float = 0.0
    tag: str = ""
    icon: Icon = ""
    cue: Optional[str] = None


class Edge(Base):
    from_: str = Field(alias="from")
    to: str
    label: str = ""
    color: Color = "green"
    curve: float = 0.0
    animate_packet: bool = True
    step: Optional[int] = None
    cue: Optional[str] = None


class Stage(Base):
    id: str
    label: str
    sublabel: str = ""
    color: Color = "blue"
    icon: Icon = ""
    cue: Optional[str] = None


class ZoneNode(Base):
    id: str
    label: str
    sublabel: str = ""
    color: Color = "blue"
    tag: str = ""
    icon: Icon = ""


class Zone(Base):
    id: str
    label: str
    color: Color = "blue"
    nodes: list[ZoneNode] = Field(min_length=1)


class StackItem(Base):
    id: str
    addr: str = "0x7FF0"
    name: str
    value: str = ""
    color: Color = "blue"


class HeapItem(Base):
    id: str
    addr: str = "0x10A4"
    label: str
    sublabel: str = ""
    color: Color = "green"


class Pointer(Base):
    from_: str = Field(alias="from")
    to: str
    curve: float = -0.15
    cue: Optional[str] = None


class Action(Base):
    op: Literal["highlight", "pop_stack", "gc_sweep"]
    target: str
    cue: Optional[str] = None


class LevelNode(Base):
    id: str
    label: str
    sublabel: str = ""
    color: Color = "blue"


class Lane(Base):
    id: str
    label: str


class Event(Base):
    lane: str
    label: str
    start: float = 0.1
    width: float = 0.25
    color: Color = "green"
    cue: Optional[str] = None


class Column(Base):
    heading: str
    color: Color = "blue"
    items: list[str] = Field(min_length=1)


class Point(Base):
    text: str
    cue: Optional[str] = None


class Highlight(Base):
    lines: list[int] = Field(min_length=1)
    cue: Optional[str] = None


class Stat(Base):
    value: str
    label: str = ""
    before: Optional[str] = None
    delta: Optional[str] = None
    delta_good: bool = False
    color: Color = "blue"
    cue: Optional[str] = None


class Bar(Base):
    label: str
    value: float
    color: Color = "blue"
    cue: Optional[str] = None


class Series(Base):
    name: str
    values: list[float] = Field(min_length=2)
    color: Color = "blue"
    cue: Optional[str] = None


class Actor(Base):
    id: str
    label: str
    color: Color = "blue"
    icon: Icon = ""


class Message(Base):
    from_: str = Field(alias="from")
    to: str
    label: str = ""
    color: Color = "blue"
    dashed: bool = False
    cue: Optional[str] = None


class SceneBase(Base):
    title: str
    narration: str = Field(min_length=10)
    footer: str = ""
    footer_cue: Optional[str] = None
    chapter: Optional[str] = None


def _check_refs(kind, refs, valid):
    bad = [r for r in refs if r not in valid]
    if bad:
        raise ValueError(f"{kind} references unknown id(s) {bad}; defined ids: {sorted(valid)}")


class TitleScene(SceneBase):
    layout: Literal["title"]
    subtitle: str = ""
    tags: list[str] = []
    icons: list[Icon] = ["server", "db", "cache"]


class ArchitectureScene(SceneBase):
    layout: Literal["architecture", "whiteboard"]
    camera_zoom: bool = True
    nodes: list[Node] = Field(min_length=1)
    edges: list[Edge] = []

    @model_validator(mode="after")
    def _refs(self):
        ids = {n.id for n in self.nodes}
        if len(ids) != len(self.nodes):
            raise ValueError("duplicate node ids")
        _check_refs("edge", [e.from_ for e in self.edges] + [e.to for e in self.edges], ids)
        return self


class PipelineScene(SceneBase):
    layout: Literal["pipeline"]
    stages: list[Stage] = Field(min_length=2)
    round_trip: bool = True
    return_cue: Optional[str] = None


class CloudVpcScene(SceneBase):
    layout: Literal["cloud_vpc"]
    zones: list[Zone] = Field(min_length=1)
    edges: list[Edge] = []

    @model_validator(mode="after")
    def _refs(self):
        ids = {n.id for z in self.zones for n in z.nodes}
        _check_refs("edge", [e.from_ for e in self.edges] + [e.to for e in self.edges], ids)
        return self


class MemoryScene(SceneBase):
    layout: Literal["memory"]
    stack: list[StackItem] = []
    heap: list[HeapItem] = []
    pointers: list[Pointer] = []
    actions: list[Action] = []

    @model_validator(mode="after")
    def _refs(self):
        s, h = {i.id for i in self.stack}, {i.id for i in self.heap}
        _check_refs("pointer.from", [p.from_ for p in self.pointers], s)
        _check_refs("pointer.to", [p.to for p in self.pointers], h)
        _check_refs("action.target", [a.target for a in self.actions], s | h)
        return self


class DatastoreScene(SceneBase):
    layout: Literal["datastore"]
    mode: Literal["btree", "log"] = "btree"
    levels: Optional[list[list[LevelNode]]] = None
    highlight_path: Optional[list[str]] = None
    offsets: Optional[list[str]] = None

    @model_validator(mode="after")
    def _refs(self):
        if self.levels and self.highlight_path:
            _check_refs("highlight_path", self.highlight_path, {n.id for lvl in self.levels for n in lvl})
        return self


class TimelineScene(SceneBase):
    layout: Literal["timeline"]
    lanes: list[Lane] = Field(min_length=1)
    events: list[Event] = []

    @model_validator(mode="after")
    def _refs(self):
        _check_refs("event.lane", [e.lane for e in self.events], {l.id for l in self.lanes})
        return self


class ComparisonScene(SceneBase):
    layout: Literal["comparison"]
    columns: list[Column] = Field(min_length=2, max_length=3)


class CodeScene(SceneBase):
    layout: Literal["code"]
    code_lines: list[str] = Field(min_length=1)
    language: str = "java"
    highlights: list[Highlight] = []

    @model_validator(mode="after")
    def _refs(self):
        for h in self.highlights:
            bad = [n for n in h.lines if not 1 <= n <= len(self.code_lines)]
            if bad:
                raise ValueError(f"highlight line number(s) {bad} outside 1..{len(self.code_lines)}")
        return self


class BulletsScene(SceneBase):
    layout: Literal["bullets"]
    points: list[Union[str, Point]] = Field(min_length=1)


class StatsScene(SceneBase):
    layout: Literal["stats"]
    stats: list[Stat] = Field(min_length=1, max_length=4)


class ChartScene(SceneBase):
    layout: Literal["chart"]
    mode: Literal["bar", "line"] = "bar"
    bars: list[Bar] = []
    series: list[Series] = []
    x_labels: list[str] = []
    unit: str = ""

    @model_validator(mode="after")
    def _data(self):
        if self.mode == "bar" and not self.bars:
            raise ValueError("bar chart needs 'bars'")
        if self.mode == "line" and not self.series:
            raise ValueError("line chart needs 'series'")
        return self


class SequenceScene(SceneBase):
    layout: Literal["sequence"]
    actors: list[Actor] = Field(min_length=2, max_length=5)
    messages: list[Message] = Field(min_length=1)

    @model_validator(mode="after")
    def _refs(self):
        ids = {a.id for a in self.actors}
        _check_refs("message", [m.from_ for m in self.messages] + [m.to for m in self.messages], ids)
        return self


class OutroScene(SceneBase):
    layout: Literal["outro"]
    channel_name: str = ""


Scene = Annotated[
    Union[TitleScene, ArchitectureScene, PipelineScene, CloudVpcScene, MemoryScene, DatastoreScene,
          TimelineScene, ComparisonScene, CodeScene, BulletsScene, StatsScene, ChartScene,
          SequenceScene, OutroScene],
    Field(discriminator="layout"),
]
LAYOUT_NAMES = ["title", "architecture", "whiteboard", "pipeline", "cloud_vpc", "memory", "datastore",
                "timeline", "comparison", "code", "bullets", "stats", "chart", "sequence", "outro"]


class Meta(Base):
    title: str = ""
    description: str = ""
    tags: list[str] = []
    thumbnail_text: str = ""


class Project(Base):
    video_name: str = Field(pattern=r"^[a-z0-9_]+$")
    channel_name: str = "Channel"
    voice: str = "en-US-AndrewMultilingualNeural"
    speech_rate: str = Field(default="+5%", pattern=r"^[+-]\d+%$")
    scene_pad: float = Field(default=0.6, ge=0, le=3)
    subtitles: bool = False
    include_outro: bool = True
    theme: Literal["light", "dark"] = "light"
    tts: Literal["auto", "edge", "kokoro", "none"] = "auto"
    kokoro_speed: float = 1.0
    bg_music: Optional[str] = None
    target_minutes: list[float] = Field(default=[5, 8], min_length=2, max_length=2)
    meta: Meta = Meta()
    scenes: list[Scene] = Field(min_length=1)


def _format_error(err):
    loc = []
    for i, p in enumerate(err["loc"]):
        if isinstance(p, str) and p in LAYOUT_NAMES and i > 0 and isinstance(err["loc"][i - 1], int):
            continue  # discriminator tag
        loc.append(p)
    where = ""
    for part in loc:
        if isinstance(part, int):
            where += f"[{part + 1}]" if where.endswith("scenes") else f"[{part}]"
        else:
            where += ("." if where else "") + str(part)
    msg = err["msg"].replace("Value error, ", "")
    if err["type"] == "union_tag_invalid":
        msg = f"unknown layout. Valid layouts: {', '.join(LAYOUT_NAMES)}"
    elif err["type"] == "extra_forbidden":
        msg = "unknown field (typo?)"
    return f"{where}: {msg}"


def _scene_hint(raw, errors):
    """Add the scene title to errors so they are easy to find in a 25-scene file."""
    out = []
    for e in errors:
        m = re.match(r"scenes\[(\d+)\]", e)
        if m:
            i = int(m.group(1)) - 1
            try:
                e = f"{e}   (scene '{raw['scenes'][i].get('title', '?')}')"
            except Exception:
                pass
        out.append(e)
    return out


def lint(raw):
    """Quality warnings that are not hard errors."""
    warns = []
    scenes = raw.get("scenes", [])
    prev = []
    for i, s in enumerate(scenes, start=1):
        tag = f"scenes[{i}] '{s.get('title', '?')}'"
        words = len(str(s.get("narration", "")).split())
        if words < 20:
            warns.append(f"{tag}: narration is only {words} words (under ~8s); consider merging with a neighbour")
        elif words > 95:
            warns.append(f"{tag}: narration is {words} words (about {words / WORDS_PER_SECOND:.0f}s); split it so visuals keep changing")
        if re.search(r"[^\x20-\x7E]|[*_#`<>{}\[\]|\\^~]", str(s.get("narration", ""))):
            warns.append(f"{tag}: narration has symbols/emoji/non-ASCII that TTS may mispronounce")
        if len(s.get("title", "")) > 48:
            warns.append(f"{tag}: title longer than 48 chars")
        if len(s.get("footer", "")) > 65:
            warns.append(f"{tag}: footer longer than 65 chars")
        for n in list(s.get("nodes", [])) + [n for z in s.get("zones", []) for n in z.get("nodes", [])]:
            if len(n.get("label", "")) > 18:
                warns.append(f"{tag}: node label '{n['label']}' longer than 18 chars")
            if len(n.get("sublabel", "")) > 22:
                warns.append(f"{tag}: node sublabel '{n['sublabel']}' longer than 22 chars")
        nodes = s.get("nodes", [])
        if s.get("layout") in ("architecture", "whiteboard"):
            if len(nodes) > 5:
                warns.append(f"{tag}: {len(nodes)} nodes (max 5 reads well)")
            for a in range(len(nodes)):
                for b in range(a + 1, len(nodes)):
                    dx = abs(nodes[a].get("x", 0) - nodes[b].get("x", 0))
                    dy = abs(nodes[a].get("y", 0) - nodes[b].get("y", 0))
                    if dx < 3.5 and dy < 2.2:
                        warns.append(f"{tag}: nodes '{nodes[a].get('id')}' and '{nodes[b].get('id')}' are too close and may overlap")
            if any(abs(n.get("x", 0)) > 4.4 or abs(n.get("y", 0)) > 1.5 for n in nodes):
                warns.append(f"{tag}: node coordinates outside x[-4.4,4.4] y[-1.5,1.5]; they will be scaled down")
        if s.get("layout") == "timeline":
            for e in s.get("events", []):
                if e.get("start", 0.1) + e.get("width", 0.25) > 0.95:
                    warns.append(f"{tag}: timeline event '{e.get('label')}' start+width > 0.95")
        if s.get("layout") == "code":
            lines = s.get("code_lines", [])
            if len(lines) > 10:
                warns.append(f"{tag}: {len(lines)} code lines (max 10 is readable)")
            if any(len(l) > 55 for l in lines):
                warns.append(f"{tag}: code line longer than 55 chars")
        if s.get("layout") == "sequence" and len(s.get("messages", [])) > 7:
            warns.append(f"{tag}: more than 7 messages; text will get small")
        # cues must occur in narration
        narr = re.findall(r"[a-z0-9]+", str(s.get("narration", "")).lower())
        cues = [c for c in _iter_cues(s)]
        for c in cues:
            ws = re.findall(r"[a-z0-9]+", c.lower())
            if ws and not any(narr[j:j + len(ws)] == ws for j in range(len(narr) - len(ws) + 1)):
                warns.append(f"{tag}: cue '{c}' does not appear in the narration (will fall back to auto timing)")
        prev = (prev + [s.get("layout")])[-3:]
        if len(prev) == 3 and len(set(prev)) == 1:
            warns.append(f"{tag}: layout '{prev[0]}' used 3 times in a row")
    if not any(s.get("chapter") for s in scenes):
        warns.append("no scene has a \"chapter\" field, so no YouTube chapters will be generated "
                     "(add it to ~5-7 scenes, the first must start the video)")
    return warns


def _iter_cues(scene):
    for key in ("nodes", "edges", "stages", "pointers", "actions", "events", "highlights", "stats",
                "bars", "series", "messages", "points"):
        for item in scene.get(key, []) or []:
            if isinstance(item, dict) and item.get("cue"):
                yield item["cue"]
    for key in ("footer_cue", "return_cue"):
        if scene.get(key):
            yield scene[key]


def estimate_seconds(raw):
    scenes = raw.get("scenes", [])
    try:
        rate = float(str(raw.get("speech_rate", "+5%")).strip("%+") or 0) / 100.0
    except ValueError:
        rate = 0.0   # invalid values are reported by validation; keep the estimate usable
    wps = WORDS_PER_SECOND * (1 + rate)
    pad = float(raw.get("scene_pad", 0.6))
    total = sum(len(str(s.get("narration", "")).split()) / wps + pad for s in scenes)
    if raw.get("include_outro", True):
        total += 22 / wps + pad
    return total


def validate_project(raw):
    errors, warnings = [], []
    try:
        Project.model_validate(raw)
    except ValidationError as ve:
        errors = _scene_hint(raw, [_format_error(e) for e in ve.errors()])
    except Exception as ex:  # noqa: BLE001
        errors = [f"could not validate: {ex}"]
    if not errors:
        warnings = lint(raw)
        lo, hi = raw.get("target_minutes", [5, 8])
        est = estimate_seconds(raw)
        if est < lo * 60 * 0.9 or est > hi * 60 * 1.1:
            warnings.append(f"estimated length {est / 60:.1f} min is outside the {lo}-{hi} min target")
    info = {"estimated_seconds": estimate_seconds(raw) if isinstance(raw, dict) and isinstance(raw.get("scenes"), list) else 0}
    return errors, warnings, info
