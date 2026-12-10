import { readFile, writeFile } from 'node:fs/promises';
import { pathToFileURL } from 'node:url';
import assert from 'node:assert/strict';

const [packageRoot, fixture, output] = process.argv.slice(2);
const packageUrl = pathToFileURL(packageRoot + '/');
const { loadSculta } = await import(new URL('lib/edge.mjs', packageUrl));
const wasm = await readFile(new URL('wasm/sculta.wasm', packageUrl));
const engine = await loadSculta(wasm, { fresh: true });
const session = engine.createSession();

try {
  const source = await readFile(fixture, 'utf8');
  const observation = session.eval(source, { strict: true });
  assert.equal(observation.ok, true);
  assert.equal(observation.parts.base.genus, 2);
  const bytes = session.exportSceneBytes();
  assert.equal(Buffer.from(bytes.slice(0, 4)).toString(), 'glTF');
  let failed = false;
  try {
    const result = session.eval('staged = box(1,1,1)\ninvalid = absent()', { strict: true });
    failed = !result.ok;
  } catch {
    failed = true;
  }
  assert.equal(failed, true);
  assert.deepEqual(session.exportSceneBytes(), bytes);
  await writeFile(output, bytes);
  console.log(`strict parts=2 base_genus=2 bytes=${bytes.length} rollback=byte-identical`);
} finally {
  session.free();
}
