"""Observe D5 boundary ownership and inject one request-local foreground failure."""
import json
import os
from pathlib import Path
import sys
import threading
from time import monotonic_ns


def install(log_path, marker_path, request_path):
    if json.loads(Path(request_path).read_bytes()).get('dimensions') != ['D5']:
        return
    lock = threading.Lock()
    later_window_ready = threading.Event()

    def record(kind, **fields):
        row = {'kind':kind,'at_ns':monotonic_ns(),'pid':os.getpid(),
               'thread':threading.current_thread().name,**fields}
        with lock, open(log_path,'a',encoding='utf-8') as out:
            out.write(json.dumps(row,separators=(',',':'))+'\n')

    def entered(frame, event, _value):
        if event != 'call':
            return None
        code = frame.f_code
        if code.co_name == 'foreground' and code.co_filename.endswith('/if16_research/nominate.py'):
            frames = frame.f_locals['fs']
            pts = frames[0]['pts']
            record('foreground_enter',first_pts=pts,last_pts=frames[-1]['pts'],frames=len(frames))
            if marker_path and pts == 60000:
                try:
                    fd = os.open(marker_path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600)
                except FileExistsError:
                    pass
                else:
                    os.close(fd)
                    if os.environ.get('VR013_HOLD_FAILURE_FOR_LATER') == '1':
                        record('holding_failure_until_later_result',first_pts=pts)
                        if not later_window_ready.wait(timeout=40):
                            raise RuntimeError('VR-ENG-013 control never observed the later result')
                    record('injected_failure',first_pts=pts)
                    raise RuntimeError('VR-ENG-013 injected foreground failure at PTS 60000')

            def completed(_frame, kind, value):
                if kind == 'return':
                    record('foreground_leave',first_pts=pts,returned=value is not None)
                return completed

        elif code.co_name == 'analyze' and code.co_filename.endswith('/evidenweft_runtime/indexing.py'):
            plan = frame.f_locals['plan']
            pts = plan.frames[0]['pts']

            def completed(_frame, kind, value):
                if kind == 'return' and value is not None:
                    record('window_result_ready',first_pts=pts)
                    if pts == 90000:
                        later_window_ready.set()
                return completed

        elif code.co_name == 'write_bytes_atomic' and code.co_filename.endswith('/evidenweft_runtime/demand.py'):
            path = Path(frame.f_locals['path']).name
            if not (path.endswith(('-foreground.zlib','-D5.json')) or path=='complete.json'):
                return None

            def completed(_frame, kind, _value):
                if kind == 'return':
                    record('atomic_writer_return',path=path)
                return completed

        else:
            return None
        frame.f_trace_lines = False
        return completed

    sys.settrace(entered)
    threading.settrace(entered)


log = os.environ.get('VR013_WINDOW_LOG')
if log and sys.argv[0].endswith('ic01_bridge.py') and sys.argv[1:2]==['demand_compute']:
    install(log,os.environ.get('VR013_FAIL_MARKER'),sys.argv[2])
