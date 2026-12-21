"""Run with python3 analyze.py after installing numpy and matplotlib."""
from pathlib import Path
from itertools import groupby
from collections import Counter
import csv,re
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
base=Path(__file__).resolve().parent
def table(name,header,rows):
    with (base/name).open('w',newline='') as f:
        w=csv.writer(f)
        w.writerow(header.split(','))
        w.writerows(rows)
lines=(base/'raw.txt').read_text().splitlines()
events={}
rows=[]
for line in lines:
    if line.startswith('PROBE,'):
        tag,t,i,f,b,rt,s=line.split(',')
        assert s in ['OK','TIMEOUT'] and (s=='OK')==bool(rt)
        if rows:
            assert int(i)==rows[-1][0]+1 and float(t)>rows[-1][1]
        rows.append((int(i),float(t),f if rt else '',b if rt else '',float(rt) if rt else '',s))
    else:
        for key in ('RECV_UNPROV_ADV_PKT_EVT','Local send failed','node_index 1','Configured 0x0006'):
            if key in line:
                events[key]=(int(re.search(r'\((\d+)\)',line)[1])/1000,rows[-1][0])
assert any('Device address: 64 89 14 55 57 be' in s for s in lines)
detect,before=events['RECV_UNPROV_ADV_PKT_EVT']
configured,prior=events['Configured 0x0006']
busy=events['Local send failed'][1]+1
print(events,'Discovery to configured',configured-detect)
# Include the first probe printed after the configuration message in the setup period.
# Its send timestamp precedes that message and logging clocks may differ.
def phase(i):
    return 'Before discovery' if i<=before else ('Setup' if i<=prior+1 else 'After setup')
table('probes.csv','probe_id,send_s,forward_hops,return_hops,rtt_ms,status,window,warning',
      [(*r,phase(r[0]),'Possible local send failure' if r[0]==busy else '') for r in rows])
stats=[]
for key,grp in groupby(rows,lambda r:phase(r[0])):
    g=list(grp)
    rtt=[r[4] for r in g if r[4]]
    n=len(g)
    k=len(rtt)
    stats.append([key,g[0][0],g[-1][0],n,k,n-k,round(100*k/n,2),*np.round(np.percentile(rtt,[50,95]),3)])
table('windows.csv','window,first_probe,last_probe,probes,replies,logged_timeouts,reply_pct,median_ms,p95_ms',stats)
runs=[list(g) for s,g in groupby(rows,lambda r:r[-1]) if s=='TIMEOUT']
table('timeout-runs.csv','first_id,last_id,count,next_ok,possible_local_error',[(g[0][0],g[-1][0],len(g),g[-1][0]+1 if g[-1][0]<rows[-1][0] else '',int(any(r[0]==busy for r in g))) for g in runs])
print(stats)
ink='#16354b'
plt.rcParams.update({'font.size':11,'text.color':ink,'axes.labelcolor':ink,'xtick.color':ink,'ytick.color':ink})
fig,(ax,miss)=plt.subplots(2,1,figsize=(11.7,5.6),gridspec_kw={'height_ratios':[4,1]},sharex=True)
fig.subplots_adjust(left=.10,right=.97,top=.76,bottom=.18,hspace=.04)
fig.text(.10,.91,'Trial 2   /   Replies became more frequent as B rejoined',fontsize=18,weight='bold')
fig.text(.10,.837,'Board A detected B and completed configuration 21.68 seconds later. Each dot represents one reply.',fontsize=11)
for axis in (ax,miss):
    axis.set_xlim(rows[0][0]-1.5,rows[-1][0]+1.5)
    for s,col in zip(stats,['#f2f5f8','#fff0d4','#e5f5f3']):
        axis.axvspan(s[1]-.5,s[2]+.5,color=col)
    axis.spines[:].set_visible(False)
    axis.tick_params(length=0,pad=7)
for s,label in zip(stats,['Before discovery','Setup','After setup']):
    ax.text((s[1]+s[2])/2,360,label,ha='center',weight='bold')
    ax.text((s[1]+s[2])/2,328,f'{s[4]} of {s[3]} replies',ha='center',fontsize=10)
