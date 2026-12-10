import { catalog } from './catalog.mjs?v=20261210';
import { createViewer } from './viewer.mjs?v=20261210.2';

const dom = Object.fromEntries([
  'index', 'gallery', 'canvas', 'preview', 'stage-message', 'modes', 'section-depth', 'text-stage',
  'specimen', 'model-index', 'title', 'description', 'observation', 'parameters', 'links',
  'performance', 'resources', 'plates', 'source-dialog', 'source-title', 'source-code'
].map(id => [id, document.getElementById(id)]));
const sectionControl = dom['section-depth'].parentElement;
const notes = fetch('./evidence.json').then(response => response.ok ? response.json() : ({}))
  .catch(() => ({}));

let viewer;
let view = 'Orbit';
let wireframe = false;
let playing = false;
let sliceTouched = false;
let currentGroup;
let currentItem;
let selection = 0;
let regeneration = 0;
let currentOutput;
let currentObjectUrl;
let currentPreviewUrl;
let currentModelPath;
let findParamsTimer;
let wasm;

const route = (group, item) => '#' + group.id + (item ? '/' + item.id : '');
const stageMessage = text => { dom['stage-message'].textContent = text; };

function link(label, href, download = false) {
  const anchor = document.createElement('a');
  anchor.textContent = label;
  anchor.href = href;
  if (download) anchor.download = '';
  return anchor;
}

function drawNav(group, item) {
  dom.index.replaceChildren(...catalog.map(section => {
    const anchor = link(section.title, route(section));
    if (!section.letter) anchor.className = 'secondary' + (section.id === 'comparison' ? ' first' : '');
    else {
      const number = document.createElement('span');
      number.textContent = section.letter;
      anchor.prepend(number);
    }
    if (section === group) anchor.setAttribute('aria-current', 'page');
    return anchor;
  }));
  const subnav = dom['model-index'];
  subnav.replaceChildren(...(group.models ?? []).map(model => {
    const anchor = link(model.name, route(group, model));
    if (model === item) anchor.setAttribute('aria-current', 'true');
    return anchor;
  }));
  subnav.hidden = (group.models?.length ?? 0) < 2;
}

function showSource(item) {
  dom['source-title'].textContent = item.name;
  dom['source-code'].textContent = 'Loading source…';
  dom['source-dialog'].showModal();
  if (currentOutput) {
    dom['source-code'].textContent = currentOutput.source;
    return;
  }
  fetch(item.source).then(response => {
    if (!response.ok) throw Error('The source file is unavailable.');
    return response.text();
  }).then(source => { dom['source-code'].textContent = source; })
    .catch(error => { dom['source-code'].textContent = error.message; });
}

function setLinks(entries, item) {
  const anchors = entries.map(entry => link(...entry));
  if (item?.source || currentOutput) {
    const source = document.createElement('button');
    source.type = 'button';
    source.textContent = 'Inspect source';
    source.addEventListener('click', () => showSource(item));
    anchors.unshift(source);
  }
  dom.links.replaceChildren(...anchors);
  dom.resources.hidden = !anchors.length && !dom.performance.textContent;
}

function setObservation(entries = []) {
  dom.observation.replaceChildren(...entries.map(([label, value]) => {
    const paragraph = document.createElement('p');
    const heading = document.createElement('strong');
    heading.textContent = label + ' ';
    paragraph.append(heading, value);
    return paragraph;
  }));
  dom.observation.hidden = !entries.length;
}

function setPlates(plates = []) {
  dom.plates.replaceChildren(...plates.map(([src, caption]) => {
    const figure = document.createElement('figure');
    const image = new Image();
    image.src = src;
    image.loading = 'lazy';
    image.alt = caption;
    const text = document.createElement('figcaption');
    text.textContent = caption;
    figure.append(image, text);
    return figure;
  }));
  dom.plates.hidden = !plates.length;
}

function displayFootnotes(item, entry) {
  setObservation([...(item?.observation ?? []), ...(entry?.observation ?? [])]);
  setPlates(entry?.plates);
}

function getViewer() {
  if (viewer === undefined) {
    try {
      viewer = createViewer(dom.canvas);
    } catch {
      viewer = null;
    }
  }
  return viewer;
}

function showPreview(png) {
  dom.preview.hidden = !png;
  dom.preview.alt = png ? currentItem.name + ' render' : '';
  if (png) dom.preview.src = png;
  else dom.preview.removeAttribute('src');
  if (viewer) viewer.canvas.hidden = Boolean(png);
}

