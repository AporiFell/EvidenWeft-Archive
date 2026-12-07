"""Test demand contracts, candidate-to-evidence navigation and feature recovery."""
import argparse
from fractions import Fraction
from pathlib import Path
from tempfile import TemporaryDirectory

from controls import checked, make_media, opened, roi_control, same_payload, trigger, stored
from telemetry import cache, prior, run_call


def exercise(entry, python, root, media, source):
    def pts(seconds):
        return round(Fraction(str(seconds)) / Fraction(source["stream"]["time_base"]))

    config = {"disabledDimensions": ["D5"], "enabledRelations": ["R0", "R3", "R4", "E", "spatial"]}
    output = {"queries": {}, "navigation": {}, "invalid": {}}
    with prior.product(entry, python, root, [media.parent], config) as (mcp, _):
        opened(mcp, media)
        for name, args in {
            "cold_lookup": {"dimensions": ["D2"], "lookup_only": True},
            "explicit_empty": {"goal": "spatial relation", "dimensions": [], "relations": []},
            "disabled": {"dimensions": ["D5"], "relations": ["R1"]},
            "mixed_disabled_and_omitted": {"goal": "spatial relation", "dimensions": ["D5"], "lookup_only": True},
            "no_real_pts": {"dimensions": ["D2"], "bounds_pts": [pts(5.4)] * 2},
        }.items():
            result, images, _ = checked(mcp, "observation_query", args)
            assert not images
            assert not list((root / "cache").rglob("complete.json"))
            output["queries"][name] = same_payload(result, root, media)
        q = output["queries"]
        assert q["cold_lookup"]["candidates"]["status"] == "uncomputed"
        assert q["cold_lookup"]["computed_scope"]["actual_computed_region_native_xywh"] is None
        explicit = q["explicit_empty"]
        assert explicit["query_understanding"]["dimension_selection"] == "explicit"
        assert explicit["query_understanding"]["relation_selection"] == "explicit"
        assert explicit["candidates"]["status"] == "not_requested"
        off = q["disabled"]["computed_scope"]["measurements"]
        assert off == {"dimensions": {"D5": {"status": "disabled"}}, "relations": {"R1": {"status": "disabled"}}}
        mixed = q["mixed_disabled_and_omitted"]
        assert mixed["query_understanding"]["relation_selection"] == "inferred"
        assert mixed["computed_scope"]["measurements"]["relations"]["spatial"]["status"] == "uncomputed"
        assert q["no_real_pts"]["candidates"]["status"] == "no_source_pts"

        for key, tool, args in [
            ("bad_range", "observation_query", {"bounds_pts": [3]}),
            ("bad_dimension", "observation_query", {"dimensions": ["D7"]}),
            ("bad_roi", "observation_query", {"roi": [0, 0, 641, 1]}),
            ("bad_known_pts", "observation_query", {"known_pts": [6, "7"]}),
            ("bad_ranking_scope", "observation_query", {"ranking_scope": "unknown"}),
            ("invalid_dacf_time", "amr_scope", {"bounds_pts": [pts(2), pts(5.4)], "include_dacf_advisory": True}),
            ("invalid_dacf_roi", "amr_scope", {"bounds_pts": [pts(2), pts(5.6)], "roi": [0, 0, 1, 1], "include_dacf_advisory": True}),
            ("failed_recheck_ref", "change_recheck", {"trigger_result_ref": "vo-" + "0"*64, "trigger_id": "unknown",
                                                      "start": 2, "end": 8, "fps": 5}),
        ]:
            error, text, images, timing = run_call(mcp, tool, args)
            assert error and not images and not list((root / "cache").rglob("complete.json"))
            output["invalid"][key] = {"message": same_payload(text, root, media), "timing": timing}

        inferred, _, _ = checked(mcp, "observation_query", {"goal": "text changes"})
        assert inferred["query_understanding"]["mapped_dimensions"] == ["D2"]
        q["text_change"] = same_payload(inferred, root, media)
        filtered, _, _ = checked(mcp, "observation_query", {
            "dimensions": ["D1"], "relations": [], "ranking_scope": "global_filtered",
            "roi": [44, 82, 72, 72], "order": "latest",
        })
        assert filtered["computed_scope"]["actual_computed_region_native_xywh"] == [0, 0, 640, 360]
        rows = filtered["candidates"]["items"]
        assert len(rows) >= 2 and rows[0]["pts"] > rows[-1]["pts"]
        assert all(b[0] < 80 for row in rows for b in row["regions_analysis_xywh"])
        target = rows[0]
        address = target["source_address"]
        assert address["source_sha256"] == source["sha256"]
        assert address["comparison_pts"] and address["evidence_roots"]
        assert target["original"] == {"status": "not_delivered"}
        q["filtered_reverse"] = same_payload(filtered, root, media)
        nav = output["navigation"]
        amr, images, _ = checked(mcp, "amr_scope", {"bounds_pts": address["amr_bounds_pts"],
                            "roi": target["regions_native_xywh"][0], "level": "nested"})
        assert not images and amr["amr"]["bounds_pts"] == address["amr_bounds_pts"]
        nav["amr"] = same_payload(amr, root, media)
        original, png, _ = checked(mcp, "delivery_request", {"pts": [target["pts"]], "reason": "Inspect exact source candidate"})
        assert len(png) == 1
        after, images, _ = checked(mcp, "observation_query", {"dimensions": ["D1"], "relations": [],
                                                            "bounds_pts": [target["pts"]]*2})
        assert not images
        delivered = after["candidates"]["items"][0]["original"]
        assert delivered["status"] == "delivered" and delivered["attachment_sha256"] == png[0], (delivered, png, original, target["pts"])
        nav["received_original"] = {"wire": original, "sha256": png[0], "receipt": delivered}
        verified, images, _ = checked(mcp, "claim_verify", {"evidence_ids": [delivered["evidence_id"]]})
        assert not images and verified["items"][0]["integrity"] == "verified"
        assert verified["items"][0]["redecoded_sha256"] == delivered["png_sha256"]
        nav["claim_verify"] = same_payload(verified, root, media)
        other = address["comparison_pts"][0]
        figure, images, _ = checked(mcp, "relation_figure2", {"pts": target["pts"], "incremental": True,
                                "context_pts": [other], "regions_native": target["regions_native_xywh"]})
        assert not images and figure["index_layer"] == "session_incremental"
        nav["relation_figure2"] = same_payload(figure, root, media)
        rect = target["regions_native_xywh"][0]
        compared, images, _ = checked(mcp, "compare_object_views", {"mode": "ab",
            "reference_a": {"pts": pts(2), "native_xywh": rect},
            "reference_b": {"pts": target["pts"], "native_xywh": rect},
            "samples": [{"pts": other, "native_xywh": rect}]})
        assert not images and compared["status"] == "completed"
        nav["compare_ab"] = same_payload(compared, root, media)
        zero, _, _ = checked(mcp, "observation_query", {"dimensions": ["D1"], "relations": [],
                            "known_pts": [pts(x) for x in source["clock_s"]]})
        assert zero["candidates"]["status"] == "zero_candidates"
        assert zero["computed_scope"]["measurements"]["dimensions"]["D1"]["status"] == "computed"
        q["computed_no_candidates"] = same_payload(zero, root, media)
        output["cache"] = cache(root)
    return output


