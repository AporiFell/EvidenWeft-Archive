"""Measure and verify the captured D5 registration dependency graphs."""
from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
import os
from pathlib import Path
import platform
import statistics
import subprocess
import sys
from time import perf_counter_ns, process_time_ns

import cv2
import numpy as np

from phase_graph import Scope, run_window

HERE = Path(__file__).resolve().parent
ORDERS = (('native','prepared','spectrum'), ('spectrum','prepared','native'))
BOUND_ORDERS = (('repeat','unique'), ('unique','repeat'))


def read(path):
    return json.loads(Path(path).read_bytes())


def captured(directory):
    windows = [json.loads(line) for line in (directory/'capture.jsonl').read_text().splitlines()]
    return [(w, np.load(directory/f"{w['window']:02}.npy", allow_pickle=False)) for w in windows]


def edge_rows(window):
    return [tuple(edge[:2]) for edge in window['edges']]


def digest(value):
    return sha256(json.dumps(value, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def rss():
    return {key:int(line.split()[1])*1024 for line in Path('/proc/self/status').read_text().splitlines()
            if (key:=line.split(':',1)[0]) in ('VmRSS','VmHWM')}


def profile_worker(directory, arm):
    windows = captured(directory)
    cv2.setNumThreads(1)
    before = rss()
    records = []
    for window, gray in windows:
        assert window['cv2_threads'] == 1
        edges = edge_rows(window)
        wall, cpu = perf_counter_ns(), process_time_ns()
        cost = run_window(gray, edges, window['cfg'], arm, ignore)
        records.append({'window':window['window'], 'cpu_ns':process_time_ns()-cpu,
                        'wall_ns':perf_counter_ns()-wall, **cost})
    return {'arm':arm,'windows':records,'rss_before':before,'rss_after':rss()}


def ignore(*_):
    return None


def bound_worker(directory, representation, use):
    windows = captured(directory)
    cv2.setNumThreads(1)
    records = []
    for window, gray in windows:
        scope = Scope(gray.shape[1:])
        prepare = scope.prepare if representation == 'prepared' else scope.spectrum
        sequence = [index for pair in edge_rows(window) for index in pair]
        nodes = sequence if use == 'repeat' else list(dict.fromkeys(sequence))
        wall, cpu = perf_counter_ns(), process_time_ns()
        for index in nodes:
            prepare(gray[index])
        records.append({'window':window['window'],'calls':len(nodes),'cpu_ns':process_time_ns()-cpu,
                        'wall_ns':perf_counter_ns()-wall})
    return {'representation':representation,'use':use,'windows':records}


def parity(directory):
    cv2.setNumThreads(1)
    records = []
    for window, input_gray in captured(directory):
        assert window['gray_sha256'] == sha256(input_gray.tobytes()).hexdigest()
        assert window['shape'] == list(input_gray.shape) and window['dtype'] == str(input_gray.dtype)
        count = len(window['nodes'])
        radius = window['cfg']['neighbor_offset']
        edges = edge_rows(window)
        expected_edges = [(ref,target) for target,node in enumerate(window['nodes']) if node['sharpness'] >= 8
                          for ref in range(max(0,target-radius),min(count,target+radius+1)) if ref != target]
        assert edges == expected_edges
        assert len(edges) == len(set(edges))
        expected = [edge[:5] for edge in window['edges']]
        roles = Counter(index for edge in edges for index in edge)
        node_bytes = input_gray.shape[1]*input_gray.shape[2]*4
        assert len({node['id'] for node in window['nodes']}) == count
        active = {'window':window['window'],'frames':count,'support_pts':[window['nodes'][0]['pts'],window['nodes'][-1]['pts']],
                  'frame_nodes_used':len(roles),'edges':len(edges),'ordered_edge_sha256':digest(expected),
                  'node_key_sha256':digest(window['nodes']), 'accepted_edges':sum(row[4] is not None for row in expected),
                  'rejected_edges':sum(row[4] is None for row in expected),
                  'uses_histogram':dict(Counter(str(c) for c in roles.values())),
                  'captured_registration_wall_ns':sum(edge[5] for edge in window['edges']),
                  'foreground_sha256':window['foreground_sha256'],'state_counts':dict(Counter(window['foreground_states'])),
                  'node_payload_bytes':node_bytes,'whole_window_node_payload_bytes':node_bytes*len(roles),'variants':{}}
        for arm in ORDERS[0]:
            actual = []

            def record(ref, target, offset, quality, matrix):
                actual.append([ref,target,[float(x).hex() for x in offset],float(quality).hex(),
                               None if matrix is None else matrix.tobytes().hex()])

            info = run_window(input_gray, edges, window['cfg'], arm, record)
            mismatches = [(a,b) for a,b in zip(expected,actual,strict=True) if a!=b]
            active['variants'][arm] = {**info,'peak_node_payload_bytes':info['peak_nodes']*node_bytes,
                                       'raw_edge_mismatches':len(mismatches), 'gate_decision_mismatches':sum((a[4] is None)!=(b[4] is None) for a,b in mismatches),
                                       'matrix_mismatches':sum(a[4]!=b[4] for a,b in mismatches),
                                       'mismatch_examples':mismatches[:3], 'actual_edge_sha256':digest(actual)}
        assert window['gray_sha256'] == sha256(input_gray.tobytes()).hexdigest()
        records.append(active)
    return records


def run_capture(capture):
    affinity = min(os.sched_getaffinity(0))

    def invoke(mode, *args):
        cmd = [sys.executable, '-B', str(HERE/'measure.py'), mode, *map(str,args)]
        return json.loads(subprocess.check_output(cmd, preexec_fn=lambda:os.sched_setaffinity(0,{affinity})))

    result = {}
    for material in ('M08','M03'):
        directory = capture/material
        pairs = []
        for order in ORDERS:
            arms = {arm:invoke('timed',directory,arm) for arm in order}
            print(material,list(order),{arm:round(sum(x['wall_ns'] for x in a['windows'])/1e9,4) for arm,a in arms.items()},file=sys.stderr,flush=True)
            pairs.append({'order':order,'trials':arms})
        ceilings = {representation:[{'order':order,'trials':{use:invoke('ceiling',directory,representation,use) for use in order}}
                                    for order in BOUND_ORDERS] for representation in ('prepared','spectrum')}
        result[material] = {'decisions':invoke('parity',directory), 'pairs':pairs,'ceiling':ceilings}
    return {'materials':result,'runtime':{'python':platform.python_version(),'numpy':np.__version__, 'opencv':cv2.__version__,
            'opencv_build_sha256':sha256(cv2.getBuildInformation().encode()).hexdigest(), 'cv_threads':1,
            'affinity_logical_cpu':affinity, 'kernel':platform.release(),
            'cgroup_cpu_limit':Path('/sys/fs/cgroup/cpu.max').read_text().strip(),
            'cpu_model':next(line.split(':',1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name'))}}


def verify_capture(capture):
    path = HERE.parent/'VR-ENG-007/verify.py'
    spec = spec_from_file_location('vr007_verify',path)
    old = module_from_spec(spec)
    spec.loader.exec_module(old)
    frozen = path.parent/'results'
    prior, observed = read(frozen/'baseline-ab.json'), read(capture/'M08-entry.json')
    old.check_parity(prior,observed)
    m03=old.fixture_parity(read(frozen/'fixture-baseline.json'),read(capture/'M03-entry.json'))
    d5 = old.at(observed,37)
    return {'M08':{'frozen_product_parity':True, 'native_images':len(observed['source_rgb']),
                   'historical_errors':[r['event'] for r in observed['rows'] if r['error']],
                   'traced_d5_wall_s_excluded_from_effect_size':d5['wall_s'],'scope_cache':d5['cache_after']},'M03':m03}


def summarize(raw):
    old = read(HERE.parent/'VR-ENG-006/results/summary.json')['cases']['history']['runs']
    prior_prefix = [old[k]['prefix_wall_s_through_37'] for k in ('a','b')]
    prior_d5 = [old[k]['event_37']['wall_s'] for k in ('a','b')]
    gate_s = max(3.5,0.05*min(prior_prefix),0.05*min(prior_d5))
    result = {}
    for material,item in raw['materials'].items():
        decisions = item['decisions']
        walls = [{arm:{'wall_s':sum(x['wall_ns'] for x in a['windows'])/1e9,
                       'cpu_s':sum(x['cpu_ns'] for x in a['windows'])/1e9,
                       'peak_rss_bytes':a['rss_after']['VmHWM'],
                       'peak_minus_input_rss_bytes':a['rss_after']['VmHWM']-a['rss_before']['VmRSS']}
                  for arm,a in pair['trials'].items()} for pair in item['pairs']]
        net_gains = {arm:[row['native']['wall_s']-row[arm]['wall_s'] for row in walls] for arm in ('prepared','spectrum')}
        bounds = {representation:[{use:sum(w['wall_ns'] for w in a['windows'])/1e9 for use,a in pair['trials'].items()}
                                  for pair in trials] for representation,trials in item['ceiling'].items()}
        result[material] = {'windows':len(decisions),'frames':sum(w['frames'] for w in decisions),
                            'edges':sum(w['edges'] for w in decisions),'rejected_edges':sum(w['rejected_edges'] for w in decisions),
                            'captured_registration_wall_s':sum(w['captured_registration_wall_ns'] for w in decisions)/1e9,
                            'ordered_edge_measurements_match':{arm:all(w['variants'][arm]['raw_edge_mismatches']==0 for w in decisions) for arm in ORDERS[0]},
                            'peak_node_payload_bytes':{arm:max(w['variants'][arm]['peak_node_payload_bytes'] for w in decisions) for arm in ORDERS[0]},
                            'node_misses':{arm:sum(w['variants'][arm]['misses'] for w in decisions) for arm in ORDERS[0]},
                            'whole_window_node_payload_bytes':max(w['whole_window_node_payload_bytes'] for w in decisions),
                            'paired_graph_measurements':walls,'isolated_net_gain_s':net_gains,
                            'stage_screens':bounds,'ideal_preparation_avoided_wall_s':{rep:[p['repeat']-p['unique'] for p in rows] for rep,rows in bounds.items()}}
    passed = [arm for arm in ('prepared','spectrum') if all(gain>=gate_s for gain in result['M08']['isolated_net_gain_s'][arm])
              and all(r['ordered_edge_measurements_match'][arm] and r['peak_node_payload_bytes'][arm]<=8*1048576 for r in result.values())]
    return {'screens':result,'historical_binding_to_d5_reference_s':prior_prefix,'historical_d5_reference_s':prior_d5,
            'optimistic_minimum_screen_gain_s':gate_s, 'variants_clearing_screen':passed}


def main():
    p = ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest='mode',required=True)
    for mode in ('study','parity','timed','ceiling','capture-check','summary'):
        a=sub.add_parser(mode)
        a.add_argument('path',type=Path)
        if mode in ('timed','ceiling'):
            a.add_argument('arm')
        if mode=='ceiling':
            a.add_argument('use',choices=('repeat','unique'))
    args=p.parse_args()
    if args.mode=='study':
        output=run_capture(args.path)
    elif args.mode=='parity':
        output=parity(args.path)
    elif args.mode=='timed':
        output=profile_worker(args.path,args.arm)
    elif args.mode=='ceiling':
        output=bound_worker(args.path,args.arm,args.use)
    elif args.mode=='capture-check':
        output=verify_capture(args.path)
    else:
        output=summarize(read(args.path))
    print(json.dumps(output,indent=2,ensure_ascii=False,allow_nan=False))


if __name__=='__main__':
    main()
