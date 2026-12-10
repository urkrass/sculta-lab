const tau = 2 * Math.PI;
const num = (x) => Number(x.toFixed(5));
const vec = (values) => "(" + values.map(num).join(",") + ")";
const arr = (points) => "[" + points.map(vec).join(",") + "]";
const color = (name, rgb, extra = "") => ' | mat("' + name + '", color=' + vec(rgb) + (extra ? ", " + extra : "") + ")";
const move = (point) => " | move" + vec(point);
const box = (size, point) => "box" + vec(size) + move(point);
const tube = (points, radius) => "tube(" + arr(points) + ", r=" + num(radius) + ")";
const ellipse = (count, x, y, wobble = 0, phase = 0) => Array.from({length: count}, (_, i) => {
  const a = tau * i / count;
  const f = 1 + wobble * (0.64 * Math.sin(3 * a + phase) + 0.36 * Math.cos(5 * a - phase));
  return [x * f * Math.cos(a), y * f * Math.sin(a)];
});
const loft = (rings) => "loft([" + rings.map(([z, coords]) => "(" + num(z) + "," + arr(coords) + ")").join(",") + "])";
const sphere = (r, radii, at, segs = 24) => "sphere(" + r + ", segs=" + segs + ") | scale" + vec(radii) + move(at);
const assign = (name, formula) => name + " = " + formula;
const program = (lines) => lines.join("\n") + "\n";

export const controls = {
  scaffold: [
    {key: "porosity", label: "Target porosity (%)", min: 3, max: 25, step: 0.1, value: 10.3},
    {key: "poreSize", label: "Pore diameter (mm)", min: 1.6, max: 3.5, step: 0.1, value: 2},
  ],
  building: [
    {key: "height", label: "Storeys", min: 1, max: 5, step: 1, value: 2},
    {key: "complexity", label: "Façade detail", min: 0, max: 3, step: 1, value: 2},
  ],
  gear: [
    {key: "diameter", label: "Pitch diameter (mm)", min: 25, max: 90, step: 1, value: 50},
    {key: "teeth", label: "Tooth count", min: 12, max: 42, step: 1, value: 24},
  ],
  vascular: [
    {key: "branching", label: "Branch generations", min: 1, max: 5, step: 1, value: 3},
  ],
};

function values(kind, input) {
  const rules = controls[kind];
  if (!rules) throw new Error("Unknown Sculta recipe: " + kind);
  return Object.fromEntries(rules.map(({key, min, max, step, value}) => {
    const raw = Number(input[key] ?? value);
    const safe = Number.isFinite(raw) ? Math.max(min, Math.min(max, raw)) : value;
    return [key, num(Math.round(safe / step) * step)];
  }));
}

function scaffold({porosity, poreSize}) {
  const radius = poreSize / 2;
  const sections = 20;
  const area = 0.5 * sections * radius * radius * Math.sin(tau / sections);
  const count = Math.max(1, Math.min(24, Math.round(30 * 24 * porosity / (100 * area))));
  const points = Array.from({length: count}, (_, i) => {
    const slot = 7 * i % 24;
    const row = Math.floor(slot / 6);
    return [(slot % 6 - 2.5) * 4.5 + (row % 2 ? 0.65 : -0.65), (row - 1.5) * 5, 0];
  });
  return {
    source: program([
      "# Acellular visualization specimen. Ports are straight, parallel and disconnected.",
      "# The pore pattern is polygonal and its count is quantized.",
      'units("mm")',
      assign("scaffold", "box(30,24,12) | cut(cyl(" + num(radius) + ",16,segs=" + sections + "), at=" + arr(points) + ")" + color("sintered alabaster", [0.91, 0.72, 0.47])),
    ]),
    metrics: {count, poreDiameterMm: poreSize, targetPorosityPercent: porosity, nominalPorosityPercent: num(100 * area * count / (30 * 24))},
  };
}