function modeButton(label, selected, enabled, action) {
  const button = document.createElement('button');
  button.type = 'button';
  button.textContent = label;
  button.setAttribute('aria-pressed', String(selected));
  button.disabled = !enabled;
  button.addEventListener('click', action);
  return button;
}

function applyModes() {
  const sliding = view === 'Slice' || (view === 'Section' && sliceTouched);
  viewer?.appearance(wireframe, sliding, Number(dom['section-depth'].value) / 100);
  viewer?.animate(playing);
}

dom['section-depth'].addEventListener('input', () => {
  sliceTouched = true;
  applyModes();
});

function drawModes(item) {
  dom.gallery.classList.toggle('has-webgl', !!viewer);
  if (!viewer && !item.variants) {
    dom.modes.replaceChildren();
    sectionControl.hidden = true;
    return;
  }
  const views = [viewer ? 'Orbit' : 'Assembled', item.variants?.Section ? 'Section' : 'Slice'];
  if (item.variants?.Explode) views.push('Explode');
  dom.modes.replaceChildren(...views.map(name => modeButton(name, view === name, !!viewer || name === 'Assembled' || !!item.variants?.[name], async () => {
    view = name;
    sliceTouched = false;
    dom['section-depth'].value = 50;
    drawModes(item);
    if (currentItem === item && !currentGroup.live) await updateAsset(item, selection);
    else applyModes();
  })));
  dom.modes.append(modeButton('Wireframe', wireframe, !!viewer, () => {
    wireframe = !wireframe;
    drawModes(item);
    applyModes();
  }));
  if (item.motion) dom.modes.append(modeButton(playing ? 'Pause motion' : 'Play motion', playing, !!viewer, () => {
    playing = !playing;
    drawModes(item);
    applyModes();
  }));
  dom.modes.append(modeButton('Reset camera', false, !!viewer, () => viewer.resetView()));
  sectionControl.hidden = !['Section', 'Slice'].includes(view) || !viewer;
}

async function updateAsset(item, expected) {
  const path = item.variants?.[view] ?? item.glb;
  if (path === currentModelPath) {
    applyModes();
    return;
  }
  const previewPath = item.previews?.[view] ?? (
    item.variants?.[view] ? path.replace(/\.glb$/, '.png') : item.png
  );
  if (!viewer) {
    showPreview(previewPath);
    stageMessage('Rendered preview · WebGL unavailable');
    return;
  }
  stageMessage('Loading model…');
  try {
    const loaded = await viewer.load('./' + path, {
      pose: item.pose, gears: item.motion === 'gears' && view !== 'Explode',
      environment: item.environment
    });
    if (!loaded || expected !== selection) return;
    currentModelPath = path;
    showPreview(null);
    stageMessage('');
    applyModes();
  } catch (error) {
    if (expected !== selection) return;
    showPreview(previewPath);
    stageMessage('Model could not load. Showing its preview.');
    console.error(error);
  }
}

const round = value => (Math.round(value * 10) / 10).toFixed(1);

async function regenerate(item, params, expected) {
  const request = ++regeneration;
  dom.performance.textContent = 'Generating…';
  try {
    const result = await wasm.regenerate(item.id, params, { preview: !viewer });
    if (expected !== selection || request !== regeneration) return;
    const loadStarted = performance.now();
    const loaded = viewer && await viewer.load(result.bytes, { refit: !currentOutput });
    if (expected !== selection || request !== regeneration || (viewer && !loaded)) return;
    if (currentObjectUrl) URL.revokeObjectURL(currentObjectUrl);
    currentOutput = result;
    currentObjectUrl = URL.createObjectURL(new Blob([result.bytes], { type: 'model/gltf-binary' }));
    const download = link('Download generated GLB', currentObjectUrl, true);
    stageMessage(viewer ? '' : 'Live Sculta render · WebGL unavailable');
    if (result.preview) {
      if (currentPreviewUrl) URL.revokeObjectURL(currentPreviewUrl);
      currentPreviewUrl = URL.createObjectURL(new Blob([result.preview], { type: 'image/png' }));
      showPreview(currentPreviewUrl);
    }
    dom.performance.textContent = `WASM ${round(result.evalMs)} ms · GLB ${round(result.exportMs)} ms · round trip ${round(result.totalMs)} ms`;
    if (result.metrics?.nominalPorosityPercent !== undefined) {
      dom.performance.textContent += ` · nominal porosity ${round(result.metrics.nominalPorosityPercent)}%`;
    }
    if (result.previewMs) dom.performance.textContent += ` · PNG ${round(result.previewMs)} ms`;
    if (viewer) {
      dom.performance.textContent += ` · viewer parse ${round(performance.now() - loadStarted)} ms`;
      showPreview(null);
    }
    setLinks([], item);
    download.download = `${item.id}.glb`;
    dom.links.append(download);
    applyModes();
  } catch (error) {
    if (expected !== selection || request !== regeneration) return;
    dom.performance.textContent = `Generation failed. ${error.message}`;
    if (!currentOutput) stageMessage('This parameter set could not be rendered.');
  }
}

