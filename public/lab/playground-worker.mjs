import { loadSculta } from "./vendor/edge.mjs";
import { makeRecipe } from "./models.mjs";

let enginePromise;
function loadEngine() {
  enginePromise ??= loadSculta(fetch(new URL("./vendor/sculta.wasm", import.meta.url)))
    .catch((error) => {
      enginePromise = undefined;
      throw error;
    });
  return enginePromise;
}

self.addEventListener("message", async ({data: request}) => {
  const t0 = performance.now();
  let session;
  try {
    const {source, metrics} = makeRecipe(request.kind, request.params);
    const engine = await loadEngine();
    session = engine.createSession();
    const evalStart = performance.now();
    const observation = session.eval(source, {strict: true});
    const evalEnd = performance.now();
    if (!observation.ok) throw new Error(observation.error || observation.text || "Strict evaluation failed.");
    const bytes = session.exportSceneBytes("glb");
    const end = performance.now();
    const preview = request.preview ? session.exportScenePngBytes(480, "iso") : undefined;
    const transfer = preview ? [bytes.buffer, preview.buffer] : [bytes.buffer];
    self.postMessage({
      id: request.id, source, metrics, bytes, preview,
      engineLoadMs: evalStart - t0,
      evalMs: evalEnd - evalStart,
      exportMs: end - evalEnd,
      previewMs: preview ? performance.now() - end : 0,
      workerMs: performance.now() - t0,
    }, transfer);
  } catch (error) {
    if (error instanceof WebAssembly.RuntimeError) enginePromise = undefined;
    self.postMessage({id: request.id, error: error.message || String(error)});
  } finally {
    session?.free();
  }
});