function building({height, complexity}) {
  const stories = height;
  const h = stories * 2.45;
  const wall = color("old lime plaster", [0.83, 0.67, 0.43]);
  const beam = color("oak", [0.29, 0.15, 0.10]);
  const roof = color("clay pantile", [0.43, 0.23, 0.18]);
  const stone = color("grey sandstone", [0.44, 0.43, 0.39]);
  const parts = [
    assign("foundation", box([5.8, 4.6, 0.32], [0, 0, 0.16]) + stone),
    assign("left_wall", box([0.32, 4.2, h], [-2.5, 0, 0.32 + h / 2]) + wall),
    assign("right_wall", box([0.32, 4.2, h], [2.5, 0, 0.32 + h / 2]) + wall),
    assign("rear_wall", box([4.68, 0.32, h], [0, 1.94, 0.32 + h / 2]) + wall),
    assign("front_left", box([1.65, 0.22, 2.43], [-1.52, -1.95, 1.535]) + wall),
    assign("front_right", box([1.65, 0.22, 2.43], [1.52, -1.95, 1.535]) + wall),
    assign("lintel", box([1.42, 0.36, 0.22], [0, -1.95, 2.65]) + beam),
  ];
  const zR = h + 0.32;
  parts.push(
    assign("roof_left", "box(3.39,4.65,0.19) | rot(0,-34,0)" + move([-1.4, 0, zR + 0.96]) + roof),
    assign("roof_right", "box(3.39,4.65,0.19) | rot(0,34,0)" + move([1.4, 0, zR + 0.96]) + roof),
    assign("ridge", box([0.24, 4.75, 0.19], [0, 0, zR + 1.95]) + roof),
  );
  for (let i = 0; i < stories; i++) {
    const z = 0.32 + i * 2.45;
    if (i > 0) {
      parts.push(
        assign("floor_" + i, box([4.68, 3.9, 0.15], [0, 0, z]) + beam),
        assign("front_" + i, box([4.68, 0.22, 2.45], [0, -1.95, z + 1.225]) + wall),
      );
    }
    if (complexity >= 1) {
      parts.push(assign("belt_" + i, box([5.15, 0.17, 0.17], [0, -2.11, z + 2.4]) + beam));
      for (let j = 0; j < 5; j++) {
        if (i === 0 && j === 2) continue;
        parts.push(assign("post_" + i + "_" + j, box([0.16, 0.18, 2.31], [-2.35 + 1.175 * j, -2.11, z + 1.2]) + beam));
      }
    }
    if (complexity >= 2) {
      for (const sign of [-1, 1]) parts.push(assign("brace_" + i + "_" + (sign + 1), "box(0.13,0.16,2.43) | rot(0," + 25 * sign + ",0)" + move([1.75 * sign, -2.15, z + 1.22]) + beam));
    }
  }
  if (complexity >= 3) {
    parts.push(assign("chimney", box([0.62, 0.73, 1.4], [1.7, 1.1, zR + 1.35]) + stone));
    for (let i = 0; i < 12; i++) parts.push(assign("ridge_tile_" + i, box([0.31, 0.31, 0.08], [0, -2.1 + 0.38 * i, zR + 2.06]) + roof));
  }
  return {source: program(["# A half-timbered façade study with an open central doorway.", ...parts]), metrics: {stories, parts: parts.length}};
}

function gear({diameter, teeth}) {
  const gearModule = diameter / teeth;
  return {
    source: program(['units("mm")', "# Involute tooth shape with a modelled central bore.", assign("spur_gear", "gear(" + teeth + ", module=" + num(gearModule) + ", h=6, pressure_angle=20, bore=" + num(diameter * 0.10) + ")" + color("brushed bronze", [0.73, 0.50, 0.24], "metallic=0.78, roughness=0.31"))]),
    metrics: {pitchDiameterMm: diameter, moduleMm: num(gearModule), teeth},
  };
}

function vesselPath(start, end, lateral) {
  return Array.from({length: 7}, (_, i) => {
    const t = i / 6;
    return start.map((x, j) => x + (end[j] - x) * t + Math.sin(t * Math.PI) * lateral[j]);
  });
}

