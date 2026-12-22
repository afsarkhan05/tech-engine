# json-explainer (Remotion)

Turn a topic JSON into an explainer video: code panel + live architecture diagram + "real run" logs + word-by-word
captions, narrated by an **offline** voice and synchronised to the narration.

```
topic.json ──validate──▶ TTS (Kokoro offline / edge-tts / silent, cached per scene)
                              │
                 Whisper word timings ──aligned to YOUR script words──▶ step.trigger → atSec
                              │
              build/compiled.json + public/voiceover.mp3 (exact scene lengths, -14 LUFS)
                              │
                  Remotion renders UniversalExplainer (30 fps) + Thumbnail
```

## Run

See `instructions.txt`. Short version: `./make-video.sh topics/kafka-example.json`.

## Topic JSON

Top level: `topic`, `chapters[{id,title}]`, `scenes[]`, optional `tts` (`auto`|`kokoro`|`edge`|`none`|`recorded`), `kokoroVoice`
(`af_heart`, `am_michael`, ...), `kokoroSpeed`, `voice` (edge-tts voice), `fps` (default 30), `bgMusic` (file in `public/`),
`targetMinutes` ([lo, hi], used by the validator) and `meta` (`title`, `description`, `tags`, `thumbnailText`).

Also: `theme` (`dark` | `light`), `channelName`, `includeOutro` (default true: a like/subscribe outro with its own narration is appended).

Scene layouts (`layout`):

| layout | use it for | key fields |
|---|---|---|
| `title` | hook / cold open | `title`, `subtitle`, `tags`, `icons` |
| `chapter` | section title card | `chapterTitle` |
| `split` | code + logs + live diagram | `initialCode`, `steps`, `nodes`, `edges` |
| `diagram` | full-width diagram | `nodes`, `edges`, `groups`, `steps` |
| `sequence` | request/response over time | `actors`, `messages[{from,to,label,status,dashed}]` |
| `stats` | big numbers, before/after | `stats[{value,label,before,delta,status}]` |
| `chart` | bar or line | `mode`, `bars` / `series` + `xLabels`, `unit` |
| `comparison` | trade-offs, 2-3 columns | `columns[{heading,status,items}]` |
| `screenshot` | a real screenshot with highlights and zoom | `image`, `frame`, `url`, `callouts` |
| `timeline` | threads, locks, request waterfalls | `lanes`, `events[{lane,label,start,width,status}]` |
| `code` | walk through a code snippet, lines lighting up on cue | `initialCode`, `filename`, `steps[{trigger,highlightLines,highlightColor,note,code}]` |
| `diff` | broken code vs the fix side by side | `initialCode` (before), `afterCode`, `beforeTitle`, `afterTitle`, `steps[{trigger,highlightLines,highlightLinesAfter,showAfter,note}]` |
| `terminal` | typed commands and their output | `title`, `prompt`, `terminal[{text,kind,mark,trigger}]` |
| `callout` | one big statement, or a myth-vs-fact pair | `statement` (+ `title`, `subtitle`) or `variant: "mythfact"` + `points[myth, fact]` |
| `state` | cells and pointers that change step by step (offsets, pools, queues, rings) | `tracks`, `pointers`, `steps[{trigger,ops,note}]` |
| `bullets` | checklist / takeaways | `points` |
| `matrix` | comparison grid | `matrixColumns`, `matrixRows` |
| `outro` | added automatically | |

Any scene can have `footer` (a takeaway pill, shown when `footerTrigger` is spoken, default ~70% in).
Every list that reveals item by item (`stats`, `messages`, `bars`, `series`, `events`, `points`, `matrixRows`, comparison items)
accepts a `trigger` phrase per item; without one the items are spread across the narration. Statuses: `green`, `yellow`, `red`, `blue`.

`topics/cache-stampede.json` is a complete example that uses most of them.
For `split`/`diagram`, a scene has `nodes` (grid `col`/`row`), `edges`, `groups` and a list of `steps`. Each step has a
`trigger`: a phrase from the narration. When it is spoken the step applies its `nodeUpdates`, `edgeUpdates` (status colour
wipes along the edge, `pulse` sends a dot along it), `groupUpdates`, `highlightLines`, `code` and `logs`.
Matrix rows reveal one by one; give a row a `trigger` phrase, or they are spread across the narration.

