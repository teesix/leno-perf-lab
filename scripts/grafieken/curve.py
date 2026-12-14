import numpy as np, matplotlib
matplotlib.use('Agg'); import matplotlib.pyplot as plt
from matplotlib.ticker import NullFormatter
exec(open('plot.py').read().split("C={")[0])
T250=np.mean([t for w,t in meet[250] if w<40]); P250=PX/250
alle=lambda Ws: np.exp(np.interp(np.log(Ws),np.log(W[:4]),np.log(ms['20'][:4]),right=None))
def uni20(Ws):  # extrapoleer kwadratisch boven 20 km
    return np.where(Ws<=20, alle(np.minimum(Ws,20)), ms['20'][3]*(Ws/20)**2)
W_IN,W_UIT=5.0,40.0
def ppp(Ws,pin,puit):
    f=np.clip((np.log(Ws)-np.log(W_IN))/(np.log(W_UIT)-np.log(W_IN)),0,1)
    return np.exp((1-f)*np.log(pin)+f*np.log(puit))
def curve(pin,puit):
    Ws=np.geomspace(1.5,60,900); mpp=Ws*1000/PX; p=ppp(Ws,pin,puit)
    n=np.maximum(1,np.ceil(p*mpp/20)); peff=20*n/mpp
    t=np.where(n==1, uni20(Ws), T250*(P250/peff)**2)
    return Ws,p,20*n,t
VB=[('Vlak: 4,7 → 4,7 px per punt',4.7,4.7,'#00b894'),
    ('Meer detail ingezoomd: 2,5 → 6 px',2.5,6,'#257de0'),
    ('Detail ingezoomd, snel uitgezoomd: 2,5 → 10 px',2.5,10,'#6a4ce2'),
    ('Snel overal (bijv. Pi): 6 → 12 px',6,12,'#f47230')]
fig,(a1,a2)=plt.subplots(2,1,figsize=(10,8.4),sharex=True,gridspec_kw={'height_ratios':[1,1.5]})
for lab,pi,pu,c in VB:
    Ws,p,st,t=curve(pi,pu)
    a1.plot(Ws,p,color=c,lw=2.2,label=lab)
    a2.plot(Ws,t,color=c,lw=2)
    print(lab, 'max', round(t[Ws>=2].max()), 'bij 10/20/40:', [round(float(t[np.argmin(abs(Ws-w))])) for w in (5,10,20,40)], 'stap40', st[np.argmin(abs(Ws-40))])
a2.plot(Ws,uni20(Ws),color='#9c9c9c',lw=1.5,ls=':'); a2.annotate('alle punten (20 m)',(28,uni20(np.array([28.]))[0]),xytext=(4,6),textcoords='offset points',fontsize=8,color='#666')
a2.plot(W,ms['200'],color='#9c9c9c',lw=1.5,ls='--',marker='o',ms=4); a2.annotate('huidig 200 m',(10,ms['200'][2]),xytext=(6,-8),textcoords='offset points',fontsize=8,color='#666',va='center')
for a in (a1,a2):
    a.set_xscale('log'); a.grid(True,color='#e6e6e6',lw=0.8); a.set_axisbelow(True)
    for s in ['top','right']: a.spines[s].set_visible(False)
    a.axvline(W_IN,color='#bbb',lw=1); a.axvline(W_UIT,color='#bbb',lw=1)
a1.set_ylabel('Pixels per punt (instelling)'); a1.set_ylim(0,13)
a1.text(W_IN*1.03,12.2,'ankerpunt ingezoomd (5 km)',fontsize=8,color='#666'); a1.text(W_UIT*0.97,12.2,'ankerpunt uitgezoomd (40 km)',fontsize=8,color='#666',ha='right')
a2.set_yscale('log'); a2.set_ylim(1,3000); a2.set_ylabel('Verwachte rekentijd op de tablet (ms)'); a2.axhline(100,color='#999',lw=1,ls=':')
a2.set_xticks([2,3,5,10,20,40]); a2.set_xticklabels(['2','3','5','10','20','40']); a2.xaxis.set_minor_formatter(NullFormatter()); a2.set_xlabel('Beeldbreedte op de tablet (km; zoomniveau 14,4 bij 5 km tot 11,4 bij 40 km)')
fig.legend(*a1.get_legend_handles_labels(),loc='lower center',ncol=2,frameon=False,fontsize=9)
fig.suptitle('Zelf in te stellen curve: twee waarden in pixels per punt, ertussen een vloeiende overgang\nVlie, tablet; afgeleid uit de metingen van 17:15 en 17:19 [geschat]',fontsize=11)
fig.tight_layout(rect=(0,0.06,1,0.95)); fig.savefig('curve-instelbaar.png',dpi=130)