export function vascular({branching}, join = false) {
  const formulas = [];
  const reddish = color("coral vascular cast", [0.76, 0.17, 0.25], "roughness=0.36");
  const trunk = vesselPath([0, 0, 0], [0, 0, 2.35], [0.3, -0.24, 0]);
  formulas.push(tube(trunk, 0.27));
  function branches(start, angle, count, length, radius, index) {
    if (!count) return;
    for (let side = 0; side < 2; side++) {
      const next = angle + (side ? 0.75 : -0.91) + 0.25 * Math.sin(index * 2.4);
      const end = [start[0] + length * Math.cos(next), start[1] + length * Math.sin(next), start[2] + length * (0.67 + 0.18 * Math.cos(index))];
      const curve = vesselPath(start, end, [-0.30 * length * Math.sin(next), 0.30 * length * Math.cos(next), 0.10 * length]);
      const sweep = "sweep(" + arr(ellipse(10, radius, radius)) + ", " + arr(curve) + ", scale_end=0.57)";
      formulas.push(sweep);
      branches(end, next, count - 1, length * 0.75, radius * 0.72, index * 2 + side + 1);
    }
  }
  branches(trunk.at(-1), 0.47, branching, 1.97, 0.24, 1);
  const parts = join ? [assign("fused_vascular_cast", formulas[0] + formulas.slice(1).map(formula => " | add(" + formula + ")").join("") + reddish)] :
    formulas.map((formula, i) => assign(i ? "branch_" + i : "ascending_trunk", formula + reddish));
  return {source: program(["# A generic vascular cast geometry study. Branches are solid and their ends abut.", ...parts]), metrics: {generations: branching, sweptBranches: formulas.length - 1}};
}

export function makeRecipe(kind, input = {}) {
  const builders = {scaffold, building, gear, vascular};
  return builders[kind](values(kind, input));
}

export function dna() {
  const backboneR = 0.94;
  const phase = 135 * Math.PI / 180;
  const bp = 22;
  const rise = 0.34;
  const twist = tau / 10.5;
  const point = (index, shift, r = backboneR) => [r * Math.cos(index * twist + shift), r * Math.sin(index * twist + shift), index * rise];
  const plasma = color("strand A", [0.29, 0.77, 0.72], "roughness=0.39");
  const violet = color("strand B", [0.57, 0.43, 0.83], "roughness=0.39");
  const bases = {
    A: color("adenine", [0.98, 0.67, 0.23]),
    T: color("thymine", [0.91, 0.33, 0.35]),
    C: color("cytosine", [0.30, 0.67, 0.94]),
    G: color("guanine", [0.58, 0.83, 0.41]),
  };
  const pairs = [["A","T"], ["T","A"], ["G","C"], ["C","G"]];
  const samples = 4 * (bp - 1);
  const rails = [0, phase].map((shift, s) => assign(s ? "backbone_B" : "backbone_A", tube(Array.from({length: samples + 1}, (_, i) => point(i / 4, shift)), 0.105) + (s ? violet : plasma)));
  const rungs = [];
  for (let i = 0; i < bp; i++) {
    const pair = pairs[(i * i + 3 * i + Math.floor(i / 4)) % 4];
    const a = point(i, 0);
    const b = point(i, phase);
    for (let strand = 0; strand < 2; strand++) {
      const f = strand ? 0.52 : 0.48;
      const path = strand ? [a.map((x, j) => x + (b[j] - x) * f), b] : [a, a.map((x, j) => x + (b[j] - x) * f)];
      rungs.push(assign(pair[strand] + "_" + (i + 1), tube(path, 0.065) + bases[pair[strand]]));
    }
  }
  return program(["# Idealised right-handed B-DNA: 10.5 base pairs per turn, 0.34 nm axial rise.", "# Numerical dimensions correspond to nm; Sculta uses visual display units in this GLB.", "# Strand phases 135 and 225 degrees produce unequal grooves. Sticks encode complementary base identity.", ...rails, ...rungs]);
}

function foldedPath(z, x0, y0, size, phase, laps = 1) {
  return Array.from({length: 25}, (_, i) => {
    const t = i / 24;
    const theta = phase + t * tau * laps;
    return [x0 + size * (0.45 + 0.43 * t) * Math.cos(theta), y0 + size * 0.77 * (0.45 + 0.43 * t) * Math.sin(theta), z + 0.11 * Math.sin(theta * 2.1)];
  });
}

