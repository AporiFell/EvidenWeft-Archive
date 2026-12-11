"""Verify captured source delivery and compare isolated foreground output semantics."""
import argparse
import ast
import importlib.util
import json
from pathlib import Path
import sys
from unittest.mock import patch

HERE = Path(__file__).resolve().parent


def load_tool(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def foreground_control(repo, prior):
    original = prior.foreground(repo)
    sys.path.insert(0, str(repo / prior.VENDOR))
    from if16_research import nominate

    tree = ast.parse((repo / prior.MODULE).read_bytes())
    function, = (node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'foreground')
    median, = (node for node in ast.walk(function) if isinstance(node, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == 'bg' for t in node.targets))
    assert ast.unparse(median.value) == 'np.median(np.stack([im for im, _ in warps]), axis=0)'
    median.value = ast.parse('np.median(np.ascontiguousarray(np.stack([im for im, _ in warps], axis=-1)), axis=-1)', mode='eval').body
    function.name = '_layout_diagnostic_foreground'
    scope = {}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[])), '<isolated layout diagnostic>', 'exec'),
         vars(nominate), scope)
    with patch.object(nominate, 'foreground', scope[function.name]):
        experimental = prior.foreground(repo)
    return {'reference': original, 'layout_diagnostic': experimental, 'match': original == experimental}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('repo', type=lambda value: Path(value).resolve())
    args = parser.parse_args()
    prior_path = HERE.parent / 'VR-ENG-007'
    numeric = load_tool(prior_path / 'bitwise.py', 'vr007_numeric')
    verifier = load_tool(prior_path / 'verify.py', 'vr007_verify')
    past_m08 = verifier.read_json(prior_path / 'results/baseline-ab.json')
    m08 = verifier.read_json(args.capture / 'M08-entry.json')
    verifier.check_parity(past_m08, m08)
    past_m03 = verifier.read_json(prior_path / 'results/fixture-baseline.json')
    m03 = verifier.read_json(args.capture / 'M03-entry.json')
    result = {'capture_baseline_matches_archived_baseline': {
        'M08': {'native_and_transport_images': len(m08['source_rgb']), 'past_errors': [r['event'] for r in m08['rows'] if r['error']], 'parity': True},
        'M03': verifier.fixture_parity(past_m03, m03),
    }, 'isolated_foreground': foreground_control(args.repo, numeric)}
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