## Code, diff, terminal, callout and state layouts

`topics/layouts-demo.json` uses every one of these; copy a scene from it. All of them sync to the narration with `trigger` phrases like the other layouts, and `python3 pipeline.py topics/x.json --validate-only` checks them (including every `state` op) before you render.

**code**: `initialCode` is a list of lines. Each step lights some `highlightLines` (1-based, colour via `highlightColor`), may swap the code (`code`) and may show a `note` ("what to notice") beside the code; `note: ""` clears it. Keep to 14 lines and about 60 characters when using notes.

**diff**: `initialCode` is the broken version, `afterCode` the fix. The After panel appears at the first step with `showAfter: true` or `highlightLinesAfter`; until then only Before is shown. `highlightLines` lights Before (red by default), `highlightLinesAfter` lights After (green). Keep lines under 50 characters: two panels share the width.

**terminal**: `terminal` is a list of lines. `"$ command"` is typed out; other lines appear as output. Colour is guessed (`ERROR`/`Exception` red, `WARN` yellow) or set with `kind` (`cmd`, `out`, `err`, `warn`, `ok`, `dim`). `mark: true` highlights a line. Give commands and key output lines a `trigger`; the rest spread evenly. The last 15 lines stay visible and older ones scroll off.

**callout**: `statement` with `*asterisks*` around the words to colour, `title` as the small label above it and `subtitle` below. Use the global `footer` / `footerTrigger` for a takeaway bar. For myth vs fact set `"variant": "mythfact"` and exactly two `points`: the myth, then the fact; the myth is struck through when the fact arrives.

