#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Proef 3: de 2 m- en 5 m-lijnen (NAP) per rastervorm naast elkaar, over de 20 m-bodem, 10 km-beeld.
Gebruik: python scripts/plaatjes.py <uitmap van meet.mjs> <datamap> <naam> <png>"""
import gzip, json, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

uit, data, naam, png = sys.argv[1:5]
meta = json.load(open(f"{data}/{naam}.json"))
n = meta["n"]
z = np.frombuffer(gzip.open(f"{data}/{naam}-z.bin.gz").read(), dtype="<i2").reshape(n, n) / 100
ok = np.frombuffer(gzip.open(f"{data}/{naam}-masker.bin.gz").read(), dtype=np.uint8).reshape(n, n) > 0
lijnen = json.load(open(f"{uit}/{naam}-lijnen.json"))
tijd = {(r["vorm"], r["km"]): r for r in json.load(open(f"{uit}/{naam}.json"))["tijden"]}
m = (n - 1) // 2
h = round(10000 / meta["stap"] / 2)      # het beeld zelf, zonder de marge
a, b = m - h, m + h
bg = np.where(ok, z, np.nan)[a:b + 1, a:b + 1]
vormen = list(lijnen)
fig, ax = plt.subplots(2, 3, figsize=(15, 10.4), dpi=110)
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
        as_.plot(p[:, 0], p[:, 1], lw=0.7, color="#d62728" if l["niv"] == -2 else "#111111")
    as_.set_xlim(a, b); as_.set_ylim(a, b)
    r = tijd.get((v, 10), {})
    sub = f" (fout {r['fout']} m)" if r.get("fout") else ""
    as_.set_title(f"{v}{sub}: {r.get('punten', 0):,} punten, {r.get('ms', 0):.0f} ms".replace(",", "."), fontsize=10)
ax.flat[-1].text(0.05, 0.6, f"{naam}, 10 km-beeld\nrood: 2 m onder NAP\nzwart: 5 m onder NAP\n"
                 "achtergrond: 20 m-metingen\n(wit = geen meting)", fontsize=12, transform=ax.flat[-1].transAxes)
fig.tight_layout()
fig.savefig(png)
