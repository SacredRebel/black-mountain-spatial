---
name: lemuria-asset-integrity
description: Check, locate and preserve production assets with content hashes and provenance using the existing bmprod inventory, and avoid session loss without bypassing the release hold. Use before any handoff that mentions files, hashes or delivery.
---
# Asset integrity and preservation

- The inventory is `bmprod` (`BMPROD_HOME/inventory/inventory.json`). Do not start another inventory or manifest.
  - `infra/lemuria verify-assets [--pattern 'bm-estate/oak-sanctuary#*']` re-hashes every record.
  - Also available: `infra/lemuria bmprod registry missing|stale|duplicates|deps|locate --query <sha|name>`.
- Classify honestly:
  - original: the bytes were produced here;
  - regenerated, byte-identical: same SHA-256 as a recorded original;
  - regenerated, different: same source, different bytes;
  - reported-only: `registry import-handoff`. It stays `unretrievable-here` until matching bytes exist.
- Session-loss protection (local): files exist only in this container until they are pushed to an approved destination. Before the session can end:
  1. list every `local-only` record (`bmprod registry report`);
  2. state in #33 which ones are reproducible from source (give the commit and the command) and which ones are not.
- Upload only with `bmprod registry push`, and only after the owner has recorded a private destination in `BMPROD_HOME/storage.json`.
  - `bmprod-private-review-v36` is ON HOLD until Paul confirms external automation and names the receiver. Do not upload, tag or create a release.
  - Never move masters or restricted files to any other destination: no chat uploads, gists, public repos or CI artifacts used as storage.
- Founder Drive folder deliveries follow the existing authorization in #33. This toolset has no Drive access.

## Handoff roles, anchors and compatibility (V43-C)

- Roles come from `classify_role` (see `infra/README.md`, "V43-C"). `draft` refuses an export it cannot classify; never hand-edit a role to silence it. Use `role_override {reason, approved_by}` only with an owner URL.
- Anchors are glTF scene space (Y-up metres after node transforms) and are checked against the vertices lod-0 and ground actually index. Each door anchor states `door.leaf`: `none` for an open threshold, else `hinged`, `sliding` or `pocket` (adds a required `doors` receipt test).
- `compatibility.apps` must list only apps that load GLBs and decode every extension the files use (`infra/lemuria capabilities show <app>`). For the twin that means no extensions and no embedded images.
