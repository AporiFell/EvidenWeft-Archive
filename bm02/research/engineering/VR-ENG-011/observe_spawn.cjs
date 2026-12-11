// Record directs spawns and, for the designated control, omit one successful staged PNG.
const cp = require('node:child_process');
const { syncBuiltinESMExports } = require('node:module');
const { appendFileSync, readdirSync, unlinkSync } = require('node:fs');
const { basename, dirname, resolve, sep } = require('node:path');

const log = process.env.VR011_SPAWN_LOG;
const spawn = cp.spawn;
let injected = false;
if (log) {
  cp.spawn = function (command, argv, options) {
    const program = basename(command);
    const filterPosition = Array.isArray(argv) ? argv.indexOf('-vf') : -1;
    const filter = filterPosition >= 0 ? argv[filterPosition + 1] : '';
    const indices = program === 'ffmpeg' ? [...filter.matchAll(/eq\(n\\,(\d+)\)/g)].map(x => Number(x[1])) : [];
    const isNative = indices.length > 0 && argv.at(-1).endsWith('.png') && filter.endsWith('format=rgb24');
    const batch = isNative && indices.length > 1;
    const start = process.hrtime.bigint();
    const child = spawn(command, argv, options);
    child.prependOnceListener('close', (code, signal) => {
      const elapsed_ns = Number(process.hrtime.bigint() - start);
      let omission = null;
      if (process.env.VR011_DROP_STAGED_FRAME === '1' && batch && code === 0 && !injected) {
        const target = resolve(argv.at(-1));
        const stage = dirname(target);
        if (!stage.startsWith(resolve(process.env.VR011_PRODUCT_CACHE) + sep)
            || !basename(stage).startsWith('batch-') || basename(target) !== '%d.png') {
          throw new Error('Expected the product native-batch staging pattern in this run cache.');
        }
        const before = readdirSync(stage).sort();
        const removed = `${indices.length - 1}.png`;
        if (!before.includes(removed) || before.length !== indices.length) {
          throw new Error('Decoder did not produce the complete staged batch before injection.');
        }
        unlinkSync(resolve(stage, removed));
        omission = { before, removed, after: readdirSync(stage).sort() };
        injected = true;
      }
      const kind = isNative ? (batch ? 'native_batch' : 'native_single') : 'other';
      appendFileSync(log, JSON.stringify({ program, elapsed_ns, code, signal, kind, indices, omission }) + '\n');
    });
    return child;
  };
  syncBuiltinESMExports();
}
