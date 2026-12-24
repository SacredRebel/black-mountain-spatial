# Signature Estate 1.2.0 (L69-B): what a visitor needs to walk through it

Three files from Mark's review package of version 1.2.0, byte for byte. Paul decided on 23 December 2026 that they may be public.
The rest of that package (drawings, film, studio files, the bundle) is private and is not in this repository.

| File | What it is | SHA-256 |
|---|---|---|
| `models/lod-1.glb` | the compact house, 249,713 triangles | `f4b0ffa934da21cf39f55ce56c231e5f87e304668e284c3cf84703fb9dbee60f` |
| `models/collision.glb` | what a body walks on and bumps into | `d9587741166309d04df7be74d51cf4398cdbc03490e7c6438248f96ebe9ad9eb` |
| `models/navigation.json` | where each room is entered | `da74b8da9d2defbac0437d8e07081bc13d60ab2b8cfb1843ea4feb3838a04fc5` |

They are here because lemuria-worlds keeps no model files. Its asset build reads them from this folder at a fixed commit, checks the
hashes and writes the house that opens there (`app/scripts/assets/import-signature.mjs`).

**Status: concept design.** No survey, engineering, permit or construction authority, and **no place on the land**: version 1.2.0 is not
put on this map. It opens from Places in Lemuria Worlds, under the name and address that version 1.1.0 had.
