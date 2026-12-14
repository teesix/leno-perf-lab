// In Node: punten tellen (proef 1), rekentijd per beeld (proef 2) en lijnen voor de plaatjes (proef 3).
// Gebruik: node scripts/meet.mjs docs/data <naam> [uitmap] [waterstand.bin tijd]
// Met een waterstandbestand (float32, 257x257 punten op elke 8e cel) gaan de plaatjes over waterdiepte op dat moment.
import {readFileSync, writeFileSync, mkdirSync} from 'fs';
import {gunzipSync} from 'zlib';
import {laad, voorbereiden, tellen, meetAlles, meetBeeld, zetWaterstand} from '../docs/meten.mjs';

const [map, naam, uit = 'uitkomst', wlBestand, tijd] = process.argv.slice(2);
mkdirSync(uit, {recursive: true});
const bron = async (f) => { const b = readFileSync(`${map}/${f}`); const u = f.endsWith('.gz') ? gunzipSync(b) : b; return u.buffer.slice(u.byteOffset, u.byteOffset + u.byteLength); };
const D = await laad(bron, naam);
const voor = voorbereiden(D);
console.log('voorbereiding', voor);
const telling = wlBestand ? null : tellen(D);
if (telling) console.log(JSON.stringify(telling, null, 1));
const tijden = wlBestand ? null : await meetAlles(D, {log: r => console.log(`${r.km} km  ${r.vorm.padEnd(13)} ${r.ms.toFixed(1).padStart(8)} ms (mesh ${r.mesh_ms.toFixed(1)})  punten ${r.punten}  lijnen ${r.lijnen}`)});
if (!wlBestand) writeFileSync(`${uit}/${naam}.json`, JSON.stringify({voorbereiding: voor, telling, tijden, meta: D.meta}, null, 1));
// lijnen voor de plaatjes: 10 km-beeld, 2 en 5 m onder NAP, of 2 en 5 m waterdiepte op een moment
let niveaus = [-2, -5], achter = '';
if (wlBestand) {
    const g = new Float32Array(readFileSync(wlBestand).buffer.slice(0)), m = 257, n = D.n, wl = new Float32Array(n * n);
    for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) {
        const y = i / 8, x = j / 8, i0 = Math.min(m - 2, Math.floor(y)), j0 = Math.min(m - 2, Math.floor(x)), fy = y - i0, fx = x - j0;
        const a = g[i0 * m + j0], b = g[i0 * m + j0 + 1], c = g[(i0 + 1) * m + j0], d = g[(i0 + 1) * m + j0 + 1];
        wl[i * n + j] = (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy;
    }
    zetWaterstand(D, wl); niveaus = [2, 5]; achter = '-' + tijd.replace(/[^0-9T]/g, '');
}
const plaatjes = {tijd: tijd || null, lijnen: {}};
for (const vorm of ['current 200 m', 'uniform 20 m', 'uniform 40 m', 'uniform 80 m', 'quadtree', 'RTIN', 'Delatin', 'Delatin A'])
    plaatjes.lijnen[vorm] = meetBeeld(D, 10, vorm, {lijnen: true, niveaus}).stukken;
writeFileSync(`${uit}/${naam}${achter}-lijnen.json`, JSON.stringify(plaatjes));
