# Checkpoint 01 · Autonomous Observation

This directory seals the **VisuReach-BM01 / CR-08 Integrated Release Candidate** as **Checkpoint 01: Autonomous Observation**, archived on an isolated branch without merging to `main` or publishing a GitHub Release.

## Locked Repositories & Unified Tag (`checkpoint-01-autonomous-observation`)

| Repository | Branch | Locked Commit | Tag Object SHA-1 | License |
|---|---|---|---|---|
| [AporiFell/dsh-visureach](https://github.com/AporiFell/dsh-visureach) | `bm01/cr08-integrated` | `2fe76fa319725e721e1aaba15c351603e00504ff` | `bf8461defe0d948a2e01eb77e353d2fb0a941f1e` | Apache-2.0 |
| [AporiFell/EvidenWeft](https://github.com/AporiFell/EvidenWeft) | `bm01/cr08-win-fix` | `3661b42377c85ae2eda134d25758ced35620fd3c` | `cfad76db1c530b9d1a02000d8be2f74624eadb32` | Apache-2.0 |
| [AporiFell/PrediLoom](https://github.com/AporiFell/PrediLoom) | `fix/pl04-constraint-propagation` | `9e212088c930bce2e02d24ef74dbc337ab0a0726` | `5a79dad6fad9cde6875e32bd8d7f9b98712b4607` | MIT |

## Archive Structure

- `PROVENANCE.json`: Upstream CR-08 references, frozen Round 1 & competitor (`dsh-video-storyboard@0.8.3`, `watch-skill@1.4.3`) locks, and exclusion policy.
- `MANIFEST.json`: SHA-256 checksums, byte counts, categories, and licenses for every archived file.
- `reports/`: Sanitized CR-08 acceptance reports, BM01 Round 1 diagnostics, contract-fix logs, statistics revision, and Round 2 readiness locks.
- `evaluations/`: Sanitized raw deterministic measurements: cold-start profiling, A/B/C demand-scope benchmark & parity, Round 1 request replay, Windows DSH host verification, Layer-1 deterministic checks, stats audit, and claim citation audit.
- `observations/`: De-identified structural execution & SDK receipt telemetry for the 20 Round 1 pilot runs (`round1_receipts_sanitized.json`).
- `provenance/`: Public media metadata (`generated_media_meta.json`) and public task prompts without ground-truth keys (`TASK_MANIFEST.public.json`).
- `tools/`: Sanitized Python and Node.js reproduction, replay, parity, statistics, and DSH probe scripts (machine-local paths scrubbed; syntax-checked).

## Excluded Categories

Per benchmark seal rules and `AGENTS.md`:
1. Account credentials, API keys, wallet/account/session identifiers, `profile.yml`, and `dispatch.json`.
2. Private media binaries, extracted PNG/JPEG frame attachments, and corpus `.mp4`/`.webm` assets.
3. Unreleased held-out evaluation keys and corpus truth generators (`EVALUATION_LOCK.json`, `generate_corpus.py`, `verify_corpus_integrity.py`, and unexecuted IC-01 isolation scripts).
4. Unsanitized model prompts, reasoning traces, raw answers, and full JSONL SDK transcripts.
5. Large rebuildable caches (cold-start route/catalog caches, Python venvs, `node_modules`, `.whl`/`.tgz` artifacts).