async function drawPlayground(item, expected) {
  clearTimeout(findParamsTimer);
  dom.parameters.replaceChildren();
  dom.parameters.hidden = false;
  dom.resources.hidden = false;
  dom.performance.textContent = 'Starting Sculta WASM…';
  stageMessage('Starting Sculta WASM…');
  try {
    wasm ??= await import('./lab/playground.mjs?v=20261210');
    if (expected !== selection) return;
    const fields = wasm.controls[item.id];
    const params = Object.fromEntries(fields.map(field => [field.key, field.value]));
    for (const field of fields) {
      const label = document.createElement('label');
      label.className = 'parameter';
      const text = document.createElement('span');
      text.textContent = field.label;
      const input = document.createElement('input');
      const output = document.createElement('output');
      input.type = 'range';
      for (const key of ['min', 'max', 'step', 'value']) input[key] = field[key];
      output.textContent = input.value;
      input.setAttribute('aria-label', field.label);
      input.addEventListener('input', () => {
        params[field.key] = Number(input.value);
        output.textContent = input.value;
        clearTimeout(findParamsTimer);
        findParamsTimer = setTimeout(() => regenerate(item, { ...params }, expected), 150);
      });
      label.append(text, output, input);
      dom.parameters.append(label);
    }
    await regenerate(item, params, expected);
  } catch (error) {
    if (expected !== selection) return;
    stageMessage('Sculta WASM could not start.');
    dom.performance.textContent = error.message;
  }
}

async function render() {
  const [groupId, itemId] = location.hash.slice(1).split('/');
  const group = catalog.find(candidate => candidate.id === groupId) ?? catalog[1];
  const item = group.models?.find(candidate => candidate.id === itemId) ?? group.models?.[0];
  const expected = ++selection;
  currentGroup = group;
  currentItem = item;
  currentOutput = undefined;
  currentModelPath = undefined;
  clearTimeout(findParamsTimer);
  if (currentObjectUrl) URL.revokeObjectURL(currentObjectUrl);
  currentObjectUrl = undefined;
  if (currentPreviewUrl) URL.revokeObjectURL(currentPreviewUrl);
  currentPreviewUrl = undefined;
  viewer?.cancel();
  playing = false;
  wireframe = false;
  sliceTouched = false;
  view = item?.defaultView ?? 'Orbit';
  dom['section-depth'].value = 50;
  dom.parameters.hidden = true;
  dom.performance.textContent = '';
  setObservation();
  setPlates();
  drawNav(group, item);
  dom.title.textContent = item?.name ?? group.title;
  dom.description.textContent = item?.description ?? '';
  dom.gallery.hidden = !item;
  dom['text-stage'].hidden = !!item;
  document.title = `${item?.name ?? group.title} · Sculta Experimental Lab`;
  if (item) {
    getViewer();
    if (!viewer && view === 'Orbit') view = 'Assembled';
    if (viewer) viewer.canvas.hidden = true;
    dom.preview.hidden = true;
    drawModes(item);
    if (group.live) {
      setLinks([], null);
      drawPlayground(item, expected);
    } else {
      setLinks([
        ['Download GLB', item.glb, true],
        ...(item.source ? [['Download source', item.source, true]] : []),
        ...(item.png ? [['Studio render', item.png]] : []),
        ...(item.links ?? [])
      ], item);
      updateAsset(item, expected);
    }
    displayFootnotes(item);
  } else {
    viewer?.animate(false);
    const headline = document.createElement('p');
    headline.textContent = group.title;
    dom['text-stage'].replaceChildren(headline);
    setLinks([], null);
  }
  const evidence = await notes;
  if (expected !== selection) return;
  const entry = evidence[group.id + '/' + (item?.id ?? '')] ?? evidence[group.id];
  displayFootnotes(item, entry);
  if (!item && entry) {
    dom.description.textContent = entry.description;
    setLinks(entry.links ?? [], null);
  } else if (!item) {
    dom.description.textContent = 'Detailed evidence is available in the repository.';
    setLinks([['Repository', 'https://github.com/urkrass/sculta-lab']], null);
  } else if (!group.live && entry?.links?.length) {
    for (const resource of entry.links) dom.links.append(link(...resource));
  }
}

window.addEventListener('hashchange', () => {
  render();
  window.scrollTo({ top: 0 });
});
render();
