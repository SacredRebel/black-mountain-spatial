---
name: lemuria-film
description: Encode, fully decode-verify and derive delivery variants (WebM, mobile 720p, poster) of walkthrough films bound to one architectural master and camera path. Use whenever a film is produced, delivered or reported.
---
# Films

1. Frames come only from the engine's `walkthrough` stage. Frames are fingerprinted per pose, lens, master SHA-256, quality and Blender version, and resume after interruption. The `films` stage encodes H.264 MP4 with ffmpeg.
2. Verify every film by decoding it, not by reading metadata:
   `infra/lemuria film-verify <film.mp4> --frames-json <frames dir>/frames.json [--expect-fps 24] [--derive <outdir>]`
   - It checks codec, pixel format, colour space and range, resolution and fps.
   - A full decode counts errors and frames. Continuity checks look for frozen runs and black segments.
   - The decoded frame count must equal the rendered frame count in `frames.json`. That binds the film to its master and camera path.
   - `--derive` writes `.webm` (VP9), `.mobile-720p.mp4` and `.poster.jpg`, and verifies each of them.
3. The receipt (`<film>.verify.json`) records the SHA-256 and bytes of the film and of every derivative.
4. Keep the source frames until the film is accepted. They are what makes it reproducible.
5. A short diagnostic clip is not a tour. Report its frame count, resolution, samples and duration as they are.
