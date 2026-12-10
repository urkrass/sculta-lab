export { controls, makeRecipe } from "./models.mjs";

let worker;
let nextId = 0;
const pending = new Map();

function getWorker() {
  if (worker) return worker;
  worker = new Worker(new URL("./playground-worker.mjs?v=20261210", import.meta.url), {type: "module"});
  worker.addEventListener("message", ({data: result}) => {
    const job = pending.get(result.id);
    if (!job) return;
    pending.delete(result.id);
    if (result.error) {
      job.reject(new Error(result.error));
    } else {
      job.resolve({...result, totalMs: performance.now() - job.start});
    }
  });
  worker.addEventListener("error", (event) => {
    const error = new Error(event.message || "The Sculta geometry worker could not load.");
    worker.terminate();
    worker = undefined;
    for (const job of pending.values()) job.reject(error);
    pending.clear();
  });
  return worker;
}

export function regenerate(kind, params = {}, {preview = false} = {}) {
  const geomWorker = getWorker();
  return new Promise((resolve, reject) => {
    const id = nextId++;
    pending.set(id, {resolve, reject, start: performance.now()});
    geomWorker.postMessage({id, kind, params, preview});
  });
}
