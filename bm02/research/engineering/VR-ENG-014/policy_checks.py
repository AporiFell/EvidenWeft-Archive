"""Exercise cgroup reader inputs with ordinary temporary files, never real controls."""
from argparse import ArgumentParser
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('module',type=Path)
    args=parser.parse_args()
    spec=spec_from_file_location('vr014_window_budget',args.module)
    budget=module_from_spec(spec)
    spec.loader.exec_module(budget)
    with TemporaryDirectory(prefix='vr014-policy-') as temp:
        work=Path(temp)
        root=work/'cgroup'
        group=root/'tenant'/'child'
        group.mkdir(parents=True)
        mount=work/'mountinfo'
        mount.write_text(f'1 0 0:1 / {root} ro - cgroup2 cgroup2 rw\n')
        membership=work/'membership'
        membership.write_text('0::/tenant/child\n')
        paths={str(Path('/sys/fs/cgroup')):root,'/proc/self/mountinfo':mount,'/proc/self/cgroup':membership}
        groups={root:(100,'max','max'),root/'tenant':(650,'1000','900'),group:(70,'500','max')}
        for directory,(used,hard,soft) in groups.items():
            (directory/'memory.current').write_text(str(used))
            (directory/'memory.max').write_text(hard)
            (directory/'memory.high').write_text(soft)
        with patch.object(budget,'Path',side_effect=lambda p:paths[str(p)]):
            parent_bound=budget.cgroup_memory_headroom()
            assert parent_bound==250
            (group/'memory.high').write_text('60')
            over_high=budget.cgroup_memory_headroom()
            assert over_high==0
            (group/'memory.high').write_text('invalid')
            malformed=budget.cgroup_memory_headroom()
            assert malformed is None
            for directory in groups:
                for name in ('memory.max','memory.high'):
                    (directory/name).write_text('max')
            unbounded=budget.cgroup_memory_headroom()
            assert unbounded is None
            membership.write_text('0::/../outside\n')
            unexpected_scope=budget.cgroup_memory_headroom()
            assert unexpected_scope is None
        pixel_budget=budget.d5_parallel_budget({0:range(300),1:range(299)},(320,180),False)
        assert pixel_budget==1334217984
    print(json.dumps({'mocked_reader_controls':{'tightest_visible_parent_bytes':parent_bound,
        'over_soft_limit_bytes':over_high,'malformed':malformed,'unbounded':unbounded,
        'unexpected_membership':unexpected_scope},'fixture_estimate_bytes':pixel_budget},indent=2))


if __name__=='__main__':
    main()
