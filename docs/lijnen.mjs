/*
 * Contouren uit een regelmatig raster (marching squares) en het koppelen van losse stukjes tot lijnen.
 * GPL-3.0-or-later
 */

/** Stukjes [x1,y1,x2,y2] in rastercoördinaten (kolom, rij) voor één niveau. NaN = geen gegeven. */
export function contour(w, nrij, nkol, niveau) {
    const uit = [];
    const f = (a, b) => (niveau - a) / (b - a);
    for (let i = 0; i < nrij - 1; i++) {
        for (let j = 0; j < nkol - 1; j++) {
            const k = i * nkol + j;
            const a = w[k], b = w[k + 1], c = w[k + nkol + 1], d = w[k + nkol];
            if (isNaN(a) || isNaN(b) || isNaN(c) || isNaN(d)) continue;
            const code = (a > niveau ? 1 : 0) | (b > niveau ? 2 : 0) | (c > niveau ? 4 : 0) | (d > niveau ? 8 : 0);
            if (code === 0 || code === 15) continue;
            const o = () => [j + f(a, b), i], r = () => [j + 1, i + f(b, c)], bo = () => [j + f(d, c), i + 1], l = () => [j, i + f(a, d)];
            const s = (p, q) => { const P = p(), Q = q(); uit.push([P[0], P[1], Q[0], Q[1]]); };
            switch (code) {
                case 1: case 14: s(l, o); break;
                case 2: case 13: s(o, r); break;
                case 3: case 12: s(l, r); break;
                case 4: case 11: s(r, bo); break;
                case 6: case 9: s(o, bo); break;
                case 7: case 8: s(l, bo); break;
                case 5: s(l, o); s(r, bo); break;
                case 10: s(o, r); s(l, bo); break;
            }
        }
    }
    return uit;
}

/** Losse stukjes met gelijke eindpunten aan elkaar zetten: [{punten, gesloten}]. */
export function koppel(stukken) {
    const sl = (x, y) => x + ',' + y;
    const bij = new Map();
    const voeg = (k, n) => { const l = bij.get(k); if (l) l.push(n); else bij.set(k, [n]); };
    stukken.forEach(([x1, y1, x2, y2], n) => { voeg(sl(x1, y1), n); voeg(sl(x2, y2), n); });
    const gebruikt = new Uint8Array(stukken.length);
    const volgende = (k) => (bij.get(k) || []).find(n => !gebruikt[n]);
    const lijnen = [];
    for (let s = 0; s < stukken.length; s++) {
        if (gebruikt[s]) continue;
        gebruikt[s] = 1;
        const [x1, y1, x2, y2] = stukken[s];
        const kop = [[x1, y1]], staart = [[x2, y2]];
        for (const [rij, eind] of [[staart, () => staart[staart.length - 1]], [kop, () => kop[kop.length - 1]]]) {
            for (;;) {
                const p = eind(), n = volgende(sl(p[0], p[1]));
                if (n === undefined) break;
                gebruikt[n] = 1;
                const [a1, b1, a2, b2] = stukken[n];
                rij.push(a1 === p[0] && b1 === p[1] ? [a2, b2] : [a1, b1]);
            }
        }
        const punten = kop.reverse().concat(staart), e = punten[0], z = punten[punten.length - 1];
        lijnen.push({punten, gesloten: punten.length > 2 && e[0] === z[0] && e[1] === z[1]});
    }
    return lijnen;
}
