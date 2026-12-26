# L63-08 • Blender production

This directory contains the generator, validation tools and review evidence for 12 residences, six sanctuaries, six community designs and 50 landscape assets. The design register and placement data are unchanged. Generated binaries stay private under the [production integration guide](../INTEGRATION.md).

[Asset registry](evidence/registry.json) · [Budgets](evidence/budgets.csv) · [Blender checks](evidence/blend-qa.json) · [glTF validation](evidence/validation.json) · [Archive checksums](evidence/SHA256SUMS)

The recorded build used Blender 4.3.2. All 222 exports passed the Khronos validator. Grid tests reached all nine zones in L63-SG-01 and all 14 zones in L63-SA-01. These checks do not cover engine physics or certify the other buildings for navigation.

## Reproduction

Run `python bootstrap.py` here before following [the build instructions](BUILD.md). This stages the existing L06 inputs from `docs/master-plan/l63` and verifies the 24 specification digests. The L08 handoff and SG01 furnishing script are pinned to the versions used by this build. The local outputs are ignored by Git. Files under `evidence/` are snapshots. A local rebuild writes new reports to this directory and leaves the snapshots intact.

Use `python verify_evidence.py` for a dependency-free check of recorded counts, spec hashes, triangle budgets and validation results after bootstrap. Binary download and engine testing are separate from this check.
