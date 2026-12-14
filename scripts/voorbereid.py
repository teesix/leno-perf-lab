#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Zet een 20 m-uitsnede (ruw/<naam>.npz) om naar bestanden voor de meetpagina.

Uitvoer in docs/data/:
  <naam>.json            beschrijving (grootte, stap, tegels, foutgrenzen, bestandsgroottes)
  <naam>-z.bin.gz        int16 cm NAP, 2049x2049, gaten gevuld met de dichtstbijzijnde meting
  <naam>-masker.bin.gz   uint8, 1 = echte meting
  <naam>-200m.bin.gz     int16 cm, gemiddelde per 10x10 cellen (het huidige raster, ter vergelijking)
  <naam>-delatin-<fout>.bin.gz  per tegel van 257x257 een Delatin-mesh (uint32: aantal tegels, dan per
                                tegel nv, nt, 2*nv coordinaten in de tegel, 3*nt indexen)
Delatin wordt hier gemaakt (op de server), RTIN en quadtree in de browser zelf.
Gebruik: python scripts/voorbereid.py ruw/vlie.npz [...]"""
import gzip, json, os, sys, warnings

import numpy as np
from scipy.ndimage import distance_transform_edt
from pydelatin import Delatin

TEGEL = 257
FOUTEN = [0.1, 0.25, 0.5, 1.0]
# Mesh A: foutgrens per diepte. Boven ONDIEP (m NAP: platen en ondiep water) wordt de hoogte REK keer uitgerekt,
# zodat een foutgrens van 1 m daar 0,25 m wordt; dieper blijft 1 m.
ONDIEP, REK, FOUT_A = -4.0, 4.0, 1.0
UIT = "docs/data"


def schrijf(naam, arr):
    data = gzip.compress(np.ascontiguousarray(arr).tobytes(), 6)
    open(os.path.join(UIT, naam), "wb").write(data)
    return len(data)


def main(pad):
    naam = os.path.splitext(os.path.basename(pad))[0]
    d = np.load(pad)
    zc = d["z"].astype(np.float64)
    masker = zc != -32768
    n = zc.shape[0]
    assert zc.shape == (n, n) and (n - 1) % (TEGEL - 1) == 0, zc.shape
    # gaten vullen met de dichtstbijzijnde meting, zodat de meshes daar vlak en dus goedkoop zijn
    _, (ii, jj) = distance_transform_edt(~masker, return_indices=True)
    z = zc[ii, jj] / 100.0
    grootte = {"z": schrijf(f"{naam}-z.bin.gz", np.rint(z * 100).astype("<i2")),
               "masker": schrijf(f"{naam}-masker.bin.gz", masker.astype(np.uint8))}
    # het huidige 200 m-raster van hetzelfde gebied (gemiddelde van de echte metingen per 10x10)
    k = (n - 1) // 10
    blok = np.where(masker, zc, np.nan)[:k * 10, :k * 10].reshape(k, 10, k, 10)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")   # blokken zonder meting geven NaN
        gem = np.nanmean(blok, axis=(1, 3))
    grootte["200m"] = schrijf(f"{naam}-200m.bin.gz", np.where(np.isfinite(gem), np.rint(gem), -32768).astype("<i2"))
    nt = (n - 1) // (TEGEL - 1)
    tellingen = {}
    for fout in FOUTEN:
        stukken = [np.array([nt * nt], dtype="<u4")]
        nv_tot = 0
        for ti in range(nt):
            for tj in range(nt):
                sub = z[ti * 256:ti * 256 + TEGEL, tj * 256:tj * 256 + TEGEL].astype(np.float32)
                m = Delatin(sub, max_error=fout)
                v = m.vertices[:, :2].astype(np.int64)
                v[:, 1] = TEGEL - 1 - v[:, 1]          # Delatin telt y van onder; wij in rijen
                t = m.triangles.astype("<u4")
                stukken += [np.array([len(v), len(t)], dtype="<u4"), v.astype("<u4").ravel(), t.ravel()]
                nv_tot += len(v)
        grootte[f"delatin-{fout:g}"] = schrijf(f"{naam}-delatin-{fout:g}.bin.gz", np.concatenate(stukken))
        tellingen[f"{fout:g}"] = nv_tot
        print(f"{naam}: delatin {fout} m: {nv_tot} punten", file=sys.stderr)
    # mesh A
    rek = np.where(z > ONDIEP, ONDIEP + REK * (z - ONDIEP), z)
    stukken = [np.array([nt * nt], dtype="<u4")]
    nv_a = 0
    for ti in range(nt):
        for tj in range(nt):
            sub = rek[ti * 256:ti * 256 + TEGEL, tj * 256:tj * 256 + TEGEL].astype(np.float32)
            m = Delatin(sub, max_error=FOUT_A)
            v = m.vertices[:, :2].astype(np.int64)
            v[:, 1] = TEGEL - 1 - v[:, 1]
            t = m.triangles.astype("<u4")
            stukken += [np.array([len(v), len(t)], dtype="<u4"), v.astype("<u4").ravel(), t.ravel()]
            nv_a += len(v)
    grootte["delatin-A"] = schrijf(f"{naam}-delatin-A.bin.gz", np.concatenate(stukken))
    tellingen["A"] = nv_a
    print(f"{naam}: delatin A (0,25 m boven {ONDIEP} m NAP, anders 1 m): {nv_a} punten", file=sys.stderr)
    json.dump({"naam": naam, "mesh_a": {"ondiep": ONDIEP, "rek": REK, "fout": FOUT_A}, "n": n, "stap": float(d["stap"]), "x0": float(d["x0"]), "y0": float(d["y0"]),
               "tegel": TEGEL, "tegels": nt, "fouten": FOUTEN, "metingen": int(masker.sum()),
               "bytes": grootte, "delatin_punten": tellingen,
               "bladen": [str(b) for b in d["bladen"]]},
              open(os.path.join(UIT, f"{naam}.json"), "w"), indent=1)


if __name__ == "__main__":
    os.makedirs(UIT, exist_ok=True)
    for p in sys.argv[1:]:
        main(p)
    # lijst voor de meetpagina
    namen = sorted(f[:-5] for f in os.listdir(UIT) if f.endswith(".json") and f != "gebieden.json")
    json.dump(namen, open(os.path.join(UIT, "gebieden.json"), "w"))
