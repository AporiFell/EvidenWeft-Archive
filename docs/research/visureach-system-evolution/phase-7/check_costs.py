"""Recompute the phase 7 budget from the private judge report. Standard library only."""
import json
from math import isfinite
from pathlib import Path
from statistics import median
import sys

ARMS = ('audit','candidate')
MODES = ('direct','stop','full')
CACHES = ('empty','restart')
METRICS = ('image_ms','proof_ms','total_ms','cpu_ms','rss_kib','launches','cache_bytes')


def labels():
    for i in range(1,5):
        for mode in MODES:
            for arm in ARMS[::1 if i%2 else -1]:
                for cache in CACHES:
                    yield f'P-{i}-{mode}-{arm}-{cache}'
    for arm in (*ARMS,'rc5'):
        for name in ('H2a','H2b'):
            yield name+'-'+arm
        if arm == 'rc5':
            continue
        yield 'negative-'+arm
        for letter in 'abcd':
            for mode in ('stop','full'):
                yield f'H3{letter}-{arm}-{mode}'
        for name in ('H4','H4plain','H5','cancel'):
            yield name+'-'+arm
        for i in range(4):
            yield f'change-{arm}-{i}'
    for i in range(4):
        yield f'switch-{i}'
    for i in range(2):
        yield f'owner-{i}'


def check(report):
    assert __debug__ and not report['development']
    assert report['lock']=='0aa6fa4cf3125afc9242a0d379adc0dd9a662dd25c1faf910fdcc39babd91c8f'
    assert [report['packages'][a]['tgz_sha256'] for a in ARMS]==[
        '79304613ab6b1dd1c7c0065fd49dcb7e34fc5d1da35e9e9e7ef7d207cdf7b85f',
        '30a5f45aa456215ae6fcab6b396b39b1a29d9c8449dc49f21556e15df411fbed']
    assert all(report['packages'][a]['matches_phase6'] for a in ARMS)
    assert not report['failures'] and sum(report['checks'].values())==94 and report['slots']==296
    assert [label for label,_ in report['costs']]==list(labels())
    costs = {}
    for label,row in report['costs']:
        row = dict(row)
        assert set(row)==set(METRICS)
        counts = row['launches']
        assert counts['node']==1 and counts.keys() <= {'node','ffprobe','ffmpeg','python','tesseract'}
        assert all(type(x) is int and x>0 for x in counts.values())
        row['launches'] = sum(counts.values())
        assert all(x is None or (type(x) in (int,float) and isfinite(x) and x>0) for x in row.values())
        if label.startswith('P-') or row['image_ms'] is not None:
            assert 0<row['image_ms']<=row['proof_ms']<=row['total_ms']
        else:
            assert row['proof_ms'] is None
        costs[label] = row
    results = {}
    for mode in MODES:
        for cache in CACHES:
            rows = [[costs[f'P-{i}-{mode}-{arm}-{cache}'] for i in range(1,5)] for arm in ARMS]
            a,b = [{k:median(row[k] for row in group) for k in METRICS} for group in rows]
            times = [[r['total_ms'] for r in group] for group in rows]
            wins = sum(y<x for x,y in zip(*times,strict=True))
            delta = b['total_ms']-a['total_ms']
            limits = dict(rss=b['rss_kib']<=a['rss_kib']*1.15,
                          cache=b['cache_bytes']<=a['cache_bytes']*1.05,
                          launches=all(y['launches']<=x['launches'] for x,y in zip(*rows,strict=True)))
            if mode=='direct':
                limits.update(direct=delta<=50)
            else:
                limits.update(elapsed=b['total_ms']<=.95*a['total_ms'],wins=wins>=3,
                              **{k:b[k]<=a[k] for k in ('image_ms','proof_ms','cpu_ms')})
            results[mode+'-'+cache] = dict(audit=a,candidate=b,total_ms_by_round=times,wins=wins,
                delta_ms=round(delta,3),saving_pct=round(-delta/a['total_ms']*100,2),
                failed=[k for k,v in limits.items() if not v])
    return results


if __name__=='__main__':
    results = check(json.loads(Path(sys.argv[1]).read_text()))
    print(json.dumps(results,indent=2))
    if any(item['failed'] for item in results.values()):
        print('HOLD',file=sys.stderr)
        sys.exit(2)
