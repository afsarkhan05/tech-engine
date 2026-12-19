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

Top level: `topic`, `chapters[{id,title}]`, `scenes[]`, optional `tts` (`auto`|`kokoro`|`edge`|`none`), `kokoroVoice`
(`af_heart`, `am_michael`, ...), `kokoroSpeed`, `voice` (edge-tts voice), `fps` (default 30), `bgMusic` (file in `public/`),
`targetMinutes` ([lo, hi], used by the validator) and `meta` (`title`, `description`, `tags`, `thumbnailText`).

Scenes (`layout`): `chapter` (title card), `split` (code + logs + diagram), `diagram` (full-width), `matrix` (comparison grid).
For `split`/`diagram`, a scene has `nodes` (grid `col`/`row`), `edges`, `groups` and a list of `steps`. Each step has a
`trigger`: a phrase from the narration. When it is spoken the step applies its `nodeUpdates`, `edgeUpdates` (status colour
wipes along the edge, `pulse` sends a dot along it), `groupUpdates`, `highlightLines`, `code` and `logs`.
Matrix rows reveal one by one; give a row a `trigger` phrase, or they are spread across the narration.

## What the pipeline guarantees

- **Validation first**: unknown ids, bad highlight lines, wrong cell counts, grid-cell collisions, unmatched or out-of-order
  triggers, narration length, estimated video length. Errors stop the build before any TTS is generated.
- **Triggers match your script, not the transcript.** Whisper hears "Order service" for `OrderService` and "forty two" for
  `42`; the script's own words are aligned to Whisper's timing, so triggers and captions are robust to that.
- **Caching**: audio and Whisper words are cached per scene (text + voice), so editing one narration regenerates one scene.
- **Exact audio length**: silent scenes get real silence (the previous version drifted 3 s per silent scene).
- Captions wrap (the previous version ran off the right edge on long sentences) and keep the script's spelling.

## Tests

`python3 -m pytest tests -q` covers alignment with spelling differences, trigger search, validation and chapters.
