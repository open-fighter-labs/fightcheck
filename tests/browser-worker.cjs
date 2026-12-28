// Exercise the actual browser worker with synthetic fixtures provided by Python.
const { readFileSync } = require('node:fs');
const { runInNewContext } = require('node:vm');
const { webcrypto } = require('node:crypto');
const { Blob } = require('node:buffer');
const { rules, files } = JSON.parse(readFileSync(0, 'utf8'));
const entries = files.map(([path, data]) => {
  const file = new Blob([Buffer.from(data, 'base64')]);
  file.name = path.split('/').at(-1);
  return [path, file];
});
const self = {
  postMessage(message) {
    if (message.progress) return;
    for (const fighter of message.report?.fighters || []) delete fighter.visual;
    process.stdout.write(JSON.stringify(message));
  },
};
runInNewContext(readFileSync(require.resolve('../fightcheck/ui/scanner.js'), 'utf8'), {
  self,
  crypto: webcrypto,
  TextDecoder,
  TextEncoder,
});
self.onmessage({ data: { entries, rules } });
