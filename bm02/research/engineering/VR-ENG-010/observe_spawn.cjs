// Instrument only the real MCP Node process's direct spawns. Keep command arguments local.
const childProcess = require('node:child_process');
const { syncBuiltinESMExports } = require('node:module');
const { appendFileSync } = require('node:fs');
const { basename } = require('node:path');

const log = process.env.VR010_SPAWN_LOG;
const spawn = childProcess.spawn;
let failed = false;
if (log) {
  childProcess.spawn = function (command, argv, options) {
    const program = basename(command);
    const filter = Array.isArray(argv) && argv[argv.indexOf('-vf') + 1] || '';
    const indices = program === 'ffmpeg' ? [...filter.matchAll(/eq\(n\\,(\d+)\)/g)].map(x => Number(x[1])) : [];
    const isNative = indices.length > 0 && argv.at(-1).endsWith('.png') && filter.endsWith('format=rgb24');
    const batch = isNative && indices.length > 1;
    const inject = process.env.VR010_FAIL_FIRST_BATCH === '1' && batch && !failed;
    if (inject) failed = true;
    const start = process.hrtime.bigint();
    const processHandle = inject ? spawn(process.execPath, ['-e', 'process.exit(47)'], options) : spawn(command, argv, options);
    processHandle.on('close', (code, signal) => {
      const line = {program, elapsed_ns: Number(process.hrtime.bigint() - start), code, signal,
        kind: isNative ? (batch ? 'native_batch' : 'native_single') : 'other', indices, injected_failure: inject};
      appendFileSync(log, JSON.stringify(line) + '\n');
    });
    return processHandle;
  };
  syncBuiltinESMExports();
}
