import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter
exec(open('curve.py').read().split("VB=[")[0])
def drempel(dr):
    Ws=np.geomspace(1.5,60,900); n=1+sum((Ws>=d/1000).astype(int) for d in dr)
    mpp=Ws*1000/PX; pe=20*n/mpp
    return Ws, np.where(n==1,uni20(Ws),T250*(P250/pe)**2)
fig,ax=plt.subplots(figsize=(10,5.6))
ax.set_xscale('log'); ax.set_yscale('log')
Ws=np.geomspace(1.5,60,900)
ax.plot(Ws,uni20(Ws),color='#9c9c9c',ls=':',lw=1.5); ax.annotate('alle punten (20 m)',(25,uni20(np.array([25.]))[0]),xytext=(-4,8),textcoords='offset points',ha='right',fontsize=9,color='#555')
ax.plot(W,ms['200'],color='#f47230',ls='--',lw=1.8); ax.annotate('huidig 200 m',(10,ms['200'][2]),xytext=(6,-10),textcoords='offset points',fontsize=9,color='#555')
for dr,c,lab in [([2000],'#c9a400','1 drempel (2 km)'),([2000,4900,7600,11000],'#ec4647','4 drempels (2 / 4,9 / 7,6 / 11 km)')]:
    w,t=drempel(dr); ax.plot(w,t,color=c,lw=2.2); ax.annotate(lab,(60,t[-1]),xytext=(-4,8),textcoords='offset points',ha='right',fontsize=9,color='#191919')
    for d in dr: ax.axvline(d/1000,color=c,lw=0.8,ls='--',alpha=.6)
w,p,st,t=curve(4.7,4.7); ax.plot(w,t,color='#00b894',lw=2.5); ax.annotate('doorlopende regel, 4,7 px per punt',(60,t[-1]),xytext=(-4,-14),textcoords='offset points',ha='right',fontsize=9,color='#191919')
ax.axhline(100,color='#999',lw=1,ls=':')
ax.grid(True,color='#e6e6e6'); ax.set_axisbelow(True)
for s in ['top','right']: ax.spines[s].set_visible(False)
ax.set_xticks([2,5,10,20,40]); ax.set_xticklabels(['2.000','5.000','10.000','20.000','40.000']); ax.xaxis.set_minor_formatter(NullFormatter())
ax.set_xlabel('Beeldbreedte op de tablet (m)'); ax.set_ylabel('Verwachte rekentijd (ms)'); ax.set_ylim(1,8000)
ax.set_title('Losse drempels houden de curve niet vlak: na de laatste drempel loopt hij weer kwadratisch op\nVlie, tablet [geschat uit de metingen]',fontsize=10)
fig.tight_layout(); fig.savefig('drempels.png',dpi=130)
for dr in ([2000],[2000,4900,7600,11000]):
    w,t=drempel(dr); print(dr,[round(float(t[np.argmin(abs(w-x))])) for x in (10,20,40)])
