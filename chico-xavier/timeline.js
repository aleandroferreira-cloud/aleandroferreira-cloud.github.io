// Single source of truth: every number the picture, the mix and the captions share.
export const DUR = 30.0;

// narration: start time (s) and length (s) of each line, from out/voice/dur.json
export const VOICE = {
  l0: { t: 0.4,  d: 4.77 },
  l1: { t: 5.6,  d: 5.475 },
  l2: { t: 12.2, d: 3.849 },
  l3: { t: 17.1, d: 4.218 },
  l4: { t: 22.5, d: 4.262 },
};

// scenes: where each one is visible, and its medallion stamp / iris
export const SC = [
  { id: 0, t0: 0.0,   t1: 5.85 },
  { id: 1, t0: 5.35,  t1: 12.55 },
  { id: 2, t0: 12.05, t1: 17.55 },
  { id: 3, t0: 17.05, t1: 22.4 },
  { id: 4, t0: 21.9,  t1: 30.0 },
];
// medallion stamp time, then iris opens (0.5 s) onto the next scene
export const STAMP = { 1: 5.0, 2: 11.7, 3: 16.7 };
export const IRIS = 0.5, IRIS_DELAY = 0.35;
export const WIPE = { t: 21.9, d: 0.5 };           // colour-block wipe into the close

// captions (burned in): [t0, t1, text]
export const CAPS = [
  [0.4, 5.55, 'Chico Xavier, nascido em Pedro Leopoldo (MG), em 1910.'],
  [5.6, 7.5, 'Lição 1 · Escrever.'],
  [7.5, 11.6, 'Mais de 400 livros, com a mão guiada, segundo ele, por espíritos.'],
  [12.2, 14.0, 'Lição 2 · Doar.'],
  [14.0, 16.8, 'Todo o dinheiro dos livros foi para a caridade.'],
  [17.1, 18.95, 'Lição 3 · Servir.'],
  [18.95, 22.0, 'Uma vida simples, ao lado de quem mais precisava.'],
  [22.5, 25.6, 'Chico Xavier, 1910 a 2002.'],
];

// sound events for the mixer (t in seconds)
export function events() {
  const ev = [];
  for (const [k, t] of Object.entries(STAMP)) ev.push({ t, type: 'stamp', n: +k });
  for (const [k, t] of Object.entries(STAMP)) ev.push({ t: t + IRIS_DELAY, type: 'iris', n: +k });
  ev.push({ t: WIPE.t, type: 'wipe' });
  ev.push({ t: 0.9, type: 'title' });
  // scene 1: pen scratches while the hand writes, book thumps as the pile grows
  ev.push({ t: 6.1, type: 'pen', d: 4.8 });
  for (let i = 0; i < 6; i++) ev.push({ t: 6.4 + i * 0.85, type: 'book' });
  ev.push({ t: 11.1, type: 'ding' });
  // scene 2: the book is handed over, drops in the box, coins ring
  ev.push({ t: 13.9, type: 'whoosh' });
  ev.push({ t: 14.55, type: 'thump' });
  for (let i = 0; i < 4; i++) ev.push({ t: 14.7 + i * 0.16, type: 'coin' });
  // scene 3: bread passed along, each one a soft pat
  for (let i = 0; i < 3; i++) ev.push({ t: 19.2 + i * 0.95, type: 'bread' });
  // close
  ev.push({ t: 25.66, type: 'pop' });
  ev.push({ t: 25.66, type: 'chord' });
  return ev;
}
