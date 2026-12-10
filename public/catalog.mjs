const model = (id, name, path, description, extra = {}) => ({
  id, name, description, glb: `assets/${path}.glb`,
  png: `assets/${path}.png`, source: `assets/${path}.sculta`, ...extra
});
const game = (id, name, description) => model(id, name, `game/${id}`, description, {
  source: `assets/game/${id}.forma`
});
const architecture = (id, name, description) => model(id, name, `architecture/${id}`, description, {
  source: `assets/architecture/${id}.forma`
});

export const catalog = [
  { id: 'game', letter: 'A', title: 'Game assets', models: [
    game('staff', 'Alchemist’s staff', 'A silhouette study in corroded brass, dark wood and mineral ornament for Wandering Alchemist.'),
    game('hammer', 'Ceremonial war hammer', 'A fantasy prop with a built-up ornamental head and a layered grip.'),
    game('workstation', 'Alchemical workstation', 'A furnishing and prop cluster for testing assembly, object names and materials.'),
    { ...game('gothic-arch', 'Gothic stone archway', 'A stone-by-stone pointed opening and an independent Blender comparison specimen.'),
      links: [['Collision GLB', 'assets/game/gothic-arch-collision.glb', true]] },
    { ...game('apothecary', 'Medieval apothecary', 'A timber building with a doorway and interior. Use the roofless section to inspect the internal floor plan.'),
      variants: { Section: 'assets/game/apothecary-interior.glb' },
      links: [
        ['Collision GLB', 'assets/game/apothecary-collision.glb', true],
        ['Roofless interior GLB', 'assets/game/apothecary-interior.glb', true]
      ] }
  ]},
  { id: 'history', letter: 'B', title: 'Historical reconstruction', models: [
    model('dropper', 'Pharmaceutical dropping bottle', 'history/dropper',
      'An experimental reconstruction of the Stroschein drop-bottle illustrated by L. Webster Fox in 1894. Explore the detachable assembly or view the physical longitudinal section.',
      { defaultView: 'Explode', pose: 'front', png: 'assets/history/dropper-studio.png',
        previews: { Explode: 'assets/history/dropper-exploded-studio.png' },
        variants: {
          Explode: 'assets/history/dropper-exploded.glb',
          Section: 'assets/history/dropper-section.glb'
        },
        observation: [
          ['Documented', 'Fox describes a thin glass flask, a central channel, double glass bulbs and a rubber nipple.'],
          ['Reconstructed', 'The dimensions, glass tint, fitting clearances and exact profile are modelling choices. No surviving bottle was measured in this lab.']
        ],
        links: [
          ['1894 source, fig. 7', 'https://digirepo.nlm.nih.gov/ext/dw/101765315/PDF/101765315.pdf#page=8'],
          ['STEP assembly', 'assets/history/dropper.step', true],
          ['Ray-traced studio render', 'assets/history/dropper-studio.png'],
          ['Exploded GLB', 'assets/history/dropper-exploded.glb', true],
          ['Section GLB', 'assets/history/dropper-section.glb', true],
          ['Exploded source', 'assets/history/dropper-exploded.sculta', true],
          ['Section source', 'assets/history/dropper-section.sculta', true]
        ]
      })
  ]},
  { id: 'biology', letter: 'C', title: 'Biological geometry', models: [
    model('dna', 'DNA double helix', 'biology/dna', 'Two asymmetric sugar–phosphate traces reveal major and minor grooves. This model uses schematic geometry for teaching.'),
    model('cell', 'Cell interior', 'biology/cell', 'A stylised eukaryotic cell with an open viewing quadrant, a nucleus and several organelles.'),
    model('vascular', 'Branching vascular cast', 'biology/vascular', 'A schematic tree of tapered and curved branches. This exhibit depicts the branching form as a cast.'),
    model('epithelium', 'Epithelial cell sheet', 'biology/epithelium', 'Irregular cell surfaces packed into a continuous-looking sheet with individual boundaries.'),
    model('scaffold', 'Porous scaffold', 'biology/scaffold', 'A block with 24 through-pores, used as a controlled generation and topology benchmark.'),
    model('vascular-fusion', 'Fused vascular network', 'biology/vascular-fusion', 'A single-piece Boolean union of the branches, independently checked after GLB export.'),
    model('scaffold-foam', 'Curved-pore scaffold', 'biology/scaffold-foam', 'A lobed experimental solid with 22 intersecting curved channels, independently checked for closed topology.')
  ]},
  { id: 'mechanical', letter: 'D', title: 'Mechanical engineering', models: [
    model('gearbox', 'Open spur gearbox', 'mechanical/gearbox',
      'An open assembly with two spur gears, paired shafts, bearing races, balls and threaded parts. Motion in the viewer uses the 20:32 tooth ratio.',
      { motion: 'gears', variants: { Explode: 'assets/mechanical/gearbox-exploded.glb' }, links: [['STEP assembly', 'assets/mechanical/gearbox.step', true]] })
  ]},
  { id: 'architecture', letter: 'E', title: 'Procedural architecture', models: [
    architecture('river-market', 'River market', 'A settlement composition built from a shared medieval building grammar.'),
    architecture('ridge-ward', 'Ridge ward', 'A hillside arrangement from the same parametric building family.'),
    architecture('abbey-close', 'Abbey close', 'A third settlement composition showing variation in buildings, placement and silhouette.')
  ]},
  { id: 'live', letter: 'F', title: 'Live geometry', live: true, models: [
    { id: 'scaffold', name: 'Scaffold porosity', description: 'Change target porosity and pore size to regenerate the solid in Sculta WASM.' },
    { id: 'building', name: 'Building height and complexity', description: 'Regenerate architectural features directly in the browser.' },
    { id: 'gear', name: 'Gear diameter and teeth', description: 'Change tooth count and diameter, then inspect the generated gear profile or export its GLB.' },
    { id: 'vascular', name: 'Vascular branching', description: 'Change branching parameters in a schematic vessel model.' }
  ]},
  { id: 'ecosystem', letter: 'G', title: 'Companion engines', models: [
    model('orrery', 'Observatory azimuth instrument', 'ecosystem/orrery', 'A Sculta asset passed through mesh conditioning, rigging and rendering tests. Play the exported animation and read the integration record.',
      { motion: 'clip', source: 'assets/ecosystem/orrery.sculta', png: 'assets/ecosystem/observatory.png' }),
    model('observatory', 'Stone observatory', 'ecosystem/observatory', 'A procedural environment authored in Sculta for the companion-engine experiment.',
      { source: 'assets/ecosystem/observatory.sculta' }),
    model('world', 'Animated observatory', 'ecosystem/orrery',
      'The BoneDry animation and Sculta environment running together in Three.js. Select Play motion to turn the azimuth instrument.',
      { motion: 'clip', environment: 'assets/ecosystem/observatory.glb', png: 'assets/ecosystem/observatory-lit.png',
        links: [['Download environment GLB', 'assets/ecosystem/observatory.glb', true]] })
  ]},
  { id: 'stress', letter: 'H', title: 'Stress tests', notes: 'stress' },
  { id: 'comparison', title: 'Comparison', notes: 'comparison' },
  { id: 'research', title: 'Research notes', notes: 'research' }
];
