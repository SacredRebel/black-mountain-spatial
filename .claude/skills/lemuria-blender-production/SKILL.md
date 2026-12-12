---
name: lemuria-blender-production
description: Produce, validate, render and inspect Black Mountain architecture through the existing bmprod/bmtk engine, choose render quality settings from measured benchmarks, and check render quality. Use for any Blender build, render or render-quality question.
---
# Blender production (existing engine only)

The engine is `production/` on `black-mountain-spatial` `v34/production-engine`. Never write a second renderer.
- `infra/lemuria bmprod doctor`: the Blender adapter, Cycles devices, and whether Workbench/EEVEE get a GL context (Mesa EGL is enough).
- `infra/lemuria render <production> [--until STAGE | --stage STAGE | --force STAGE]`: incremental and resumable. Every stage fingerprint covers config, source bytes, Blender version and upstream hashes, so changed geometry, materials, cameras or quality re-render, and unchanged work is reused.
- Quality levels live in `production/bmtk/render.py:QUALITY`: Q1 Workbench preview, Q2 EEVEE, Q3 Cycles 1080p/128 spp + OIDN, Q4 4K/512 spp. A production overrides samples or resolution per level with `quality_overrides`. Do not edit QUALITY from another lane.
- Measure before you change settings: `infra/lemuria render-bench --production <p> --camera '<name>' [--res 960x540]`.
  - Each configuration renders in its own process. The report gives render seconds, peak memory, PSNR and SSIM against a 1024-spp reference, written to `~/.lemuria-infra/bench/*/bench.md`.
  - GPU rows appear only when Cycles sees a GPU (`BMPROD_CYCLES_DEVICE=OPTIX|CUDA|HIP|METAL|ONEAPI`). Never claim GPU acceleration from a CPU-only run.
- Render QA: `infra/lemuria bmprod images <dir>`. It finds blank, corrupt, wrong-size and clipped images and stale masters. Then look at the images yourself.
  - Automated checks never establish photorealism.
  - Every image stays `pending-human-visual-review` until a person accepts it with `bmprod registry review`.
- Labels: geometry render, clay, wireframe, cutaway, walkthrough, concept. Never present a study render as a final or photoreal image, or a prerecorded walkthrough as live navigation.