export function cell() {
  const teal = color("cortex", [0.23, 0.59, 0.62], "roughness=0.56");
  const purple = color("nuclear envelope", [0.51, 0.34, 0.78], "roughness=0.49");
  const er = color("endoplasmic reticulum", [0.38, 0.73, 0.93]);
  const gold = color("Golgi cisternae", [0.99, 0.65, 0.26]);
  const orange = color("mitochondrial membrane", [0.91, 0.33, 0.28]);
  const parts = [];
  const cortexRings = [
    [-1.4, ellipse(30, 0.75, 0.52, 0.08)],
    [-1.08, ellipse(30, 2.48, 1.75, 0.13)],
    [-0.60, ellipse(30, 3.63, 2.61, 0.14)],
    [-0.20, ellipse(30, 4.04, 2.81, 0.13)],
  ];
  parts.push(assign("cell_cutaway_base", loft(cortexRings) + teal));
  const rim = [...cortexRings.at(-1)[1], cortexRings.at(-1)[1][0]].map(([x, y]) => [x, y, -0.16]);
  parts.push(assign("membrane_rim", "sweep(" + arr(ellipse(12, 0.09, 0.09)) + "," + arr(rim.slice(0, -1)) + ", closed=true)" + color("plasma membrane edge", [0.46, 0.87, 0.83])));
  parts.push(assign("nucleus", sphere(1, [1.35, 1.07, 0.92], [-0.55, 0.15, 0.52], 32) + purple));
  parts.push(assign("nucleolus", sphere(1, [0.38, 0.31, 0.20], [-0.75, 0.04, 1.35]) + color("nucleolus shown through cutaway convention", [0.86, 0.65, 0.94])));
  for (let i = 0; i < 4; i++) {
    parts.push(assign("er_cisterna_" + i, tube(foldedPath(0.19 + 0.14 * i, -0.57, 0.20, 1.86 + 0.12 * i, 1.95 + 0.25 * i, 0.75), 0.075) + er));
  }
  for (let i = 0; i < 5; i++) {
    const z = 0.13 + 0.12 * i;
    const points = Array.from({length: 11}, (_, j) => {
      const t = j / 10;
      return [1.38 + t * 1.28, 0.49 + 0.18 * i + Math.sin(t * Math.PI) * 0.36, z + 0.08 * Math.sin(t * Math.PI)];
    });
    parts.push(assign("golgi_cisterna_" + i, "sweep(" + arr(ellipse(12, 0.14, 0.052)) + "," + arr(points) + ", scale_end=0.68)" + gold));
  }
  for (const [i, [x, y, angle]] of [[2.38, -1.0, 0.75], [-2.29, -1.05, -0.63], [0.35, -1.55, 0.1]].entries()) {
    const transform = ([u, v, z]) => [x + u * Math.cos(angle) - v * Math.sin(angle), y + u * Math.sin(angle) + v * Math.cos(angle), z];
    const mito = loft([
      [-0.10, ellipse(20, 0.46, 0.23)], [0.04, ellipse(20, 0.72, 0.31)], [0.23, ellipse(20, 0.77, 0.33, 0.12)],
    ]) + " | rot(0,0," + num(angle * 180 / Math.PI) + ")" + move([x, y, 0]);
    parts.push(assign("mitochondrion_" + i, mito + orange));
    const folds = Array.from({length: 31}, (_, j) => {
      const t = j / 30;
      return transform([-0.60 + t * 1.20, 0.15 * Math.sin(t * tau * 3.2), 0.25]);
    });
    parts.push(assign("cristae_" + i, tube(folds, 0.03) + color("cristae", [0.98, 0.67, 0.52])));
  }
  for (let i = 0; i < 11; i++) {
    const a = 2.399963 * i;
    const at = [3.16 * Math.cos(a), 2.06 * Math.sin(a), 0.02 + 0.058 * (i % 3)];
    parts.push(assign("vesicle_" + i, sphere(1, [0.16, 0.14, 0.12], at, 14) + color("vesicles", [0.66, 0.87, 0.51])));
  }
  return program(["# Cutaway of a generic animal cell. Shapes indicate identity rather than molecular morphology.", ...parts]);
}

