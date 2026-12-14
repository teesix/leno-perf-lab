#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Haal een vierkante uitsnede van de RWS-vaklodingen (20 m, Deltares OpenEarth) op, op volle resolutie.

Per uitsnede: N×N cellen van 20 m in RD rond een punt (lat/lon), per cel de nieuwste meting.
Uitvoer: ruw/<naam>.npz met z (int16, cm NAP, -32768 = geen meting), x0, y0 (RD van cel [0,0]),
de stap en de gebruikte kaartbladen. Rij 0 is het zuiden."""
import json, os, re, sys, urllib.request

import netCDF4
import numpy as np

CATALOGUS = "https://opendap.deltares.nl/thredds/catalog/opendap/rijkswaterstaat/vaklodingen/catalog.xml"
DAP = "https://opendap.deltares.nl/thredds/dodsC/opendap/rijkswaterstaat/vaklodingen/"


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def kaartbladen():
    with urllib.request.urlopen(CATALOGUS, timeout=120) as r:
        xml = r.read().decode()
    return sorted(set(re.findall(r'name="(vaklodingenKB[0-9_]+\.nc)"', xml)))

UITSNEDEN = {
    "vlie": (53.30, 5.08),
    "zoutkamperlaag": (53.45, 6.12),
}
N = 2049          # 2^11 + 1, past op RTIN; 41 km
STAP = 20.0
STOP_NA = 3


def nieuwste(ds):
    dagen = np.asarray(ds["time"][:], dtype=np.float64)
    laatste = None
    leeg = 0
    for t in np.argsort(dagen)[::-1]:
        z = np.ma.filled(ds["z"][t].astype(np.float64), np.nan)
        z[np.abs(z) > 1e3] = np.nan
        if laatste is None:
            laatste = np.full(z.shape, np.nan)
        nieuw = np.isfinite(z) & np.isnan(laatste)
        laatste[nieuw] = z[nieuw]
        leeg = 0 if nieuw.sum() > 0.001 * laatste.size else leeg + 1
        if leeg >= STOP_NA:
            break
    return laatste


def main():
    os.makedirs("ruw", exist_ok=True)
    namen = kaartbladen()
    log(f"{len(namen)} kaartbladen")
    # eerst per kaartblad het bereik (grof), en het RD-middelpunt per uitsnede
    bereik = {}
    for naam in namen:
        try:
            with netCDF4.Dataset(DAP + naam) as ds:
                la = np.ma.filled(ds["lat"][::25, ::25], np.nan)
                lo = np.ma.filled(ds["lon"][::25, ::25], np.nan)
                bereik[naam] = (np.nanmin(la), np.nanmax(la), np.nanmin(lo), np.nanmax(lo))
        except Exception as e:
            log(f"  {naam}: {e}")
    for uit, (lat, lon) in UITSNEDEN.items():
        midden = None
        for naam, (a, b, c, d) in bereik.items():
            if a <= lat <= b and c <= lon <= d:
                with netCDF4.Dataset(DAP + naam) as ds:
                    la = np.ma.filled(ds["lat"][:], np.nan)
                    lo = np.ma.filled(ds["lon"][:], np.nan)
                    k = np.nanargmin((la - lat) ** 2 + ((lo - lon) * 0.6) ** 2)
                    j, i = np.unravel_index(k, la.shape)
                    midden = (float(ds["x"][i]), float(ds["y"][j]))
                break
        if midden is None:
            log(f"{uit}: geen kaartblad op het middelpunt"); continue
        x0 = midden[0] - (N // 2) * STAP
        y0 = midden[1] - (N // 2) * STAP
        log(f"{uit}: RD-middelpunt {midden}")
        z = np.full((N, N), np.nan)
        gebruikt = []
        for naam, (a, b, c, d) in bereik.items():
            if b < lat - 0.15 or a > lat + 0.15 or d < lon - 0.25 or c > lon + 0.25:
                continue
            with netCDF4.Dataset(DAP + naam) as ds:
                xs = np.asarray(ds["x"][:], dtype=np.float64)
                ys = np.asarray(ds["y"][:], dtype=np.float64)
                ii = np.rint((xs - x0) / STAP).astype(int)
                jj = np.rint((ys - y0) / STAP).astype(int)
                ki = (ii >= 0) & (ii < N)
                kj = (jj >= 0) & (jj < N)
                if not ki.any() or not kj.any():
                    continue
                blad = nieuwste(ds)
            sub = blad[np.ix_(kj, ki)]
            doel = z[np.ix_(jj[kj], ii[ki])]
            neem = np.isfinite(sub) & np.isnan(doel)
            doel[neem] = sub[neem]
            z[np.ix_(jj[kj], ii[ki])] = doel
            gebruikt.append(naam)
            log(f"  {naam}: {int(neem.sum())} cellen")
        zi = np.where(np.isfinite(z), np.rint(z * 100), -32768).astype(np.int16)
        np.savez_compressed(f"ruw/{uit}.npz", z=zi, x0=x0, y0=y0, stap=STAP,
                            bladen=np.array(gebruikt))
        log(f"{uit}: {100 * np.isfinite(z).mean():.0f}% gevuld, {np.nanmin(z):.1f} tot {np.nanmax(z):.1f} m")
    json.dump({u: list(p) for u, p in UITSNEDEN.items()}, open("ruw/uitsneden.json", "w"))


if __name__ == "__main__":
    main()
