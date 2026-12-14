#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Proef 3: de 2 m- en 5 m-lijnen per rastervorm naast elkaar, over de 20 m-bodem, 10 km-beeld.
Zonder tijd: bodem t.o.v. NAP. Met tijd: waterdiepte op dat moment (lijnenbestand <naam>-<tijd>-lijnen.json).
Gebruik: python scripts/plaatjes.py <uitmap van meet.mjs> <datamap> <naam> <png> [lijnenbestand]"""
import gzip, json, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

uit, data, naam, png = sys.argv[1:5]
lbestand = sys.argv[5] if len(sys.argv) > 5 else f"{uit}/{naam}-lijnen.json"
meta = json.load(open(f"{data}/{naam}.json"))
n = meta["n"]
z = np.frombuffer(gzip.open(f"{data}/{naam}-z.bin.gz").read(), dtype="<i2").reshape(n, n) / 100
ok = np.frombuffer(gzip.open(f"{data}/{naam}-masker.bin.gz").read(), dtype=np.uint8).reshape(n, n) > 0
alles = json.load(open(lbestand))
tijdstip = alles.get("tijd")
lijnen = alles["lijnen"]
tijd = {} if tijdstip else {(r["vorm"], r["km"]): r for r in json.load(open(f"{uit}/{naam}.json"))["tijden"]}
m = (n - 1) // 2
h = round(10000 / meta["stap"] / 2)      # het beeld zelf, zonder de marge
a, b = m - h, m + h
bg = np.where(ok, z, np.nan)[a:b + 1, a:b + 1]
vormen = list(lijnen)
fig, ax = plt.subplots(2, 4, figsize=(20, 10.4), dpi=110)
for k, as_ in enumerate(ax.flat):
    as_.set_xticks([]); as_.set_yticks([])
    if k >= len(vormen):
        as_.axis("off"); continue
    v = vormen[k]
    as_.imshow(bg, origin="lower", extent=(a, b, a, b), cmap="Blues_r", vmin=-25, vmax=3, interpolation="nearest")
    for l in lijnen[v]:
        p = np.array(l["punten"])
        if len(p) < 2:
            continue
        as_.plot(p[:, 0], p[:, 1], lw=0.7, color="#d62728" if abs(l["niv"]) == 2 else "#111111")
    as_.set_xlim(a, b); as_.set_ylim(a, b)
    r = tijd.get((v, 10), {})
    fout = {"quadtree": 0.5, "RTIN": 0.5, "Delatin": 0.5, "Delatin A": "0,25/1"}.get(v)
    sub = f" (fout {fout} m)" if fout else ""
    extra = f": {r.get('punten', 0):,} punten, {r.get('ms', 0):.0f} ms".replace(",", ".") if not tijdstip else ""
    as_.set_title(f"{v}{sub}{extra}", fontsize=10)
soort = (f"waterdiepte op {tijdstip}\nrood: 2 m water\nzwart: 5 m water\n" if tijdstip
         else "rood: 2 m onder NAP\nzwart: 5 m onder NAP\n")
ax.flat[-1].text(0.05, 0.6, f"{naam}, 10 km-beeld\n{soort}"
                 "achtergrond: 20 m-metingen\n(wit = geen meting)", fontsize=12, transform=ax.flat[-1].transAxes)
fig.tight_layout()
fig.savefig(png)
