/*
 * Proef rastervormen: RTIN, quadtree, Delatin-meshes en contouren uit driehoeken.
 * Werkt in Node en in de browser. Alleen onderzoek.
 * RTIN volgt de aanpak van Martini (Mapbox, ISC-licentie), hier opnieuw geschreven.
 * GPL-3.0-or-later
 */

// ---------- RTIN ----------
/** Vaste driehoekshiërarchie voor een tegel van size x size punten (size = 2^k + 1). */
export class Rtin {
    constructor(size) {
        this.size = size;
        const t = size - 1;
        this.aantal = t * t * 2 - 2;
        this.ouders = this.aantal - t * t;
        this.coords = new Uint16Array(this.aantal * 4);
        for (let i = 0; i < this.aantal; i++) {
            let id = i + 2, ax = 0, ay = 0, bx = 0, by = 0, cx = 0, cy = 0;
            if (id & 1) { bx = by = cx = t; } else { ax = ay = cy = t; }
            while ((id >>= 1) > 1) {
                const mx = (ax + bx) >> 1, my = (ay + by) >> 1;
                if (id & 1) { bx = ax; by = ay; ax = cx; ay = cy; } else { ax = bx; ay = by; bx = cx; by = cy; }
                cx = mx; cy = my;
            }
            const k = i * 4;
            this.coords[k] = ax; this.coords[k + 1] = ay; this.coords[k + 2] = bx; this.coords[k + 3] = by;
        }
        this.index = new Uint32Array(size * size);
    }

    /** Fout per punt (eenmalig per tegel): hoe ver het punt afwijkt als zijn driehoek niet gesplitst wordt. */
    fouten(z) {
        const {size, aantal, ouders, coords} = this;
        const f = new Float32Array(size * size);
        for (let i = aantal - 1; i >= 0; i--) {
            const k = i * 4, ax = coords[k], ay = coords[k + 1], bx = coords[k + 2], by = coords[k + 3];
            const mx = (ax + bx) >> 1, my = (ay + by) >> 1, cx = mx + my - ay, cy = my + ax - mx;
            const m = my * size + mx;
            let e = Math.abs((z[ay * size + ax] + z[by * size + bx]) / 2 - z[m]);
            if (i < ouders) {
                e = Math.max(e, f[((ay + cy) >> 1) * size + ((ax + cx) >> 1)], f[((by + cy) >> 1) * size + ((bx + cx) >> 1)]);
            }
            if (e > f[m]) f[m] = e;
        }
        return f;
    }

    /** Mesh bij een foutgrens: {v: [x,y,...] in de tegel, t: [a,b,c,...]}. */
    mesh(f, maxFout) {
        const {size, index} = this, max = size - 1;
        index.fill(0);
        let nv = 0, nt = 0;
        const tel = (ax, ay, bx, by, cx, cy) => {
            const mx = (ax + bx) >> 1, my = (ay + by) >> 1;
            if (Math.abs(ax - cx) + Math.abs(ay - cy) > 1 && f[my * size + mx] > maxFout) {
                tel(cx, cy, ax, ay, mx, my); tel(bx, by, cx, cy, mx, my);
            } else {
                for (const k of [ay * size + ax, by * size + bx, cy * size + cx]) if (!index[k]) index[k] = ++nv;
                nt++;
            }
        };
        tel(0, 0, max, max, max, 0); tel(max, max, 0, 0, 0, max);
        const v = new Uint16Array(nv * 2), t = new Uint32Array(nt * 3);
        let n = 0;
        const zet = (ax, ay, bx, by, cx, cy) => {
            const mx = (ax + bx) >> 1, my = (ay + by) >> 1;
            if (Math.abs(ax - cx) + Math.abs(ay - cy) > 1 && f[my * size + mx] > maxFout) {
                zet(cx, cy, ax, ay, mx, my); zet(bx, by, cx, cy, mx, my);
            } else {
                for (const [x, y] of [[ax, ay], [bx, by], [cx, cy]]) {
                    const a = index[y * size + x] - 1;
                    v[2 * a] = x; v[2 * a + 1] = y; t[n++] = a;
                }
            }
        };
        zet(0, 0, max, max, max, 0); zet(max, max, 0, 0, 0, max);
        return {v, t};
    }
}

// ---------- Quadtree ----------
/** Fout per blok, per niveau (blokgrootte 2^s): afwijking van het bilineaire vlak uit de 4 hoeken,
 *  en minstens de fout van de kinderen. Eenmalig per tegel. */
