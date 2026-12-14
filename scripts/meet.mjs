// In Node: punten tellen (proef 1), rekentijd per beeld (proef 2) en lijnen voor de plaatjes (proef 3).
// Gebruik: node scripts/meet.mjs docs/data <naam> [uitmap]
import {readFileSync, writeFileSync, mkdirSync} from 'fs';
import {gunzipSync} from 'zlib';
import {laad, voorbereiden, tellen, meetAlles, meetBeeld} from '../docs/meten.mjs';

const [map, naam, uit = 'uitkomst'] = process.argv.slice(2);
mkdirSync(uit, {recursive: true});
const bron = async (f) => { const b = readFileSync(`${map}/${f}`); const u = f.endsWith('.gz') ? gunzipSync(b) : b; return u.buffer.slice(u.byteOffset, u.byteOffset + u.byteLength); };
const D = await laad(bron, naam);
const voor = voorbereiden(D);
console.log('voorbereiding', voor);
const telling = tellen(D);
console.log(JSON.stringify(telling, null, 1));
const tijden = await meetAlles(D, {log: r => console.log(`${r.km} km  ${r.vorm.padEnd(13)} ${r.ms.toFixed(1).padStart(8)} ms (mesh ${r.mesh_ms.toFixed(1)})  punten ${r.punten}  lijnen ${r.lijnen}`)});
// lijnen voor de plaatjes: 10 km-beeld, 2 en 5 m onder NAP
const plaatjes = {};
for (const vorm of ['current 200 m', 'uniform 20 m', 'quadtree', 'RTIN', 'Delatin'])
    plaatjes[vorm] = meetBeeld(D, 10, vorm, {lijnen: true, niveaus: [-2, -5]}).stukken;
writeFileSync(`${uit}/${naam}.json`, JSON.stringify({voorbereiding: voor, telling, tijden, meta: D.meta}, null, 1));
writeFileSync(`${uit}/${naam}-lijnen.json`, JSON.stringify(plaatjes));
