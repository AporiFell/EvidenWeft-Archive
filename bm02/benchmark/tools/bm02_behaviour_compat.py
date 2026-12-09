"""Read per-run behaviour across the three batch schemas.

The three batches were written by different generations of the evaluation code, so
their BEHAVIOUR records have different field names:

  BM02-01  {evidence, autonomy{blindspot_*}, reliability}   — no resources block
  BM02-02  {images, autonomy{recheck_*}, reliability, resources}
  BM02-07  {images, autonomy{recheck_*}, reliability, resources}

A benchmark aggregate that assumes one schema silently produces blanks for the
others, which is what happened: BM02-01's CPU and RSS showed as "—" and autonomy
was missing from the stage summary entirely.

This module normalises all three. Missing values stay `None` (rendered as "—");
they are never fabricated.
"""
from __future__ import annotations


def autonomy_of(record: dict) -> dict:
    """Normalise the autonomy block regardless of which batch wrote it."""
    a = record.get("autonomy") or {}
    # BM02-01 names its fields blindspot_*; BM02-02/07 name them recheck_*.
    attempts = a.get("blindspot_recheck_attempts", a.get("recheck_attempts"))
    with_new = a.get(
        "blindspot_recheck_with_new_images", a.get("recheck_yield_with_new_images")
    )
    ratio = a.get("recheck_yield_ratio")
    if ratio is None and attempts:
        ratio = round(with_new / attempts, 4) if with_new is not None else None
    return {
        "tool_calls_total": a.get("tool_calls_total"),
        "recheck_attempts": attempts,
        "recheck_with_new_images": with_new,
        "recheck_yield_ratio": ratio,
        "first_image_then_more_work": a.get("first_image_then_more_work"),
    }


def resources_of(record: dict, result: dict | None = None) -> dict:
    """Normalise the resource block; fall back to the raw result if the record lacks it."""
    r = record.get("resources")
    if not r and result:
        r = result.get("resources")
    r = r or {}
    return {
        "cpu_total_seconds": r.get("cpu_total_seconds"),
        "peak_rss_mb": r.get("peak_rss_mb"),
        "persistent_data_bytes": r.get("persistent_data_bytes"),
        "rebuildable_cache_bytes": r.get("rebuildable_cache_bytes"),
    }


def images_of(record: dict, result: dict | None = None) -> dict:
    """Normalise the image counts; BM02-01 stores them under `evidence`."""
    if record.get("images"):
        return record["images"]
    if result:
        return {
            "image_attachments": result.get("image_attachment_count"),
            "unique_attachments": result.get("unique_image_attachments"),
            "duplicate_attachments": result.get("duplicate_image_attachments"),
        }
    ev = record.get("evidence") or {}
    return {
        "image_attachments": ev.get("images_delivered"),
        "unique_attachments": ev.get("unique_images"),
        "duplicate_attachments": ev.get("duplicate_images"),
    }


def reliability_of(record: dict) -> dict:
    r = record.get("reliability") or {}
    return {
        "natural_completion": r.get("natural_completion"),
        "tool_errors": r.get("tool_error_count", r.get("tool_errors")),
        "journal_torn_bytes": r.get("journal_torn_bytes"),
        "route_verified": r.get("route_verified"),
    }