function clipCloser(poly, a, b) {
  const n = [b[0] - a[0], b[1] - a[1]];
  const mid = [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
  const dist = (p) => (p[0] - mid[0]) * n[0] + (p[1] - mid[1]) * n[1];
  return poly.flatMap((p, i) => {
    const q = poly[(i + 1) % poly.length];
    const u = dist(p);
    const v = dist(q);
    const clipped = u * v < 0 ? [[(v * p[0] - u * q[0]) / (v - u), (v * p[1] - u * q[1]) / (v - u)]] : [];
    return u <= 0 ? [p, ...clipped] : clipped;
  });
}

export function epithelium() {
  const seeds = Array.from({length: 30}, (_, i) => [
    1.56 * (i % 6 - 2.5) + 0.44 * Math.sin(4.13 * i) + 0.38 * (Math.floor(i / 6) % 2),
    1.32 * (Math.floor(i / 6) - 2) + 0.31 * Math.sin(4.65 * i),
  ]);
  const bound = ellipse(12, 5.05, 3.65, 0.12);
  const parts = [assign("basal_substrate", loft([[-0.24, bound], [-0.10, bound]]) + color("basal substrate", [0.35, 0.14, 0.38]))];
  for (const [i, a] of seeds.entries()) {
    const poly = seeds.reduce((p, b) => a === b ? p : clipCloser(p, a, b), bound);
    const p = poly.flatMap((s, j) => {
      const t = poly[(j + 1) % poly.length];
      return [[s[0] * 0.88 + t[0] * 0.12, s[1] * 0.88 + t[1] * 0.12], [s[0] * 0.12 + t[0] * 0.88, s[1] * 0.12 + t[1] * 0.88]];
    });
    const center = p.reduce(([x, y], q) => [x + q[0] / p.length, y + q[1] / p.length], [0, 0]);
    const scaled = (scale) => p.map(([x, y]) => [center[0] + (x - center[0]) * scale, center[1] + (y - center[1]) * scale]);
    const z = 0.68 + 0.07 * Math.sin(i * 3.73);
    const body = loft([[-0.1, scaled(0.92)], [0.08, scaled(0.96)], [z - 0.14, scaled(0.95)], [z, scaled(0.83)]]);
    const rgb = [0.69 + 0.17 * (0.5 + 0.5 * Math.sin(i * 3.41)), 0.34 + 0.14 * (0.5 + 0.5 * Math.sin(i * 2.21)), 0.62 + 0.08 * Math.cos(i * 2.22)];
    parts.push(assign("epithelial_cell_" + i, body + color("epithelial cell", rgb)));
    parts.push(assign("nucleus_" + i, sphere(1, [0.23, 0.20 + 0.055 * Math.sin(i * 3.53), 0.095], [...center, z + 0.025], 16) + color("apical nucleus indicator", [0.37, 0.15, 0.49])));
  }
  return program(["# Deterministic clipped Voronoi profiles become rounded prismatic cells.", "# Nuclei are raised teaching markers. Spaces between lofts expose individual cell boundaries.", ...parts]);
}

export function tortuousScaffold() {
  const axial = makeRecipe("scaffold").source.trimEnd();
  const pathA = vesselPath([-17, -2.5, -1], [17, -2.5, 1], [0, 5.0, 2.1]);
  const pathB = vesselPath([3.5, -14, 2], [3.5, 14, -2], [5, 0, -1.5]);
  return axial + "\nscaffold = scaffold | cut(" + tube(pathA, 1.08) + ") | cut(" + tube(pathB, 1.08) + ")\n";
}

export function foamScaffold() {
  const specimen = loft([
    [-6, ellipse(26, 8.1, 6.5, 0.16, 0.5)],
    [-4, ellipse(26, 11.3, 8.8, 0.15, 0.2)],
    [1, ellipse(26, 12.8, 9.1, 0.13, 0)],
    [5, ellipse(26, 11.4, 8.4, 0.15, -0.32)],
    [6.5, ellipse(26, 8.0, 6.7, 0.13, -0.7)],
  ]);
  const paths = [];
  for (let i = 0; i < 5; i++) {
    const y = (i - 2) * 3.7;
    paths.push(vesselPath([-15, y, -2 + 0.4 * i], [15, y * 0.91, 1], [0, 1.28 * Math.cos(i), 2.0 * Math.sin(i + 1)]));
  }
  for (let i = 0; i < 5; i++) {
    const x = (i - 2) * 4.6;
    paths.push(vesselPath([x, -12, 1], [x * 0.95, 12, 1.4 - 0.4 * i], [1.35 * Math.sin(i), 0, 0.98 * Math.cos(i)]));
  }
  for (let i = 0; i < 12; i++) {
    const x = (i % 4 - 1.5) * 4.4;
    const y = (Math.floor(i / 4) - 1) * 4.2;
    paths.push(vesselPath([x, y, -8], [x + 0.8 * Math.sin(i), y + 0.95 * Math.cos(i), 8], [1.11 * Math.cos(i), 1.25 * Math.sin(i), 0]));
  }
  const cuts = paths.map((path, i) => " | cut(" + tube(path, 1.2 + 0.20 * Math.sin(i * 4.2)) + ")").join("");
  return program([
    "# Acellular porous form with a lobed boundary and three crossing families of curved channels.",
    'units("mm")',
    assign("foam", specimen + cuts + color("porous coral ceramic", [0.91, 0.59, 0.36], "roughness=0.74")),
  ]);
}
