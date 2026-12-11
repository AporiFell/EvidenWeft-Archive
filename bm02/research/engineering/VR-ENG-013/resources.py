"""Record Linux cgroup limits and a separately measured aggregate array-copy proxy."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
from statistics import median
from threading import Barrier
from time import perf_counter

import cv2
import numpy as np


def proxy(workers):
    # Each unit has its own buffers, with a combined footprint larger than LLC.
    barrier = Barrier(workers)
    bytes_per_array = 96 * 1048576
    copies = 12

    def worker():
        source = np.ones(bytes_per_array,dtype=np.uint8)
        destination = np.zeros_like(source)
        barrier.wait()
        start = perf_counter()
        for _ in range(copies):
            np.copyto(destination,source)
        elapsed = perf_counter()-start
        assert destination[0]==destination[-1]==1
        return elapsed

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(worker) for _ in range(workers)]
        wall = max(f.result() for f in futures)
    return {'wall_s':wall,'workers':workers,'copies_per_worker':copies,
            'bytes_per_array':bytes_per_array,
            'logical_read_plus_write_GBps':workers*bytes_per_array*copies*2/1e9/wall}


def main():
    cgroup = Path('/sys/fs/cgroup')
    environment = {name:(cgroup/name).read_text().strip() for name in ('cpu.max','cpuset.cpus.effective','memory.max','memory.current')}
    cv2.setNumThreads(1)
    rows = [proxy(workers) for workers in (1,2,2,1)]
    rates = {str(workers):median(row['logical_read_plus_write_GBps'] for row in rows if row['workers']==workers) for workers in (1,2)}
    print(json.dumps({'cgroup':environment,'logical_cpu_affinity':sorted(os.sched_getaffinity(0)),
                      'opencv_threads_in_worker':cv2.getNumThreads(),'opencv':cv2.__version__,
                      'separate_copy_proxy':rows,'proxy_median_GBps':rates},indent=2))


if __name__=='__main__':
    main()
