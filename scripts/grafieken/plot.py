import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from d import *
PX=1177; LAT=53.3; PXMM=0.159
def zoom(W): return np.log2(156543.03*np.cos(np.radians(LAT))/(np.asarray(W)*1000/PX))
def schaal(W): return (np.asarray(W)*1000/PX)/(PXMM/1000)
# meeschalende stap: R = beeldbreedte / stap (punten over het beeld)
meet={125:[(10,ms['80'][2]),(20,ms['160'][3])],250:[(10,ms['40'][2]),(20,ms['80'][3]),(40,ms['160'][4])],
      500:[(10,ms['20'][2]),(20,ms['40'][3]),(40,ms['80'][4])]}
def kromme(R):
    Ws=np.geomspace(2,40,600); tR=np.mean([t for w,t in meet[R] if w<40])
    n=np.maximum(1,np.ceil(Ws*1000/R/20)); r=(Ws*1000/(20*n))/R
    t=tR*r**2
    alle=np.exp(np.interp(np.log(Ws),np.log(W[:4]),np.log(ms['20'][:4])))
    return Ws, np.where(n==1, np.minimum(alle, t if False else alle), t)
C={'20':'#257de0','200':'#f47230',250:'#00b894',125:'#6a4ce2',500:'#ec4647'}
fig,axs=plt.subplots(1,3,figsize=(15,5.2),sharey=True)
for ax,(f,lab,log) in zip(axs,[(lambda w:np.asarray(w),'Beeldbreedte (km)',True),(zoom,'Zoomniveau (Web Mercator, 53,3° N)',False),(schaal,'Schaal 1:x (aanname 1 css-px = 0,159 mm)',True)]):
    for k,c in [('160','#c9c9c9'),('80','#b0b0b0'),('40','#969696')]:
        ax.plot(f(W),ms[k],color=c,lw=1.5,marker='o',ms=4,zorder=2)
        ax.annotate(f'vast {k} m',(f(W)[-1],ms[k][-1]),xytext=(6,0),textcoords='offset points',fontsize=8,color='#666',va='center')
    for R in [125,250,500]:
        Ws,t=kromme(R); ax.plot(f(Ws),t,color=C[R],lw=2,ls='--',zorder=3)
        mx=[f(w) for w,_ in meet[R]]; ax.plot(mx,[t for _,t in meet[R]],'o',color=C[R],ms=8,mec='white',mew=1.5,zorder=4)
    ax.plot(f(W),ms['20'],color=C['20'],lw=2.5,marker='o',ms=7,mec='white',mew=1.5,label='uniform 20 m (alle punten)',zorder=5)
    ax.plot(f(W),ms['200'],color=C['200'],lw=2.5,marker='o',ms=7,mec='white',mew=1.5,label='huidig 200 m',zorder=5)
    ax.set_yscale('log'); ax.set_xlabel(lab,fontsize=10)
    if log: ax.set_xscale('log')
    if f is zoom: ax.invert_xaxis()
    ax.grid(True,which='major',color='#e6e6e6',lw=0.8); ax.set_axisbelow(True)
    for s in ['top','right']: ax.spines[s].set_visible(False)
    ax.axhline(100,color='#999',lw=1,ls=':'); 
axs[0].set_ylabel('Rekentijd per herberekening op de tablet (ms)',fontsize=10)
axs[0].text(2.1,115,'100 ms',fontsize=8,color='#666')
axs[0].set_xticks(W); axs[0].set_xticklabels([str(w) for w in W])
axs[2].set_xticks(schaal(W)); axs[2].set_xticklabels([f'{int(round(s,-3)/1000)}k' for s in schaal(W)],fontsize=8)
from matplotlib.lines import Line2D
h=[Line2D([],[],color=C['20'],lw=2.5,marker='o',label='uniform 20 m, alle punten'),
   Line2D([],[],color=C['200'],lw=2.5,marker='o',label='huidig 200 m'),
   Line2D([],[],color='#969696',lw=1.5,marker='o',label='vaste stap 40 / 80 / 160 m'),
   Line2D([],[],color=C[125],lw=2,ls='--',marker='o',label='stap schaalt mee, 125 punten over het beeld'),
   Line2D([],[],color=C[250],lw=2,ls='--',marker='o',label='stap schaalt mee, 250 punten over het beeld'),
   Line2D([],[],color=C[500],lw=2,ls='--',marker='o',label='stap schaalt mee, 500 punten over het beeld')]
fig.legend(handles=h,loc='lower center',ncol=3,frameon=False,fontsize=9)
fig.suptitle('Vlie, tablet: rekentijd tegen de schaal. Bolletjes gemeten (gemiddelde van 17:15 en 17:19), stippellijn afgeleid',fontsize=11)
fig.tight_layout(rect=(0,0.1,1,0.95)); fig.savefig('schaal.png',dpi=130)
for R in [125,250,500]:
    Ws,t=kromme(R); print(R,round(t.min(),1),round(t[Ws>5].max(),1), [ (w,round(t_,1)) for w,t_ in meet[R]])
for w in W: print(w, round(float(zoom(w)),2), int(schaal(w)))
