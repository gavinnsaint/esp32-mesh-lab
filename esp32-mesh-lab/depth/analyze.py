"""Run with python3 analyze.py after installing numpy and matplotlib."""
from pathlib import Path
from collections import Counter
import csv
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

base=Path(__file__).resolve().parent
def write(name,header,rows):
    with (base/name).open("w",newline="") as out:
        writer=csv.writer(out)
        writer.writerow(header.split(","))
        writer.writerows(rows)

summary=[]
fit=[]
for h in (1,2,3):
    data=[]
    with (base/"raw"/f"trial{h}.txt").open() as src:
        for line in src:
            tag,ts,num,f,b,rtt,status=line.strip().rstrip(chr(92)).split(",")
            assert tag=="PROBE" and status in ("OK","TIMEOUT")
            ok=int(status=="OK")
            if ok:
                assert float(rtt)>0 and int(f)>0 and int(b)>0
            else:
                assert f==b=="-1" and not rtt
                f=b=""
            if not data:
                start=float(ts)
            else:
                assert int(num)==data[-1][4]+1 and float(ts)>float(data[-1][-1])
            data.append([f"{float(ts)-start:.6f}",h,rtt,ok,int(num),f,b,status,ts])
            if ok and f==b==str(h):
                fit.append([h,float(rtt)])
    write(f"trial{h}.csv","t_send_s,target_hops,rtt_ms,ok,probe_id,forward_hops,return_hops,status,board_time_s",data)
    good=[rtt for depth,rtt in fit if depth==h]
    n=len(data)
    replies=sum(row[3] for row in data)
    summary.append([h,n,replies,n-replies,round(100*(n-replies)/n,3),len(good),*np.round(np.percentile(good,[50,95]),3)])
    print(summary[-1])
write("summary.csv","target_hops,probes,replies,timeouts,trial_timeout_pct,matching_replies,matching_median_ms,matching_p95_ms",summary)
x,y=np.array(fit).T
slope,offset=np.polyfit(x,y,1)
rms=np.mean((y-(x*slope+offset))**2)**0.5
print(f"RTT = {slope:.2f} h + ({offset:.2f}) ms, RMS {rms:.2f} ms")
routes=Counter((r[5],r[6]) for r in data)
stats=[]
for key,n in routes.most_common():
    values=[float(r[2]) for r in data if (r[5],r[6])==key and r[3]]
    stats.append([*key,"OK" if values else "TIMEOUT",n,round(n/len(data)*100,2),*(np.round(np.percentile(values,[50,95]),3) if values else ["",""])])
write("trial3-breakdown.csv","forward_hops,return_hops,status,count,percent_of_all,median_ms,p95_ms",stats)

ink="#15304a"
plt.rcParams.update({"font.size":11,"text.color":ink,"axes.labelcolor":ink,"xtick.color":ink,"ytick.color":ink})
fig,(ax,loss)=plt.subplots(2,1,figsize=(12,6.3),sharex=True,gridspec_kw={"height_ratios":[6,1]})
fig.subplots_adjust(left=.11,right=.97,bottom=.16,top=.72,hspace=.04)
fig.text(.108,.916,"BLE Mesh   /   Three-hop placement",fontsize=20,weight="bold")
fig.text(.108,.851,f"Probes {data[0][4]}–{data[-1][4]}     •     {replies} replies from {len(data)} probes     •     {len(data)-replies} timeouts     •     {len(good)} replies took three hops each way",fontsize=12)
for pair,c,marker in [('22','#7d8a9d','s'),('23','#147b87','o'),('32','#bb6508','^'),('33','#5936bc','D')]:
    pts=[(float(r[0]),float(r[2])) for r in data if r[5]+r[6]==pair]
    if pts:
        ax.scatter(*zip(*pts),color=c,s=31,marker=marker,label=f"{pair[0]} out / {pair[1]} back   ({len(pts)})",edgecolor="white",linewidth=.45)
ax.legend(ncol=4,loc="lower left",bbox_to_anchor=(-.013,1.02),frameon=False,handletextpad=.3,columnspacing=1.7)
ax.set_ylabel("Round-trip time (ms)",labelpad=12)
ax.set_ylim(0,max(350,max(float(r[2] or 0) for r in data)+12))
ax.grid(axis="y",color="#dce5ea")
ax.set_axisbelow(True)
loss.eventplot([float(r[0]) for r in data if not r[3]],lineoffsets=0,linelengths=.8,color="#c44230",linewidths=1.6)
loss.set(ylim=(-.6,.6),yticks=[0],yticklabels=["Timeout"],xlabel="Seconds from first probe")
loss.set_facecolor("#fff3ef")
loss.set_xticks(np.arange(0,float(data[-1][0])+1,30))
loss.set_xlim(-2,float(data[-1][0])+2)
for panel in [ax,loss]:
    panel.spines[:].set_visible(False)
    panel.tick_params(length=0,pad=7)
fig.text(.11,.03,"Each point represents one reply. Red marks show probes with no reply before the deadline. Their hop counts are unknown.",fontsize=10)
fig.savefig(base/"trial3.png",dpi=165)
