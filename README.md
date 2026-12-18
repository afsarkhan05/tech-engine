# tech-engine

Turn a JSON script into a 5-8 minute, ByteByteGo-style technical explainer video:
animated diagrams (Manim), neural voice-over with word-level timing (edge-tts), burned-in or sidecar
captions, YouTube chapters, description and thumbnail.

```
notes ──LLM──▶ project.json ──validate──▶ TTS (cached, word timings)
                                  │                    │
                                  ▼                    ▼
                    Manim, one process per scene  ◀── narration cues
                    (parallel, content-hash cached)
                                  │
                                  ▼
          real durations ▶ captions + chapters ▶ one final ffmpeg pass
          (voice, ducked music, -14 LUFS, optional burned subs) ▶ mp4 + srt + description + thumbnail
```

## Quick start

```bash
cd yt
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt            # system deps: see yt/others/instructions.txt

python core/build_video.py configuration/cache_stampede.json --validate-only
python core/build_video.py configuration/cache_stampede.json --draft --no-tts   # layouts only, offline
python core/contact_sheet.py cache_stampede                                      # one-page preview of every scene
python core/build_video.py configuration/cache_stampede.json                     # final 1080p
```

Outputs land in `yt/video/`: `<name>.mp4`, `<name>.srt`, `<name>_description.txt` (title, description,
chapters, tags) and `<name>_thumbnail.png`.

| flag | meaning |
|---|---|
| `--draft` | 480p, much faster |
| `--no-tts` | silent placeholder audio (no network), for layout work |
| `--validate-only` | validate + lint + estimate length, render nothing |
| `--jobs N` | parallel scene renders (default min(4, cpus/2)) |
| `--no-cache` | re-render every scene |
| `--skip-thumbnail` | skip the thumbnail step on final builds |

## How narration sync works

Each scene is rendered knowing when every word is spoken. Items that appear one after another
(edges, stages, bars, stats, bullets, messages, events, code highlights) can carry a `cue`: 2-4 words
copied from the narration. The item animates in when those words are spoken. Without a cue, items are
spread evenly across the narration, which is a good default for first drafts and LLM-written scripts.

```json
{"from": "a", "to": "r", "label": "GET key", "cue": "asks Redis first"}
```

The validator warns when a cue does not occur in the narration.

## Project file

Top level: `video_name`, `channel_name`, `voice`, `speech_rate`, `scene_pad`, `subtitles` (burn in),
`include_outro`, `theme` (`light` | `dark`), `tts` (`auto` | `edge` | `kokoro` | `none`), `bg_music`
(path relative to `yt/`), `target_minutes`, `meta` (`title`, `description`, `tags`, `thumbnail_text`), `scenes`.

Every scene has `title`, `layout`, `narration`, and optionally `footer`, `footer_cue`, `chapter`.
Put `chapter` on 5-7 scenes (the first scene must have one) to get YouTube timestamps.

| layout | use it for | key fields |
|---|---|---|
| `title` | cold open / hook | `subtitle`, `tags`, `icons` |
| `stats` | big numbers, before/after | `stats[{value,label,before,delta,color}]` |
| `architecture` | services and flows | `nodes`, `edges` (numbered, auto fanned out) |
| `sequence` | request/response over time | `actors`, `messages` |
| `pipeline` | filter chains, stages | `stages`, `round_trip` |
| `cloud_vpc` | networks / zones | `zones`, `edges` |
| `memory` | JVM stack, heap, GC | `stack`, `heap`, `pointers`, `actions` |
| `datastore` | B-tree lookup, commit log | `mode`, `levels` / `offsets` |
| `timeline` | threads, locks, sagas | `lanes`, `events` |
| `comparison` | trade-offs | `columns` |
| `chart` | bar or line | `bars` / `series`, `unit` |
| `code` | syntax-highlighted code | `code_lines`, `language`, `highlights` |
| `bullets` | takeaways | `points` |
| `outro` | added automatically | |

`yt/others/prompts.txt` is the full LLM prompt (schema, story structure, cue rules) for generating a project file
from raw notes. `yt/configuration/cache_stampede.json` is a complete worked example using 13 of the layouts.

## Validation

`schema.py` rejects unknown layouts, typo'd fields, unknown node ids, bad colors and out-of-range code highlights,
and reports them with the scene number and title. It also lints: label lengths, node overlap, narration length,
symbols that confuse TTS, unmatched cues, three identical layouts in a row, and estimated length vs `target_minutes`.

## Caching and speed

- Audio is cached per scene by `(provider, voice, rate, text)`. Edit one narration and only that scene is re-synthesised.
- Rendered scenes are cached by a hash of the scene, its timings, theme, quality, position and the engine source.
- A voice that works for scene 1 stays locked for the whole video (no mid-video voice swap); if a scene fails,
  re-run the build and it resumes from the cache.

## Add a layout

Create `yt/core/vidlib/layouts/my_layout.py`; it is discovered automatically:

```python
from manim import *
from vidlib import theme
from vidlib.layouts import layout
from vidlib.widgets import fit_to_safe_zone, label_text, make_node

@layout("my_layout")                    # add header=False for a full-frame layout without a title bar
def my_layout(sc, d, H, cy):            # sc: the scene, d: this scene's JSON, H/cy: safe height / centre y
    items = d["items"]
    group = VGroup(*[make_node(i["label"], color_name="blue") for i in items]).arrange(RIGHT, buff=0.5)
    fit_to_safe_zone(group, H * 0.8, cy)
    for k, (mob, item) in enumerate(zip(group, items)):
        sc.at(item, k, len(items))      # waits until the item's cue (or its even share of the narration)
        sc.play(FadeIn(mob), run_time=0.6)
```

Then add a model for it in `vidlib/schema.py` (so JSON is validated) and `LAYOUT_NAMES`.

## Tests

```bash
cd yt
python -m pytest tests -q                  # schema, captions/chapters, TTS caching and voice lock
RUN_SLOW=1 python -m pytest tests -q       # also renders tests/layouts_smoke.json end to end
```

## Notes

- `edge-tts` uses an unofficial online endpoint; it can change or break. `"tts": "kokoro"` gives an offline voice
  (word timings are then estimated), and recording your own voice is always an option.
- YouTube's monetisation policy targets mass-produced, repetitive content. Original scripts, varied visuals and real
  production numbers matter; read the current policy before monetising an automated channel.
