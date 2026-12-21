"""Rebuild BLE lab tables and plots. Run with Python 3.10+ from any directory."""
from pathlib import Path
import csv, sys, subprocess, os, tempfile, itertools
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

root=Path(__file__).resolve().parents[1]
os.chdir(root)
out=Path("results")
out.mkdir(exist_ok=True)
def read(path):
    with open(path, newline="") as fp:
        return list(csv.DictReader(fp))
def write(name,fields,rows):
    with (out/name).open("w",newline="") as fp:
        w=csv.writer(fp)
        w.writerow(fields.split(","))
        w.writerows(rows)
def run(*args):
    return subprocess.check_output([sys.executable,*args],text=True)
with tempfile.TemporaryDirectory() as tmp:
    demo=Path(tmp)/"sim.csv"
    run("analysis/mesh.py","sim",demo)
    check=run("analysis/mesh.py","analyze",demo,"--fail-at","120")
    synth=read(demo)
    assert len(synth)==240 and next(float(r['t_send_s']) for r in synth if float(r['t_send_s'])>=120 and r['ok']=='1')==135
    (out/"synthetic-check.txt").write_text("Simulation only. No simulated probes enter the measured data.\n"+check)
for script in ["depth/analyze.py","failure-1/compare.py","failure-2/analyze.py"]:
    run(script)
by_h=[]
data=[]
goal=[]
for h in (1,2,3):
    rows=read(f"depth/trial{h}.csv")
    valid=[r for r in rows if r["ok"]=='1']
    same=[r for r in valid if str(h)==r["forward_hops"]==r["return_hops"]]
    vals=[float(r["rtt_ms"]) for r in same]
    deadline=sum(float(r["rtt_ms"])<=500 for r in valid)
    goal.append([h,len(rows),len(valid),len(same),deadline,round(deadline/len(rows)*100,3),max(float(r['rtt_ms']) for r in valid)])
    by_h.append(vals)
    data.extend((r["t_send_s"],h,r["rtt_ms"],1,r["probe_id"]) for r in same)
write("deadline.csv","target_depth,attempts,replies,matching_replies,replies_within_500_ms,deadline_pct,max_success_ms",goal)
write("fit-input.csv","t_send_s,hops,rtt_ms,ok,probe_id",data)
# This file contains successes only. Use it solely for the fit and percentiles.
import mesh
t,hops,ms,ok=mesh.load(out/"fit-input.csv")
mesh.fit_latency(hops,ms,ok)
a,b=np.polyfit(hops,ms,1)
err=ms-(a*hops+b)
rms=np.sqrt(np.mean(err**2))
assert len(ms)==674 and [len(v) for v in by_h]==[377,239,58]
write("fit.csv","n,slope_ms_per_depth,intercept_ms,rms_ms",[[len(ms),a,b,rms]])
write("latency-distribution.csv","hops,n,median_ms,p95_ms,mean_ms,model_ms",[[i,len(x),*np.percentile(x,[50,95]),np.mean(x),a*i+b] for i,x in enumerate(by_h,1)])
fig,ax=plt.subplots(figsize=(10,3.55))
ink="#19344a"
teal="#037d76"
for i,v in enumerate(by_h,1):
    x=i+np.random.default_rng(i).uniform(-.115,.115,len(v))
    ax.scatter(x,v,color="#7f9eb2",alpha=.4,s=12,edgecolors="none",label="Individual replies" if i==1 else None)
xx=np.array([1,3])
ax.plot(xx,a*xx+b,color=ink,lw=2,label="Linear fit")
for j,(q,color,shape,title) in enumerate([(50,teal,'o','Median'),(95,'#bd521b','D','95th percentile')]):
    ys=np.percentile(by_h[0],q)
    for i,v in enumerate(by_h,1):
        y=np.percentile(v,q)
        ax.scatter(i,y,marker=shape,s=62,color=color,label=title if i==1 else None,zorder=5)
        ax.text(i+.17,y,f'{y:.1f}',color=color,va='center',weight='bold')
ax.set(xlim=(.6,3.48),ylim=(0,350),xticks=[1,2,3],xticklabels=['1 hop each way','2 hops each way','3 hops each way'],ylabel='Round-trip time (ms)')
ax.spines[:].set_visible(False)
ax.tick_params(length=0,pad=7)
ax.grid(axis='y',color='#dde5ea')
ax.set_axisbelow(True)
ax.legend(ncol=4,frameon=False,loc='lower center',bbox_to_anchor=(.5,1))
fig.tight_layout()
fig.savefig(out/"latency.png",dpi=180)
plt.close(fig)
detail=[]
for trial,path,off in [(1,"failure-1/all-probes.csv",2749),(2,"failure-2/probes.csv",3381)]:
    d=read(path)
    ts="t_send_s" if trial==1 else "send_s"
    pos=next(i for i,x in enumerate(d) if int(x["probe_id"])==off)
    start=float(d[pos][ts])
    first=next(x for x in d[pos+1:] if x["status"]=="OK")
    diff=float(first[ts])-start
    detail.append([trial,off,start,first["probe_id"],round(diff,6),round(diff+float(first["rtt_ms"])/1000,6),first['forward_hops'],first['return_hops'],first['rtt_ms']])
    print('Trial',trial,detail[-1])
    if trial==1:
        # Exclude the later restored segment and the missing interval from this plot.
        pre=[x for x in d if int(x["probe_id"])<=2830]
        runs=[list(g) for k,g in itertools.groupby(pre,key=lambda x:x['status']) if k=='TIMEOUT']
        write("trial1-runs.csv","first_id,last_id,missed_probes",[(g[0]['probe_id'],g[-1]['probe_id'],len(g)) for g in runs])
        fig,(ax,loss)=plt.subplots(2,1,figsize=(10,3.5),sharex=True,gridspec_kw={'height_ratios':[5,1]})
        fig.subplots_adjust(left=.11,right=.98,top=.96,bottom=.18,hspace=.04)
        for p in (ax,loss):
            p.axvspan(-57,0,color='#eef3f6')
            p.axvspan(0,83,color='#fdf4e9')
            p.axvline(0,color='#9f4622',ls='--')
            p.spines[:].set_visible(False)
            p.tick_params(length=0,pad=7)
        ax.set(xlim=(-57,83),ylim=(0,344),ylabel="RTT (ms)")
        ax.scatter(*zip(*[(float(x[ts])-start,float(x['rtt_ms'])) for x in pre if x["status"]=='OK']),s=23,c=teal)
        ax.text(-54,300,'Before unplugging',weight='bold',color=ink)
        ax.text(3,300,'B off',weight='bold',color=ink)
        ax.annotate("First reply",xy=(12,126),xytext=(4,220),arrowprops=dict(arrowstyle='->',color=ink))
        ax.text(29.5,45,'24 misses',ha='center',color='#a64329')
        loss.eventplot([float(x[ts])-start for x in pre if x['status']=='TIMEOUT'],lineoffsets=0,linelengths=.7,color='#b94328',linewidth=1.65)
        loss.set(yticks=[0],yticklabels=['Timeout'],ylim=(-.6,.6),xlabel='Seconds from probe 2749',xticks=range(-50,81,10))
        fig.savefig(out/"unplug.png",dpi=180)
        plt.close(fig)
write("markers.csv","trial,unplug_id,marker_send_s,next_ok_id,send_gap_s,marker_send_to_reply_s,out_hops,back_hops,rtt_ms",detail)
assert [x[3] for x in detail]==['2761','3385']
print('Deadline counts',goal)
print('Complete. All measured windows read from independent logs.')
