import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter
from matplotlib.lines import Line2D
exec(open('plot.py').read().split("C={")[0])
C={'20':'#257de0','200':'#f47230',250:'#00b894',125:'#6a4ce2',500:'#ec4647'}
def stijl(ax):
    ax.set_yscale('log'); ax.grid(True,which='major',color='#e6e6e6',lw=0.8); ax.set_axisbelow(True)
    for s in ['top','right']: ax.spines[s].set_visible(False)
    ax.axhline(100,color='#999',lw=1,ls=':')
# Figuur 1: gemeten, tegen drie schalen
fig,axs=plt.subplots(1,3,figsize=(15,5),sharey=True)
for ax,(f,lab,log) in zip(axs,[(lambda w:np.asarray(w,float),'Beeldbreedte (km)',True),(zoom,'Zoomniveau (53,3° N)',False),(schaal,'Schaal 1:x (aanname 1 css-px = 0,159 mm)',True)]):
    stijl(ax)
    for k,c in [('160','#c4c4c4'),('80','#a6a6a6'),('40','#888888')]:
        ax.plot(f(W),ms[k],color=c,lw=1.5,marker='o',ms=4)
        ax.annotate(f'{k} m',(f(W)[-1],ms[k][-1]),xytext=(6,0),textcoords='offset points',fontsize=8,color='#666',va='center')
    ax.plot(f(W),ms['20'],color=C['20'],lw=2.5,marker='o',ms=7,mec='white',mew=1.5)
    ax.annotate('20 m',(f(W)[-1],ms['20'][-1]),xytext=(6,0),textcoords='offset points',fontsize=9,color='#191919',va='center')
    ax.plot(f(W),ms['200'],color=C['200'],lw=2.5,marker='o',ms=7,mec='white',mew=1.5)
    ax.annotate('200 m',(f(W)[-1],ms['200'][-1]),xytext=(6,0),textcoords='offset points',fontsize=9,color='#191919',va='center')
    if log: ax.set_xscale('log'); ax.xaxis.set_minor_formatter(NullFormatter())
    if f is zoom: ax.invert_xaxis(); ax.set_xticks([16,15,14,13,12,11])
    ax.set_xlabel(lab)
axs[0].set_xticks(W); axs[0].set_xticklabels([str(w) for w in W])
axs[2].set_xticks(schaal(W)); axs[2].set_xticklabels([f'{int(round(s,-3)/1000)}k' for s in schaal(W)])
axs[0].set_ylabel('Rekentijd per herberekening (ms)'); axs[0].text(2.05,112,'100 ms',fontsize=8,color='#666')
h=[Line2D([],[],color=C['20'],lw=2.5,marker='o',label='uniform 20 m, alle punten'),Line2D([],[],color=C['200'],lw=2.5,marker='o',label='huidig 200 m (gemiddeld)'),
   Line2D([],[],color='#888',lw=1.5,marker='o',label='uniform, vaste stap 40 / 80 / 160 m')]
fig.legend(handles=h,loc='lower center',ncol=3,frameon=False,fontsize=9)
fig.suptitle('Vlie, tablet, gemeten (gemiddelde 17:15 en 17:19). Bij elke vaste stap stijgt de rekentijd met het kwadraat van de breedte.\nBij 40 km is het beeld afgekapt op het gebied van 41 km; de echte waarden liggen daar ≈ 1,5× hoger.',fontsize=11)
fig.tight_layout(rect=(0,0.07,1,0.93)); fig.savefig('schaal-gemeten.png',dpi=130); plt.close(fig)
# Figuur 2: stap schaalt mee
fig,ax=plt.subplots(figsize=(10,5.6)); stijl(ax)
ax.plot(W,ms['20'],color=C['20'],lw=2.5,marker='o',ms=7,mec='white',mew=1.5)
ax.annotate('uniform 20 m',(40,ms['20'][-1]),xytext=(6,0),textcoords='offset points',fontsize=9,va='center')
ax.plot(W,ms['200'],color=C['200'],lw=2.5,marker='o',ms=7,mec='white',mew=1.5)
ax.annotate('huidig 200 m',(40,ms['200'][-1]),xytext=(6,0),textcoords='offset points',fontsize=9,va='center')
for R in [125,250,500]:
    Ws,t=kromme(R); ax.plot(Ws,t,color=C[R],lw=2,ls='--')
    ax.plot([w for w,_ in meet[R] if w<40],[t for w,t in meet[R] if w<40],'o',color=C[R],ms=8,mec='white',mew=1.5)
    ax.plot([w for w,_ in meet[R] if w==40],[t for w,t in meet[R] if w==40],'o',color=C[R],ms=8,mfc='white',mew=2)
    ax.annotate(f'{R} punten over het beeld',(40,t[-1]),xytext=(6,-8 if R==125 else 0),textcoords='offset points',fontsize=9,va='center')
ax.set_xscale('log'); ax.xaxis.set_minor_formatter(NullFormatter()); ax.set_xticks([2,4,6,10,20,40]); ax.set_xticklabels(['2','4','6','10','20','40'])
ax.set_xlim(1.8,70); ax.set_xlabel('Beeldbreedte (km)'); ax.set_ylabel('Rekentijd per herberekening (ms)')
ax.text(1.9,112,'100 ms',fontsize=8,color='#666')
ax.set_title('Stap schaalt mee met de breedte (stap = 20 m × n, n = breedte / (punten × 20 m), naar boven afgerond)\nDichte bolletjes gemeten op de tablet; open bolletjes bij 40 km zijn afgekapt (gebied 41 km, beeld met marge 50 km); stippellijn afgeleid',fontsize=10)
fig.tight_layout(); fig.savefig('schaal-meeschalend.png',dpi=130)
