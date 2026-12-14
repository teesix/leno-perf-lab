/*
 * Proef rastervormen: metingen (punten tellen, rekentijd per beeld). Node en browser.
 * GPL-3.0-or-later
 */
import {Rtin, quadFouten, quadMesh, driehoekContour} from './vormen.mjs';
import {contour, koppel} from './lijnen.mjs';

export const BEELDEN = [2, 4, 10, 20, 40];                     // km, breedte van het beeld
export const FOUT_BIJ = {2: 0.1, 4: 0.25, 10: 0.5, 20: 1.0, 40: 1.0}; // foutgrens (m) die bij die zoom past
export const NIVEAUS = [0, -1.8, -2, -5];                  // m NAP, vier dieptelijnen
// 'uniform 40 m' enz.: het 20 m-raster met punten overgeslagen (elke 2e, 4e, 8e cel), zonder middelen
export const VORMEN = ['current 200 m', 'uniform 20 m', 'uniform 40 m', 'uniform 80 m', 'uniform 160 m', 'quadtree', 'RTIN', 'Delatin', 'Delatin A'];
const nu = () => performance.now();

/** bron(naam) geeft een (uitgepakte) ArrayBuffer van docs/proef/data/<naam>. */
export async function laad(bron, naam) {
    const meta = JSON.parse(new TextDecoder().decode(await bron(`${naam}.json`, false)));
    const n = meta.n, k = Math.floor((n - 1) / 10);
    const zi = new Int16Array(await bron(`${naam}-z.bin.gz`)), ok = new Uint8Array(await bron(`${naam}-masker.bin.gz`));
    const z = new Float32Array(n * n);
    for (let i = 0; i < z.length; i++) z[i] = zi[i] / 100;
    const z2i = new Int16Array(await bron(`${naam}-200m.bin.gz`)), z200 = new Float32Array(k * k);
    for (let i = 0; i < z200.length; i++) z200[i] = z2i[i] === -32768 ? NaN : z2i[i] / 100;
    const delatin = {};
    for (const f of [...meta.fouten, ...(meta.mesh_a ? ['A'] : [])]) {
        const a = new Uint32Array(await bron(`${naam}-delatin-${f}.bin.gz`));
        let p = 1; const tegels = [];
        for (let q = 0; q < a[0]; q++) {
            const nv = a[p], nt = a[p + 1]; p += 2;
            tegels.push({v: Uint16Array.from(a.subarray(p, p + 2 * nv)), t: a.slice(p + 2 * nv, p + 2 * nv + 3 * nt)});
            p += 2 * nv + 3 * nt;
        }
        delatin[f] = tegels;
    }
    return {meta, n, k, z, ok, z200, delatin};
}

/** Waterstand op een moment (m, n x n, of null): de lijnen gaan dan over waterdiepte = waterstand - bodem,
 *  en de niveaus zijn dieptes (2 = 2 m water). Zonder waterstand: bodem t.o.v. NAP. */
export function zetWaterstand(D, wl) { D.wl = wl; }
const hoogte = (D, k) => D.wl ? D.wl[k] - D.z[k] : D.z[k];
const hoogte200 = (D, i, j) => {
    const z = D.z200[i * D.k + j];
    return D.wl ? D.wl[(i * 10 + 5) * D.n + j * 10 + 5] - z : z;
};

/** Eenmalig na het laden: RTIN- en quadtree-fouten per tegel. */
export function voorbereiden(D) {
    const {meta, n, z} = D, s = meta.tegel, nt = meta.tegels;
    D.rtin = new Rtin(s);
    D.tegelZ = []; D.rtinF = []; D.quadF = [];
    let tr = 0, tq = 0;
    for (let ti = 0; ti < nt; ti++) for (let tj = 0; tj < nt; tj++) {
        const a = new Float32Array(s * s);
        for (let i = 0; i < s; i++) a.set(z.subarray((ti * (s - 1) + i) * n + tj * (s - 1), (ti * (s - 1) + i) * n + tj * (s - 1) + s), i * s);
        D.tegelZ.push(a);
        let t0 = nu(); D.rtinF.push(D.rtin.fouten(a)); tr += nu() - t0;
        t0 = nu(); D.quadF.push(quadFouten(a, s)); tq += nu() - t0;
    }
    D.qIndex = new Uint32Array(s * s);
    return {rtin_ms: tr, quadtree_ms: tq, tegels: nt * nt};
}

function tegelMesh(D, vorm, q, fout) {
    if (vorm === 'RTIN') return D.rtin.mesh(D.rtinF[q], fout);
    if (vorm === 'quadtree') return quadMesh(D.quadF[q], D.meta.tegel, fout, D.qIndex);
    if (vorm === 'Delatin A') return D.delatin.A[q];      // één mesh, foutgrens per diepte
    return D.delatin[fout][q];
}

/** Proef 1: aantal punten over de hele uitsnede per vorm en foutgrens. */
export function tellen(D) {
    const uit = {metingen: D.meta.metingen, uniform_20m: D.n * D.n, fouten: {}};
    for (const f of D.meta.fouten) {
        const r = {};
        for (const vorm of ['quadtree', 'RTIN', 'Delatin']) {
            let nv = 0, nt = 0;
            for (let q = 0; q < D.meta.tegels ** 2; q++) { const m = tegelMesh(D, vorm, q, f); nv += m.v.length / 2; nt += m.t.length / 3; }
            r[vorm] = {punten: nv, driehoeken: nt};
        }
        uit.fouten[f] = r;
    }
    if (D.delatin.A) uit.delatin_A = D.delatin.A.reduce((a, m) => a + m.v.length / 2, 0);
    return uit;
}

