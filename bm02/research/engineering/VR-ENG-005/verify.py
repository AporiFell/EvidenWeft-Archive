"""Verify frozen host installation, trace parity, and uncompressed wire totals."""
import argparse
from collections import Counter
import json
from pathlib import Path
import subprocess

from capture import sha, wire


def verify_install(work):
    lock = json.loads((work/"input/cp04-lock.json").read_bytes())
    pkgs = work/"host/node_modules/@deepseek-ai"
    manifests = {}
    for name, expected in lock["host_packages"].items():
        data = (pkgs/name/"package.json").read_bytes()
        assert sha(data) == expected["manifest_sha256"], name
        manifests[name] = {"sha256": sha(data), "version": json.loads(data)["version"]}
    cli = sha((pkgs/"dsh/lib/bin.js").read_bytes())
    assert cli == lock["host_binaries"]["cli"]["sha256"]
    product = {}
    for name, repo in (("visureach","visureach"),("evidenweft","ew-baseline"),("prediloom","pl")):
        actual = subprocess.check_output(["git","-C",str(work/repo),"rev-parse","HEAD"],text=True).strip()
        assert actual == lock["repositories"][name]["commit"]
        product[name] = actual
    return {"host_package_manifests":manifests, "cli_sha256":cli, "product":product,
            "dependency_lock_sha256":sha((work/"host/package-lock.json").read_bytes()),
            "node_version":subprocess.check_output(["node","--version"],text=True).strip(),
            "node_binary_sha256":sha(Path(subprocess.check_output(["node","-p","process.execPath"],text=True).strip()).read_bytes())}


def report(rep):
    rows = rep["next_requests"]
    tools = rep["tools"]
    baseline = sum(r["bytes"] for r in rows)
    # The first message body is sent verbatim; account for its bootstrap acknowledgement.
    bootstrap_ack = len(wire({"session":rep["case"],"accepted_sha256":rows[0]["body_sha256"]}))
    net = sum(r["net_saved_bytes"] for r in rows) - bootstrap_ack
    assert len(rows)==len(tools)+1
    assert rep["external_requests"]==0 and rep["model_tokens"] is None
    assert rep["turn_end"]=="completed" and not rep["tool_errors"]
    assert len(rep["guard"])==2
    assert all(r["net_saved_bytes"]==r["bytes"]-r["offline_packed_bytes"]-r["offline_ack_bytes"] for r in rows)
    assert rep["reference_controls"]["restart_with_current_ack"]["fallback"] is False
    assert all(r["fallback"] for key,r in rep["reference_controls"].items() if key!="restart_with_current_ack")
    counts = Counter(img["byte_repeat_classification"] for tool in tools for img in tool["delivery_checks"])
    image_count = sum(counts.values())
    assert image_count == rep["historical_reported_images"]
    assert len({row["file_id"] for row in rep["file_uploads_by_hash"]}) == rep["file_uploads"]
    passed = [r for r in rows[1:] if r["net_saved_bytes"]>=64*1024 and r["net_saved_pct"]>=5]
    return {
        "trace":rep["case"],"requests":len(rows),"tool_calls":len(tools),
        "original_attachment_count":image_count,"historical_reported_images":rep["historical_reported_images"],
        "original_attachment_bytes_repeat_classes":dict(counts),
        "unique_file_uploads":rep["file_uploads"],"total_file_upload_body_bytes":rep["file_upload_wire_body_bytes"],
        "first_request_bytes":rows[0]["bytes"],"final_next_request_bytes":rows[-1]["bytes"],
        "final_next_request_net_saved_bytes":rows[-1]["net_saved_bytes"],"final_next_request_net_saved_pct":rows[-1]["net_saved_pct"],
        "max_single_request_net_saved_bytes":max(row["net_saved_bytes"] for row in rows),
        "threshold_passed_requests":[row["request"] for row in passed],
        "cumulative_messages_bytes":baseline,"cumulative_net_saved_bytes":net,
        "cumulative_net_saved_pct":round(100*net/baseline,4),"bootstrap_ack_bytes":bootstrap_ack,
        "cumulative_http_body_bytes_including_files":baseline+rep["file_upload_wire_body_bytes"],
        "offline_total_codec_wall_s":round(sum(row["offline_codec_wall_s"] for row in rows),5),
        **{key:rep[key] for key in ("host_wall_s","host_cpu_s","host_wait_peak_rss_kib",
                                   "sdk_home_files_bytes","host_data_files_bytes","product_cache_files_bytes")},
    }


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("results",nargs="?",type=Path,default=Path(__file__).with_name("results"))
    p.add_argument("--verify-install",type=Path)
    args=p.parse_args()
    if args.verify_install:
        print(json.dumps(verify_install(args.verify_install),indent=2))
        return
    runs = [report(json.loads((args.results/f"{task}.json").read_bytes())) for task in ("t01","t02","t12")]
    print(json.dumps({"traces":runs, "actual_host_request_threshold_trajectories":sum(bool(r["threshold_passed_requests"]) for r in runs),
                      "paired_end_to_end_resource_delta":None,"model_tokens":None},indent=2))


if __name__=="__main__":
    main()
