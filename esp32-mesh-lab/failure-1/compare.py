"""Run python3 compare.py with numpy and matplotlib installed."""
from pathlib import Path
from collections import Counter
from itertools import groupby
import csv,re
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(__file__).resolve().parent
def read(name):
    lines=(root/name).read_text().splitlines()
    result=[]
    for line in lines:
        if not line.startswith('PROBE,'):
            print(line)
            continue
        _,ts,p,f,b,rt,s=line.split(',')
        assert s in ('OK','TIMEOUT') and (s=='OK')==bool(rt)
        if result:
            assert int(p)==result[-1][0]+1 and float(ts)>result[-1][1]
        result.append((int(p),float(ts),f if rt else '',b if rt else '',float(rt) if rt else '',s))
    return result
a=read('unplug.txt')
b=read('restore.txt')
marker=2749
restore_window=(2983,2985)
conf=int(re.search(r'I \((\d+)\).*Configured 0x0006',(root/'restore.txt').read_text())[1])/1000
groups={'Before unplugging':[r for r in a if r[0]<marker],'B unplugged':[r for r in a if r[0]>marker],'After reconnecting':[r for r in b if r[0]>restore_window[1]]}
with (root/'all-probes.csv').open('w',newline='') as fp:
    w=csv.writer(fp)
    w.writerow('probe_id,t_send_s,forward_hops,return_hops,rtt_ms,status,phase'.split(','))
    for r in a+b:
        phase=next((k for k,g in groups.items() if r in g),'Unplug marker' if r[0]==marker else 'Reconnect window')
        w.writerow([*r,phase])
stats=[]
for name,g in groups.items():
    rt=[r[4] for r in g if r[4]]
    k=len(rt)
    n=len(g)
    streak=max([len(list(rows)) for status,rows in groupby(g,key=lambda r:r[5]) if status=='TIMEOUT'] or [0])
    stats.append([name,g[0][0],g[-1][0],n,k,n-k,round(100*k/n,2),round(100*(n-k)/n,2),*np.round(np.percentile(rt,[50,95]),3),streak])
    print(stats[-1],Counter((r[2],r[3]) for r in g if r[4]))
with (root/'comparison.csv').open('w',newline='') as fp:
    w=csv.writer(fp)
    w.writerow('phase,first_id,last_id,probes,replies,timeouts,success_pct,timeout_pct,median_ms,p95_ms,longest_timeout_streak'.split(','))
    w.writerows(stats)
print('First three-hop leg',next(r for r in b if '3' in r[2:4]))
print('Full excerpt',len(b),sum(bool(r[4]) for r in b))
ink='#193653'
plt.rcParams.update({'font.size':11,'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink})
fig,axes=plt.subplots(3,1,figsize=(11,5.4))
fig.subplots_adjust(top=.75,bottom=.16,left=.23,right=.95,hspace=.6)
fig.text(.05,.89,'Reply rate returned near baseline after B rejoined',fontsize=19,weight='bold')
fig.text(.05,.815,'Each strip shows the probes in one observation window, in order from left to right.',fontsize=11)
for panel,row,records in zip(axes,stats,groups.values()):
    panel.set_xlim(0,100)
    panel.set_ylim(-.35,1)
    panel.barh(.63,100,left=0,color='#eeeae6',height=.55)
    panel.barh(.63,row[6],color='#087870',height=.55)
    panel.text(row[6]-1,.63,f'{row[6]:.1f}%',color='white',ha='right',va='center',weight='bold')
    panel.text(99,.63,f'{row[4]} of {row[3]} replies',ha='right',va='center')
    panel.text(-2,.63,row[0],weight='bold',ha='right',va='center')
    panel.text(-2,-.04,f'Probes {row[1]}–{row[2]}',ha='right',va='center',fontsize=10)
    dx=100/len(records)
    panel.bar((np.arange(len(records))+.5)*dx,.38,bottom=-.24,width=dx*.89,color=['#087870' if r[4] else '#c3452c' for r in records])
    panel.axis('off')
fig.text(.23,.105,'■  Reply',color='#087870',weight='bold')
fig.text(.34,.105,'■  Timeout',color='#c3452c',weight='bold')
fig.text(.05,.032,'Probes 2831–2982 are missing. Comparisons exclude unplug marker 2749 and reconnect window 2983–2985.',size=9)
fig.savefig(root/'comparison.png',dpi=165)