ax.set_ylim(0,390)
ax.set_ylabel("Round-trip time (ms)")
ax.scatter([r[0] for r in rows if r[4]],[r[4] for r in rows if r[4]],s=24,c='#007475')
ax.annotate('41 consecutive timeouts\n3344–3384',xy=(3362,1),xytext=(3357,95),ha='center',color='#a83b22',arrowprops={'arrowstyle':'->','color':'#a83b22'})
miss.eventplot([r[0] for r in rows if not r[4]],lineoffsets=0,linelengths=.65,color='#bd432c',linewidth=1.8)
miss.set(yticks=[0],yticklabels=['Timeout'],ylim=(-.5,.5),xticks=range(3340,3500,20),xlabel='Probe number')
fig.text(.1,.038,'Windows follow the logged discovery and configuration events. A local send error near 3390 may explain one timeout.',fontsize=10)
fig.savefig(base/'timeline.png',dpi=165)
# Operator reports power removed at 3381 and restored by 3391.
off,back_by=3381,3391
def reported(i):
    if i<off: return 'Before unplug marker'
    if i==off: return 'Unplug marker'
    if i<back_by: return 'Between markers (power uncertain)'
    if i==back_by: return 'Power restored by this probe'
    return 'After reported return marker'
table('marked-probes.csv','probe_id,send_s,forward_hops,return_hops,rtt_ms,status,log_window,operator_window,warning',
     [(*r,phase(r[0]),reported(r[0]),'Possible local send failure' if r[0]==busy else '') for r in rows])
groups=[]
for name,g in groupby(rows,lambda r:reported(r[0])):
    data=list(g)
    rtt=[r[4] for r in data if r[4]]
    groups.append([name,data[0][0],data[-1][0],len(data),len(rtt),len(data)-len(rtt),round(len(rtt)*100/len(data),2),*([round(x,3) for x in np.percentile(rtt,[50,95])] if rtt else ['',''])])
table('reported-windows.csv','window,first_probe,last_probe,probes,replies,logged_timeouts,reply_pct,median_ms,p95_ms',groups)
by_id={r[0]:r for r in rows}
first=next(r for r in rows if r[0]>off and r[4])
later=next(r for r in rows if r[0]>back_by and r[4])
print(groups,first[1]-by_id[off][1],later)
assert first[0]==3385 and later[0]==3392 and stats[-1][4]==86
fig,ax=plt.subplots(figsize=(11.4,4.8))
fig.subplots_adjust(left=.117,right=.96,top=.75,bottom=.24)
fig.text(.06,.895,'Trial 2   /   First reply after the unplug marker',weight='bold',size=16)
fig.text(.06,.81,'The first reply was for probe 3385. The log shows B advertising before this reply.',size=11)
ax.set_xlim(3377.5,3396.5)
ax.set_ylim(-.55,2.7)
ax.axvline(off,color='#9c500b',ls='--',ymin=.1,ymax=.88)
ax.axvline(back_by,color='#9c500b',ls='--',ymin=.1,ymax=.88)
ax.text(off,2.4,'Unplug at 3381',ha='center',color='#984700',weight='bold')
ax.text(back_by,2.4,'Back on by 3391',ha='center',color='#984700',weight='bold')
ax.annotate('B detected between printed rows 3381 and 3382',xy=(3381.5,1.2),xytext=(3382,1.74),color=ink,arrowprops={'arrowstyle':'->','color':ink})
ax.annotate('3385   •   171.599 ms',xy=(3385,.77),xytext=(3386,1.09),color='#087a69',arrowprops={'arrowstyle':'->','color':'#087a69'})
for status,y,color in [('OK',.6,'#087a69'),('TIMEOUT',0,'#b53929')]:
    xs=[r[0] for r in rows if r[-1]==status and 3378<=r[0]<=3396]
    ax.scatter(xs,[y]*len(xs),s=52,c=color,zorder=4)
ax.set_yticks([0,.6],['Timeout','Reply'])
ax.set_xticks(range(3378,3397))
ax.set_xlabel('Probe number')
ax.spines[:].set_visible(False)
ax.tick_params(length=0,pad=6,labelsize=10)
fig.text(.06,.04,'The timeout streak began at 3344, before this excerpt. A local send failed near 3390. The exact power-on time is unknown.',size=10)
fig.savefig(base/'markers.png',dpi=165)
