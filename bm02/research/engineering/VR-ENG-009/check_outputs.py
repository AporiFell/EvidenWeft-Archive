"""Validate frozen MCP capture evidence and an isolated foreground function against its baseline."""
import argparse
import ast
import json
from pathlib import Path
import sys
from unittest.mock import patch

from residual import HERE, SOURCE, frozen_expression

sys.path.insert(0, str(HERE.parent / 'VR-ENG-007'))
import bitwise
import verify


def foreground(repo):
    base = bitwise.foreground(repo)
    from if16_research import nominate

    tree = ast.parse((repo / SOURCE).read_bytes())
    func, = (node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'foreground')
    body = next(node for node in func.body if isinstance(node, ast.For)).body
    _, index, _ = frozen_expression(repo)
    assert ast.unparse(body[index]) == 'residual = np.max(np.abs(colors[i] - bg), axis=2)'
    body[index:index + 1] = ast.parse('delta = colors[i] - bg\nnp.abs(delta, out=delta)\nresidual = np.max(delta, axis=2)\ndel delta').body
    func.name = '_residual_foreground_diagnostic'
    namespace = {}
    exec(compile(ast.fix_missing_locations(ast.Module(body=[func], type_ignores=[])), '<isolated residual>', 'exec'),
         vars(nominate), namespace)
    with patch.object(nominate, 'foreground', namespace[func.name]):
        trial = bitwise.foreground(repo)
    return {'match': trial == base, 'baseline': base, 'diagnostic': trial}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture', type=Path)
    parser.add_argument('repo', type=lambda item: Path(item).resolve())
    args = parser.parse_args()
    old = HERE.parent / 'VR-ENG-007/results'
    m08 = verify.read_json(args.capture / 'M08-entry.json')
    verify.check_parity(verify.read_json(old / 'baseline-ab.json'), m08)
    m03 = verify.fixture_parity(verify.read_json(old / 'fixture-baseline.json'), verify.read_json(args.capture / 'M03-entry.json'))
    result = {'frozen_product_capture': {'M08': {'checked_originals': len(m08['source_rgb']),
                                                 'historical_errors': [row['event'] for row in m08['rows'] if row['error']],
                                                 'matches_previous_baseline': True}, 'M03': m03},
              'isolated_foreground': foreground(args.repo)}
    assert result['isolated_foreground']['match']
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