export function quadFouten(z, size) {
    const t = size - 1, niveaus = [];
    for (let s = 1; (1 << s) <= t; s++) {
        const b = 1 << s, n = t / b, f = new Float32Array(n * n);
        for (let bi = 0; bi < n; bi++) for (let bj = 0; bj < n; bj++) {
            const i0 = bi * b, j0 = bj * b;
            const c00 = z[i0 * size + j0], c01 = z[i0 * size + j0 + b], c10 = z[(i0 + b) * size + j0], c11 = z[(i0 + b) * size + j0 + b];
            let e = 0;
            for (let i = 0; i <= b; i++) {
                const fy = i / b, l = c00 + (c10 - c00) * fy, r = c01 + (c11 - c01) * fy, rij = (i0 + i) * size + j0;
                for (let j = 0; j <= b; j++) {
                    const d = Math.abs(l + (r - l) * (j / b) - z[rij + j]);
                    if (d > e) e = d;
                }
            }
            if (s > 1) {
                const k = niveaus[s - 2], m = n * 2;
                e = Math.max(e, k[(2 * bi) * m + 2 * bj], k[(2 * bi) * m + 2 * bj + 1], k[(2 * bi + 1) * m + 2 * bj], k[(2 * bi + 1) * m + 2 * bj + 1]);
            }
            f[bi * n + bj] = e;
        }
        niveaus.push(f);
    }
    return niveaus;
}

/** Quadtree-mesh bij een foutgrens: elk blad wordt twee driehoeken (scheuren aan de randen genegeerd). */
export function quadMesh(niveaus, size, maxFout, index = new Uint32Array(size * size)) {
    index.fill(0);
    const v = [], t = [];
    const punt = (x, y) => {
        const k = y * size + x;
        if (!index[k]) { v.push(x, y); index[k] = v.length / 2; }
        return index[k] - 1;
    };
    const deel = (s, bi, bj) => {
        const b = 1 << s;
        if (s > 0 && niveaus[s - 1][bi * ((size - 1) >> s) + bj] > maxFout) {
            deel(s - 1, 2 * bi, 2 * bj); deel(s - 1, 2 * bi, 2 * bj + 1); deel(s - 1, 2 * bi + 1, 2 * bj); deel(s - 1, 2 * bi + 1, 2 * bj + 1);
            return;
        }
        const x0 = bj * b, y0 = bi * b;
        const a = punt(x0, y0), c = punt(x0 + b, y0), d = punt(x0 + b, y0 + b), e = punt(x0, y0 + b);
        t.push(a, c, d, a, d, e);
    };
    deel(niveaus.length, 0, 0);
    return {v: Uint16Array.from(v), t: Uint32Array.from(t)};
}

// ---------- Contouren uit driehoeken (marching triangles) ----------
/**
 * Stukjes contour [x1,y1,x2,y2] uit een driehoeksmesh. gx/gy: globale coördinaten per punt,
 * h: hoogte per punt, ok: 1 als het punt een echte meting is (driehoeken met een gat worden overgeslagen).
 * Het snijpunt op een zijde wordt altijd van het punt met de laagste sleutel uit berekend, zodat buren
 * (ook in een andere tegel) exact hetzelfde punt vinden en koppel() de stukjes aan elkaar kan zetten.
 */
export function driehoekContour(gx, gy, h, ok, t, niveau, uit = []) {
    const snij = (a, b) => {
        if (gx[a] * 1e5 + gy[a] > gx[b] * 1e5 + gy[b]) { const c = a; a = b; b = c; }
        const f = (niveau - h[a]) / (h[b] - h[a]);
        return [gx[a] + (gx[b] - gx[a]) * f, gy[a] + (gy[b] - gy[a]) * f];
    };
    for (let k = 0; k < t.length; k += 3) {
        const a = t[k], b = t[k + 1], c = t[k + 2];
        if (!ok[a] || !ok[b] || !ok[c]) continue;
        const code = (h[a] > niveau ? 1 : 0) | (h[b] > niveau ? 2 : 0) | (h[c] > niveau ? 4 : 0);
        if (code === 0 || code === 7) continue;
        let p, q;
        if (code === 1 || code === 6) { p = snij(a, b); q = snij(a, c); }
        else if (code === 2 || code === 5) { p = snij(b, a); q = snij(b, c); }
        else { p = snij(c, a); q = snij(c, b); }
        uit.push([p[0], p[1], q[0], q[1]]);
    }
    return uit;
}
