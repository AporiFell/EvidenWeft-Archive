"""Compare D5 nonempty candidate semantics and original evidence through static MCP."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys
from tempfile import TemporaryDirectory

PUBLIC = {
    "M03": "37a2d7874f1f0a409b982c28f66f0e1f61e57c4577e66963dede137494de36f2",
    "M04": "7d051baac850663a6dadbdb4d30cb3ce1d0ce1c71498e23da8854ba8eae9f035",
    "M05": "ed70378370061851906b8f4040b25470489888ebecfb8a60a98ba0b4affa6988",
}


def normalize(value, root, media, evid):
    if isinstance(value,str):
        value=value.replace(str(media),"<source>").replace(str(root),"<run>")
        return re.sub(r"\bev-[a-f0-9]+\b",lambda m: f"<original@{evid[m[0]]}>",value)
    if isinstance(value,list):
        return [normalize(x,root,media,evid) for x in value]
    if isinstance(value,dict):
        return {k:normalize(v,root,media,evid) for k,v in value.items()}
    return value


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("work","plugin","media","out"):
        parser.add_argument("--"+name,required=True,type=lambda s:Path(s).resolve())
    parser.add_argument("--fixture",required=True,choices=(*PUBLIC,"generated"))
    args=parser.parse_args()
    sys.path[:0]=[str(args.work/"inputs/bm01/research/isi-02/tools"),
                  str(Path(__file__).resolve().parents[1]/"VR-ENG-001")]
    import telemetry
    from source_check import check_native_pixels
    prior=telemetry.prior
    sha=hashlib.sha256(args.media.read_bytes()).hexdigest()
    if args.fixture in PUBLIC:
        assert sha==PUBLIC[args.fixture]
    config={"evidenweftPath":str(args.work/"ew-baseline"),"prediloomPath":str(args.work/"pl"),
            "isi02FeatureStorage":"zlib","isi02LazyTriggerRasters":True,"unobservedAxis":True}
    query={"goal":"Locate measured conflicts and preserve unknowns.", "dimensions":["D5"],"page_size":24}
    evidence={}
    result={"fixture":args.fixture,"media_sha256":sha,"steps":{}}
    with TemporaryDirectory(prefix="vr007-fixture-") as temp:
        root=Path(temp)
        with prior.product(args.plugin/"video_observer_offline060/mcp_stdio.js",args.work/".venv/bin/python",
                           root,[args.media.parent],config) as (mcp,_):
            def invoke(label,name,params):
                error,text,images,timing=telemetry.run_call(mcp,name,params)
                assert not error,(name,text)
                pts_refs=[(int(pts),ref) for pts,ref in prior.FRAME_LINE.findall(text)]
                for pts,ref in pts_refs:
                    evidence[ref]=pts
                result["steps"][label]={"image_sha256":images,"pts":[pts for pts,_ in pts_refs],
                                        "timing":timing,"error":error}
                value=prior.decoded(text)
                if name=="observation_query":
                    assert value["query_understanding"]["mapped_dimensions"]==["D5"]
                    result["steps"][label]["semantics"]=normalize(value,root,args.media,evidence)
                return value

            invoke("open","video_open",{"path":str(args.media)})
            invoke("goal","observation_goal",{"goal":"Inspect evidence for visible conflicts and comparable frames. Preserve unknowns."})
            lookup=invoke("lookup_before","observation_query",query | {"lookup_only":True})
            assert lookup["computed_scope"]["measurements"]["dimensions"]["D5"]["status"]=="uncomputed"
            cold=invoke("query","observation_query",query)
            assert cold["computed_scope"]["measurements"]["dimensions"]["D5"]["status"]=="computed"
            result["candidates"]=cold["candidates"]["total_matching"]
            probe=invoke("reversed_rank","observation_query",query | {"order":"latest"})
            early_pts=[row["pts"] for row in cold["candidates"]["items"]]
            late_pts=[row["pts"] for row in probe["candidates"]["items"]]
            assert early_pts==sorted(early_pts) and late_pts==sorted(late_pts,reverse=True)
            if early_pts:
                target=[early_pts[0]]
                if late_pts[0]!=early_pts[0]:
                    target.append(late_pts[0])
                invoke("originals","delivery_request",{"pts":target,"reason":"Inspect nominated original frames."})
                assert result["steps"]["originals"]["pts"]==target
                invoke("query_after_delivery","observation_query",query)
        cache=root/"cache"
        files=list(cache.glob("**/requests/*/catalog.json"))
        assert len(files)==1
        doc=normalize(prior.load(files[0]),root,args.media,evidence)
        result.update(full_catalogue_digest=telemetry.digest(doc),
                      full_catalogue_pts=[f["pts"] for f in doc["frames"]],
                      full_catalogue_roles=[(f["pts"],[(n["role"],n.get("alternative_explanations"))
                                                       for n in f["nominations"]]) for f in doc["frames"]])
        if evidence:
            result["native"]=sorted((p.stem,prior.sha(p.read_bytes())) for p in cache.rglob("native/frame_*.png"))
            result["independent_rgb"]=check_native_pixels(cache,args.media)
            assert result["independent_rgb"] and all(r["equal"] for r in result["independent_rgb"])
        prior.dump(args.out,result)


if __name__=="__main__":
    main()