def recover(entry, python, root, media):
    output = {}
    config = {"isi02FeatureStorage": "zlib"}
    for arm in ["corrupted", "clean"]:
        work = root / arm
        work.mkdir()
        with prior.product(entry, python, work, [media.parent], config) as (mcp, _):
            opened(mcp, media)
            checked(mcp, "catalog_search", {"dimension": "D2"})
            paths = list((work / "cache").rglob("*-motion.zlib"))
            assert len(paths) == 1
            if arm == "corrupted":
                paths[0].write_bytes(b"invalid feature record")
            value, _, timing = checked(mcp, "catalog_search", {"dimension": "D4"})
            features = [row for p in (work / "cache").rglob("window-features.json") for row in prior.load(p)]
            output[arm] = {"response": same_payload(value, work, media), "timing": timing, "feature_events": features}
    assert output["corrupted"]["response"] == output["clean"]["response"]
    assert any(row["status"] == "recovered" for row in output["corrupted"]["feature_events"])
    assert any(row["status"] == "hit" for row in output["clean"]["feature_events"])
    return output


def fallback_recheck(entry, python, root):
    video = root / "static.mp4"
    source = make_media(video, static=True)
    with prior.product(entry, python, root, [root]) as (mcp, _):
        opened(mcp, video)
        view, data, _ = trigger(mcp, root)
        fallback = data["candidates"][0]
        assert fallback["trigger_kind"] == "no_frozen_visual_trigger"
        response, no_images, _ = checked(mcp, "change_recheck", {"trigger_result_ref": view["result_ref"],
                                "trigger_id": fallback["id"], "start": 4, "end": 8, "fps": 5})
        assert not no_images
        result = stored(root, response)
        assert result["recheck"]["result"] == "remains_unknown" and result["actual_source_pts"]
        return {"source": source, "response": same_payload(result, root, video)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entry", type=lambda p: Path(p).resolve(), required=True)
    parser.add_argument("--python", type=lambda p: Path(p).absolute(), required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="isi02-contract-") as temp:
        root = Path(temp)
        media = root / "vfr_h264.mp4"
        source = make_media(media)
        for directory in ("roi", "contracts", "recovery", "fallback"):
            (root / directory).mkdir()
        roi = roi_control(args.entry, args.python, root / "roi", media)
        assert roi["control"] == "two_regions" and not roi["out_of_roi_leak"]
        data = {"source": source, "corrected_roi": roi, "contracts": exercise(args.entry, args.python, root / "contracts", media, source),
                "feature_recovery": recover(args.entry, args.python, root / "recovery", media),
                "fallback_recheck": fallback_recheck(args.entry, args.python, root / "fallback")}
    prior.dump(args.out, data)


if __name__ == "__main__":
    main()
