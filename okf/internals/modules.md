---
type: Reference
title: bloodtag module layout
description: Responsibilities of each .blood source file in the bloodtag package, plus the test file and JSON Schema assets.
tags: [internals, architecture, reference]
generated: { by: devin/swe-2-flash, at: "2026-12-27T07:35:00Z" }
sources:
  - id: readme
    resource: ../../README.md
    title: bloodtag README
    author: "human:steve"
---

# Modules

| File | Responsibility |
| :---- | :---- |
| [main.blood](../../main.blood) | CLI dispatch, JSON envelopes, safe-write pipeline, batch orchestration. |
| [scan.blood](../../scan.blood) | Recursive directory inventory, audio extension filtering, streaming CSV/JSONL writers, aggregate scan counters. |
| [discogs.blood](../../discogs.blood) | Discogs API client, rate gate, DJ/ripper title cleanup, filtered fallback search ladder, candidate scoring/ranking, release matching, empty-field patch building. |
| [siblings.blood](../../siblings.blood) | Filename-first same-directory/recursive sibling discovery, title specificity/cover-song guards, normalized artist consensus, batch sibling indexes, and last-resort filename hint parsing. |
| [acoustid.blood](../../acoustid.blood) | fpcalc fingerprinting, AcoustID multi-recording ranking/conflict detection, MusicBrainz → Discogs release resolution. |
| [recognizer.blood](../../recognizer.blood) | External recognizer process hook, timeout handling, and stdout JSON parsing. |
| [model.blood](../../model.blood) | Canonical fields, patch/manifest/response types, error codes. |
| [bin.blood](../../bin.blood) | Endian/synchsafe/UTF-8/Latin-1 primitives. |
| [mp3.blood](../../mp3.blood) | ID3v2.2/v2.3/v2.4 parse, ID3v2.4 write/upgrade, ID3v1 sync. |
| [flac.blood](../../flac.blood) | FLAC block chain, Vorbis comments, picture blocks. |
| [m4a.blood](../../m4a.blood) | ISO BMFF box parsing, iTunes `ilst` metadata, `mvhd` duration, DRM rejection, chunk-offset-safe rewriting. |
| [tags.blood](../../tags.blood) | Canonical mapping and patch application. |
| [bloodtag_tests.blood](../../bloodtag_tests.blood) | Unit tests (`blood test --engine vm`). |
| [schemas/](../../schemas/) | JSON Schema documents for agent contracts. |

The package manifest is [package.blood](../../package.blood): name `bloodtag`,
version `0.1.0`, entry `bloodtag.main`, with one dependency on the `http`
package (used by the Discogs and AcoustID clients) and grants for clock/fs/net/process/
random/scheduler capabilities.
