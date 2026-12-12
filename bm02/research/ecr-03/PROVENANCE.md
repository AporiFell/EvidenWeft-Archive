# Archive provenance

This directory is the archived ECR-03 study (`bm02/research/ecr-03/`).

* Both real run receipts are included after sanitisation; the M09 media binary is not redistributed (see `MEDIA_PROVENANCE.json`).
* Local absolute paths were replaced by `<local-path>`, session identifiers by stable labels (`sess-run-A`, `sess-run-B`, `sess-pf-A`, `sess-pf-B`), and product-generated derived/pack UUID ids by deterministic short hashes. Content hashes of delivered images are retained.
* Because of that redaction, the `prompt_sha256` values in `EXPERIMENT_LOCK.json` refer to the unredacted prompts; the archived prompt text differs only in the replaced local paths.
* Source frames used for the offline review are **not** archived (they are frames of the third-party M09 clip);
  `tools/ecr03_extract_frames.py` regenerates exactly those files from the media file named in
  `MEDIA_PROVENANCE.json`, so every `frames_examined` entry in `evaluation/REVIEW.json` is reproducible.
* No file in this directory was produced by re-running any model after the two frozen observations.