**state**: `tracks` are rows of cells (`shape: "row"`, with index numbers underneath) or a ring (`shape: "ring"`; `""` is an empty slot). `pointers` are labelled arrows on a cell (`index` may equal the track length to point just past the end). Each step applies `ops`: `set` (change a cell's `text`, `sub` or `status`), `push`, `pop`, `shift`, `move` (a pointer), `pointer` (add one), `unpointer`. `note` is the caption. Statuses colour cells and pointers (`green`, `yellow`, `red`, `blue`). Use it for Kafka offsets and consumer lag, connection pool slots, queues, LRU order, consistent hashing.

## What the pipeline guarantees

- **Validation first**: unknown ids, bad highlight lines, wrong cell counts, grid-cell collisions, unmatched or out-of-order
  triggers, narration length, estimated video length. Errors stop the build before any TTS is generated.
- **Triggers match your script, not the transcript.** Whisper hears "Order service" for `OrderService` and "forty two" for
  `42`; the script's own words are aligned to Whisper's timing, so triggers and captions are robust to that.
- **Caching**: audio and Whisper words are cached per scene (text + voice), so editing one narration regenerates one scene.
- **Exact audio length**: silent scenes get real silence (the previous version drifted 3 s per silent scene).
- Captions wrap (the previous version ran off the right edge on long sentences) and keep the script's spelling.

## Tests

`python3 -m pytest tests -q` covers alignment with spelling differences, trigger search, validation (including every layout and the `state` ops) and chapters. `npm run test:ts` checks the state-animation model, and `npm run typecheck` the TypeScript.

## Screenshots

Put images in `public/images/` (PNG, 1920 px wide or more; the pipeline warns if smaller) and add a `screenshot` scene:

```json
{
  "id": "dashboard", "chapterId": "results", "layout": "screenshot",
  "image": "images/grafana.png", "frame": "browser", "url": "grafana.example.com/d/db-overview",
  "narration": "Database CPU spikes the moment the key expires. The connection pool sits at its limit. Alert on both.",
  "callouts": [
    { "x": 2, "y": 16, "w": 62, "h": 46, "label": "CPU spike", "status": "red", "zoom": true, "trigger": "Database CPU spikes" },
    { "x": 66, "y": 16, "w": 32, "h": 46, "label": "Pool exhausted", "status": "yellow", "zoom": true, "trigger": "connection pool" },
    { "reset": true, "trigger": "Alert on both" }
  ]
}
```

- `x, y, w, h` are percentages of the image (0-100), measured from its top-left corner.
- A callout appears when its `trigger` phrase is spoken; `zoom: true` also pans/zooms into it, `reset: true` zooms back out.
- `frame`: `browser` (address bar with `url`), `window`, or `none`. Remote `http(s)` image URLs also work.
- Tips: crop to the relevant part, redact secrets/tokens/emails, and prefer dark-mode screenshots with the dark theme.
- `tools/make_sample_screenshot.py` regenerates the made-up sample dashboard in `public/images/`.

## Applying this update with git

From the repository root, on the `ai-studio` branch: `git apply --check json-explainer-update.patch`, then `git apply json-explainer-update.patch`,
review with `git status` / `git diff`, then `git add -A && git commit`. Run `npm install` afterwards to refresh `package-lock.json`.

## Look, captions and voice settings (top level of the topic JSON)

| setting | default | meaning |
|---|---|---|
| `theme` | `dark` | `dark` (black) or `light` (white) |
| `showCaptions` | `false` | burn word-by-word captions into the video; `out/<name>/<name>.srt` is always written for YouTube upload |
| `kokoroVoice` | `am_puck` | offline voice; male options: `am_puck`, `am_michael`, `am_fenrir`, `am_liam`, `am_eric`, `am_adam` |
| `kokoroSpeed` | `1.0` | 1.08-1.15 sounds more energetic |
| `kokoroPause` | `0.28` | seconds of silence between sentences; 0.15-0.2 is snappier |

Run `python3 tools/voice_samples.py` to hear the male voices, then pick one.

## Your own voice (per-scene recordings)

Record each scene yourself and the pipeline uses your take instead of text-to-speech. Word alignment, triggers, captions,
chapters and loudness work exactly as with the synthetic voice, so the animations still land on the words you say.

```
python3 tools/recording_sheet.py topics/kafka-example.json     # what to read, file names, what is still missing
# record each scene, save as voice/kafka-example/<scene id>.mp3   (wav, m4a, flac, ogg also work)
python3 pipeline.py topics/kafka-example.json --tts recorded     # or "tts": "recorded" in the topic JSON
```

- **Where files are found**: a scene's `"audio": "path/file.mp3"` first, else `voice/<topic file name>/<scene id>.<ext>`. The auto-added `outro` scene is `outro.mp3`.
- **Mix freely**: with any other `tts` value, scenes that have a recording use it and the rest fall back to Kokoro/edge/silence (handy while you record a video scene by scene). `tts: "recorded"` fails up front, before any slow work, if a narrated scene has no recording.
- **Read the script as written.** Captions and triggers come from the JSON text aligned to what Whisper hears. If you improvise, edit `narration` to match (the pipeline warns when a take's length is far off the script's).
- **Cleanup per scene**: rumble below 80 Hz removed, steady background hiss reduced (`voiceDenoise`, dB, default 12, `0` = off; above ~20 sounds underwater), silence trimmed from both ends (`voiceTrim`), loudness evened out with a gentle compressor and levelled to -16 LUFS in two passes (`voiceNormalize`), then the -14 LUFS master. It cannot fix a bad recording: a take that is recorded very quietly is lifted together with its room noise, and the pipeline warns when a take is below about -32 LUFS. Aim for about -26 to -18 LUFS (peaks around -12 dBFS) in a quiet, soft room, with the mic 10-15 cm from your mouth.
- **Re-recording a scene** just means saving over the file; the cache follows the file's content, so only that scene is reprocessed.
- Raw takes live in `voice/` and are tracked by git; add `voice/**/*.wav` to `.gitignore` if you would rather not commit large files.

## YouTube monetization checklist

- Your own narration is a strong originality signal, but it does not exempt template-like videos: the policy looks at the channel as a whole.
- Make each video genuinely different: your own script, insight and numbers, and a varied mix of layouts. Do not upload many near-identical template videos.
- Use music you have a licence for (YouTube Audio Library or CC0), and screenshots you own or may use; blur secrets.
- Mark invented numbers as illustrative. Do not copy other channels' scripts or diagrams.
- Realistic AI content must be disclosed in YouTube Studio ("AI use"); when unsure, tick it.
