"""Recreate Figure 5 from the aggregate output using python code/figure5.py."""
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np
from pathlib import Path
base=Path(__file__).resolve().parents[1]
f=pd.read_csv(base/'tables/07_figure5.csv')
x=np.arange(23)
fig,axs=plt.subplots(3,1,figsize=(8,6.55),sharex=True,gridspec_kw={'height_ratios':[1.35,1.15,1]})
names=['Lower (30)','Intermediate (8)','Higher (4)']
for i,(g,c,m) in enumerate(zip([1,2,3],['#006f70','#b45615','#254578'],['o','s','^'])):
    v=f[f.price_rank==g]
    for a,y in zip(axs,[v.mean_completed,v.mean_z_completed,100*v.n_observed/v.n_routes]):
        a.plot(x,y,marker=m,label=names[i],color=c,lw=1.65,markersize=4)
for a,l in zip(axs,['(a)   Mean completed freight price (July 2026 BRL/m³)','(b)   Mean within-route standardized price','(c)   Routes with an observed quarterly price (%)']):
    a.set_title(l,loc='left',fontsize=10.5,pad=5,fontweight='semibold')
    a.set_axisbelow(True)
    a.grid(axis='y',color='#d4d9dd',lw=0.55)
    a.spines[['top','right']].set_visible(False)
    a.spines[['left','bottom']].set_color('#aab5bc')
    a.tick_params(length=2,labelsize=9)
    a.axvspan(21.5,22.45,color='#eeeeee',zorder=0)
    a.set_xlim(-.35,22.45)
axs[2].set_ylim(-6,106)
axs[2].set_yticks([0,25,50,75,100])
axs[2].set_xticks(x[::2],v.quarter.str.replace('Q',' Q').values[::2],rotation=35,ha='right')
axs[2].annotate('0 of 4',xy=(21,0),xytext=(18.2,10),arrowprops=dict(arrowstyle='->',color='#254578'),color='#254578',fontsize=9)
fig.legend(*axs[0].get_legend_handles_labels(),loc='upper center',frameon=False,ncol=3)
fig.subplots_adjust(left=.065,right=.988,top=.9,bottom=.12,hspace=.38)
fig.savefig('Figure5.png',dpi=360,bbox_inches='tight',pad_inches=.06)
