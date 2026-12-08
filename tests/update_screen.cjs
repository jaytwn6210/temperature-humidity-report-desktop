const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '..', 'update_screen.html'), 'utf8');
const script = html.match(/<script>([\s\S]*?)<\/script>/)?.[1];
assert.ok(script, 'update screen script is present');
new vm.Script(script);

const nodes = new Map();
function node(id) {
  if (!nodes.has(id)) {
    const classes = new Set();
    nodes.set(id, {
      textContent: '', disabled: false, style: {}, attributes: {},
      classList: { toggle(name, enabled) { enabled ? classes.add(name) : classes.delete(name); }, contains(name) { return classes.has(name); } },
      setAttribute(name, value) { this.attributes[name] = value; },
    });
  }
  return nodes.get(id);
}
const context = { document: { getElementById: node } };
vm.createContext(context);
vm.runInContext(script, context);

context.renderState({ phase: 'downloading', downloaded: 256, total: 1024, percent: 25, speed: 256, eta: 3 });
assert.equal(node('percent').textContent, '25%');
assert.equal(node('fill').style.width, '25%');
assert.equal(node('capacity').textContent, '256 B / 1.0 KB');
assert.equal(node('speed').textContent, '256 B/s');
assert.equal(node('eta').textContent, '3 秒');
assert.equal(node('track').attributes['aria-valuenow'], '25');
assert.equal(node('stage-download').classList.contains('active'), true);

context.renderState({ phase: 'verifying', downloaded: 1024, total: 1024, percent: 100, speed: 0, eta: 0 });
assert.equal(node('stage-verify').classList.contains('active'), true);
assert.equal(node('stage-download').classList.contains('done'), true);
assert.equal(node('track').classList.contains('downloading'), false);

context.renderState({ phase: 'error', message: '失敗' });
assert.equal(node('retry').disabled, false);
assert.equal(node('speed').textContent, '—');
assert.equal(node('eta').textContent, '—');
context.renderState({ phase: 'checking' });
assert.equal(node('track').attributes['aria-valuenow'], '0');
console.log('PASS: update screen uses supplied progress and switches phases');