/** Eén beeld van km breed (plus 25% marge, zoals in de app) rond het midden, met één vorm.
 *  Geeft tijden (ms) en tellingen; met lijnen=true ook de lijnen in 20 m-cellen (kolom, rij). */
export function meetBeeld(D, km, vorm, {fout = FOUT_BIJ[km], lijnen = false, niveaus = NIVEAUS} = {}) {
    const n = D.n, m = (n - 1) / 2, h = Math.min(m, Math.round(km * 1000 / D.meta.stap / 2 * 1.25));
    const i0 = m - h, i1 = m + h;   // zelfde grenzen voor rijen en kolommen
    const t0 = nu();
    let stukken = [], punten = 0, tMesh = 0;
    const res = [];
    if (vorm === 'current 200 m' || vorm.startsWith('uniform')) {
        const grof = vorm === 'current 200 m', st = grof ? 1 : Math.round(parseInt(vorm.slice(8)) / 20);
        const f = grof ? 10 : st, N = grof ? D.k : n;
        const a0 = grof ? Math.max(0, Math.floor(i0 / 10)) : Math.max(0, Math.floor(i0 / st) * st);
        const b0 = grof ? Math.min(N - 1, Math.ceil(i1 / 10)) : Math.min(N - 1, Math.ceil(i1 / st) * st);
        const w = grof ? b0 - a0 + 1 : Math.floor((b0 - a0) / st) + 1, a = grof ? a0 : a0 / st;
        const veld = new Float32Array(w * w);
        for (let i = 0; i < w; i++) for (let j = 0; j < w; j++) {
            if (grof) { veld[i * w + j] = hoogte200(D, a0 + i, a0 + j); continue; }
            const k = (a0 + i * st) * N + a0 + j * st;
            veld[i * w + j] = D.ok[k] ? hoogte(D, k) : NaN;
        }
        tMesh = nu() - t0; punten = w * w;
        for (const niv of niveaus) {
            const s = contour(veld, w, w, niv);
            res.push(koppel(s).length);
            if (lijnen) for (const l of koppel(s)) stukken.push({niv, gesloten: l.gesloten, punten: l.punten.map(([x, y]) => [(a + x) * f, (a + y) * f])});
        }
    } else {
        const s = D.meta.tegel - 1, nt = D.meta.tegels, per = niveaus.map(() => []);
        for (let ti = Math.floor(i0 / s); ti <= Math.min(nt - 1, Math.floor((i1 - 1) / s)); ti++) {
            for (let tj = Math.floor(i0 / s); tj <= Math.min(nt - 1, Math.floor((i1 - 1) / s)); tj++) {
                const q = ti * nt + tj, tm = nu();
                const mesh = tegelMesh(D, vorm, q, fout);
                tMesh += nu() - tm;
                const nv = mesh.v.length / 2, gx = new Float64Array(nv), gy = new Float64Array(nv), hh = new Float32Array(nv), ok = new Uint8Array(nv);
                for (let p = 0; p < nv; p++) {
                    const x = tj * s + mesh.v[2 * p], y = ti * s + mesh.v[2 * p + 1], k = y * n + x;
                    gx[p] = x; gy[p] = y; hh[p] = hoogte(D, k); ok[p] = D.ok[k];
                }
                // alleen driehoeken die het beeld raken
                const t = [];
                for (let k = 0; k < mesh.t.length; k += 3) {
                    const a = mesh.t[k], b = mesh.t[k + 1], c = mesh.t[k + 2];
                    if (Math.max(gx[a], gx[b], gx[c]) < i0 || Math.min(gx[a], gx[b], gx[c]) > i1 ||
                        Math.max(gy[a], gy[b], gy[c]) < i0 || Math.min(gy[a], gy[b], gy[c]) > i1) continue;
                    t.push(a, b, c);
                }
                for (let p = 0; p < nv; p++) if (gx[p] >= i0 && gx[p] <= i1 && gy[p] >= i0 && gy[p] <= i1) punten++;
                niveaus.forEach((niv, w) => driehoekContour(gx, gy, hh, ok, t, niv, per[w]));
            }
        }
        per.forEach((s, w) => {
            const l = koppel(s);
            res.push(l.length);
            if (lijnen) for (const x of l) stukken.push({niv: niveaus[w], gesloten: x.gesloten, punten: x.punten});
        });
    }
    return {vorm, km, fout: vorm.startsWith('current') || vorm.startsWith('uniform') ? null : vorm === 'Delatin A' ? '0.25/1' : fout,
            ms: nu() - t0, mesh_ms: tMesh, punten, lijnen: res.reduce((a, b) => a + b, 0), stukken: lijnen ? stukken : undefined};
}

/** Proef 2: elk beeld herhaald meten, gemiddelde tijd. log(tekst) voor voortgang. */
export async function meetAlles(D, {herhaal = 5, log = () => {}, vormen = VORMEN, beelden = BEELDEN} = {}) {
    const uit = [];
    if (!D.delatin.A) vormen = vormen.filter(v => v !== 'Delatin A');
    for (const km of beelden) for (const vorm of vormen) {
        meetBeeld(D, km, vorm);                          // opwarmen
        let ms = 0, mesh = 0, r;
        for (let k = 0; k < herhaal; k++) { r = meetBeeld(D, km, vorm); ms += r.ms; mesh += r.mesh_ms; }
        const rij = {...r, ms: ms / herhaal, mesh_ms: mesh / herhaal};
        uit.push(rij);
        log(rij);
        await new Promise(z => setTimeout(z, 0));       // browser laten ademen
    }
    return uit;
}
