"""Render the seven-page PDF and editable Markdown from the fixed lab narrative."""
import os,json
from pathlib import Path
import matplotlib
from reportlab.pdfgen import canvas
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import Paragraph
from xml.sax.saxutils import escape

os.chdir(Path(__file__).resolve().parent)
cfg=json.loads(Path('settings.json').read_text())
for n,file in [('R','DejaVuSans'),('B','DejaVuSans-Bold'),('M','DejaVuSansMono')]:
    pdfmetrics.registerFont(TTFont(n,str(Path(matplotlib.get_data_path())/'fonts/ttf'/(file+'.ttf'))))
W,H=612,792
L=43; A=W-L*2
ink='#102D43'; accent='#006E68'; soft='#E8F5F1'; muted='#415F72'; amber='#9B481A'; grey='#F0F4F6'
c=canvas.Canvas('ESP32-Mesh-Report.pdf',pagesize=(W,H),invariant=1)
c.setTitle(cfg['title'])
c.setAuthor(cfg['byline'].split('   /')[0])
md=[]; pg=0
def rect(x,top,w,h,col):
    c.setFillColor(HexColor(col));c.rect(x,H-top-h,w,h,fill=1,stroke=0)
def label(x,top,s,size=10,font='R',col=ink,align='left',limit=None):
    size=min(size, size*limit/max(1,pdfmetrics.stringWidth(s,font,size))) if limit else size
    c.setFillColor(HexColor(col));c.setFont(font,size)
    (c.drawString if align=='left' else c.drawCentredString if align=='center' else c.drawRightString)(x,H-top-size,s)
def wrap(x,y,st,w,sz=10.5,leading=15.4,color=ink,font='R'):
    para=Paragraph(escape(st),ParagraphStyle('text',fontName=font,fontSize=sz,leading=leading,textColor=HexColor(color)))
    _,height=para.wrap(w,1000)
    para.drawOn(c,x,H-y-height)
    return height
def page(section,title,lead):
    global pg,y
    pg+=1
    rect(L,28,20,4,accent)
    label(L+28,24,'ESP32    /    BLUETOOTH MESH',8.5,'B',muted)
    label(W-L,24,section.upper(),8.5,'B',accent,'right')
    if pg==1:
        main,_,detail=title.partition(': ')
        label(L,48,main,25,'B',ink,limit=A)
        if detail: label(L,82,detail,15,'B',ink,limit=A)
        y=113 if detail else 91
    else:
        label(L,53,title,23.3,'B',ink,limit=A)
        y=92
    y+=wrap(L,y,lead,A,12.1,17.6,accent,'B')+17
    md.extend(['# '+title,lead])
def finish(source):
    print('page',pg,'end',round(y))
    assert y<728, (pg,y)
    rect(L,732,A,1,'#D6E2E4')
    label(L,743,source,8,'M',muted,limit=A-58)
    label(W-L,742,f'{pg:02} / 07',8.8,'B',accent,'right')
    md.extend(['Sources — '+source,'---'])
    c.showPage()
def sub(s):
    global y
    y+=6;label(L,y,s,13,'B',ink,limit=A);y+=22
    md.append('## '+s)
def para(st):
    global y
    y+=wrap(L,y,st,A,10.4,15.0)+9
    md.append(st)
def note(head,st,warning=False):
    global y
    co=amber if warning else accent
    fill='#FFF3E7' if warning else soft
    s=Paragraph(escape(st),ParagraphStyle('note',fontName='R',fontSize=10.1,leading=14.4,textColor=HexColor(ink)))
    _,height=s.wrap(A-32,800)
    y+=5
    rect(L,y,A,height+42,fill);rect(L,y,3,height+42,co)
    label(L+15,y+9,head,10.2,'B',co)
    s.drawOn(c,L+15,H-y-28-height)
    y+=height+54
    md.append('**'+head+'**  \n'+st)
def tab(widths,rows):
    global y
    assert sum(widths)==A
    y+=3
    data=[]
    for j,row in enumerate(rows):
        rect(L,y,A,24,ink if j==0 else grey if j%2 else '#FAFBFC')
        x=L
        for i,(v,w) in enumerate(zip(row,widths)):
            label(x+8,y+6,str(v),9.1 if j else 8.8,'B' if j==0 or i==0 else 'R','#ffffff' if j==0 else ink,limit=w-14)
            x+=w
        y+=24
        data.append('| '+' | '.join(map(str,row))+' |')
        if not j:data.append('| '+' | '.join(['---']*len(row))+' |')
    y+=12
    md.append('\n'.join(data))
def fig(f,caption):
    global y
    img=ImageReader(f)
    w,h=img.getSize()
    size=A*h/w
    c.drawImage(img,L,H-y-size,width=A,height=size)
    y+=size+3
    y+=wrap(L,y,caption,A,9.1,13,muted)+9
    md.append('!['+caption+']('+f+')')
def diagram(chain):
    global y
    rect(L,y,A,87,grey)
    xx=[L+59,L+195,L+331,L+467]
    for x,z in zip(xx,xx[1:]):
        rect(x+20,y+32,z-x-40,2,'#77A4AC')
        label((x+z)/2,y+16,'1 link',8,'B',muted,'center')
    for i,(letter,role) in enumerate(chain):
        x=xx[i]
        c.setFillColor(HexColor(accent if i in (1,2) else ink))
        c.circle(x,H-y-33,19,stroke=0,fill=1)
        label(x,y+23,letter,14,'B','#FFFFFF','center')
        label(x,y+60,role,9.1,'B',ink,'center')
    y+=100
    md.append(' → '.join(l+' ('+r+')' for l,r in chain))

page('A   /   Experiment',cfg['title'],
     'Three hops worked in both directions. In the three-hop placement, 80 of 283 requests timed out.')
if cfg['byline']:
    course_line='    •    '.join(cfg[k] for k in ['course','instructor','institution'])
    label(L,y,cfg['byline'],10,'B',muted,limit=A)
    label(L,y+15,course_line,10,'R',muted,limit=A)
    md.extend([cfg['byline'],course_line]); y+=38
diagram([('A','Probe sender'),('B','Relay'),('C','Relay'),('D','Echo server')])
para('A sent a numbered request to D once per second. D echoed the number. The diagram shows the intended path through B and C. The endpoints could also receive copies over shorter paths.')
sub('What the experiment measured')
para('Four ESP32 boards ran ESP-BLE-MESH on ESP-IDF 6.1.1. A Mac logged A’s output at 115200 baud. Walls and a hallway bend limited direct links between rooms.')
tab([74,127,142,183],[['Board','Role','Mesh address','Radio behavior'],['A','Provisioner / client','0x0001','Starts the round trip'],['B','Relay','0x0006','Removed in failure tests'],['C','Relay','0x0007 intended','Alternate forwarding path'],['D','Vendor server','0x0005','Returns probe ID and TTL']])
para('A provisioned D first, bound the application key to the vendor model, then added the relays. The sender retained the first configured server as its target. The relay software forwarded mesh traffic without echoing the probe. Address assignments depend on join order.')
note('What changed when B lost power','In the first trial, 34 of 55 probes received replies before disconnection. Only 15 of 81 did so during the recorded interval with B off. Delivery remained possible but unreliable.')
finish('firmware/   •   depth/raw/   •   failure-1/comparison.csv')

page('B   /   Measurement method','Checking how many hops each reply took',
     'Each endpoint started its message with a time to live (TTL) of 3. Every forwarding relay reduced the TTL by one.')
sub('Two counts for each round trip')
para('D included the incoming TTL in its reply. A also read the reply’s arrival TTL. For each direction, hops = 4 − received TTL. An arrival TTL of 3 means one radio link. An arrival TTL of 1 means three links. This method counts links and cannot identify the forwarding boards or their order.')
note('A measured example from the three-hop placement','Probe 1964 took three hops out and three back. Its round-trip time (RTT) was 257.753 ms. The very next probe took two hops out and three back, returning in 172.319 ms. The same placement produced different paths.')
sub('How often did the intended path occur?')
tab([105,77,83,86,175],[['Target depth','Attempts','Replies','Matched','Other successful paths'],['1 hop','401','377','377','None'],['2 hops','302','244','239','5 with 2 out and 1 back'],['3 hops','283','203','58','129 × (2,3), 13 × (2,2), 3 × (3,2)']])
para('Each placement ran at about 1 Hz for 400, 301 or 282 seconds, respectively. The firmware matched source address and probe ID and waited up to 900 ms. A timeout left both hop counts unknown. All attempts contribute to the placement timeout rate. Only replies matching the target in both directions contribute to the depth model.')
sub('Range control and reproducibility')
para('The A and D projects request −12 dBm advertising power. '+cfg['relay_note']+' Board orientation, walls and people could change the paths. The experiment did not record calibrated per-link ranges.')
para('The measured data come from three separate logs. The simulation supplied with the lab reproduced a first reply at 135 s after an event at 120 s. Simulation data remain separate from the hardware measurements.')
finish('depth/trial3-breakdown.csv   •   analysis/run.py   •   results/synthetic-check.txt')

page('C   /   Latency and delivery','An extra hop each way cost about 85 ms',
     'The median round trip increased from 51.4 to 216.6 ms. The 95th percentile grew by almost the same amount.')
tab([92,99,105,111,119],[['Depth','Matched','Median RTT','95th percentile','Trial timeouts'],['1 hop','377','51.40 ms','114.59 ms','24 / 401  (6.0%)'],['2 hops','239','153.79 ms','206.28 ms','58 / 302  (19.2%)'],['3 hops','58','216.58 ms','276.95 ms','80 / 283  (28.3%)']])
fig('../results/latency.png','Dots show the 674 matching round trips. Horizontal offsets separate overlapping points. The fitted line uses every matching reply, so the larger one-hop sample carries more weight.')
sub('Least-squares model')
para('RTT in ms = 84.82 × h − 22.82, with a residual root mean square of 28.72 ms. Here h counts the links in each direction. Increasing h by one adds forwarding work on both legs, including extra channel access, radio transmissions and processing.')
para('The intercept normally represents fixed endpoint work. Its negative value here has no physical interpretation. There is no zero-hop measurement, and the mean rises less from two to three hops than from one to two. Use the line only across the three observed depths.')
para('The median rose 165.18 ms across the range and the 95th percentile rose 162.36 ms. These samples give little evidence of faster growth at the upper tail. Mixed paths and different placements limit what can be attributed to depth alone.')
finish('depth/summary.csv   •   results/fit.csv   •   results/latency-distribution.csv')

page('D   /   Failure trial 1','Replies continued with one relay off',
     'The first successful probe after the unplug marker came about 12 seconds later. Connectivity remained intermittent for the rest of the recorded power loss.')
fig('../results/unplug.png','A sent probe 2749 at 2752.677 s on its clock. Green dots show replies. Each orange tick represents a missed deadline. The marker approximates the physical switch time.')
tab([131,109,77,98,111],[['State of B','Probe IDs','Replies','Median RTT','95th percentile'],['Before unplugging','2694–2748','34 / 55','152.84 ms','256.90 ms'],['Power off','2750–2830','15 / 81','143.07 ms','213.76 ms'],['Restored','2986–3115','83 / 130','152.81 ms','228.63 ms']])
sub('How long was the interruption?')
para('Probes 2746–2760 timed out. The streak began three probes before the marker. A sent the next successful probe, 2761, exactly 12 seconds after the marker timestamp and received its reply 118.924 ms later. A later streak of 24 misses ran from 2767 through 2790.')
para('Before the event, 20 of 34 replies took two hops each way and only one took three each way. With B off, eight replies used two hops both ways and seven used two out and one back. C was the remaining relay. The lower median among 15 survivors does not establish faster service.')
para('Power returned around 2983–2985. The log lacks probes 2831–2982, so the off-period estimate covers only the first recorded segment. The restored reply rate of 63.85% was close to the earlier 61.82%.')
finish('failure-1/unplug.txt   •   failure-1/restore.txt   •   results/trial1-runs.csv')

page('D   /   Failure trial 2','What the second power cycle shows',
     'A received 86 replies from 94 probes after configuration. The log cannot isolate a second recovery time while B was off.')
fig('../failure-2/markers.png','The operator recorded disconnection at 3381 and confirmed power was back by 3391. A prints completed probes, so nearby radio events can appear between the send time and the printed result.')
sub('First reply and configuration were separate events')
para('The 41 consecutive timeouts from 3344 through 3384 began well before the reported power cut. Probe 3385 succeeded with two hops each way and a 171.599 ms RTT. Its send time was 4.001 seconds after the 3381 timestamp. B had already advertised, so this interval cannot establish how quickly the mesh worked around an absent relay.')
para('A detected B at log time 3386.427 s and completed configuration at 3408.107 s. The 21.680 s includes provisioning and configuration retries. A local send error near probe 3390 also makes that timeout ambiguous.')
tab([165,104,75,84,98],[['Window','Probes','Replies','Success','Median RTT'],['After return marker','3392–3498','98 / 107','91.59%','128.19 ms'],['After configuration','3405–3498','86 / 94','91.49%','127.52 ms']])
para('The second window is part of the first. Seven replies traveled directly both ways after setup. With only four boards in one building and two imperfectly timed power cycles, the data cannot establish a typical recovery time. A repeat should use a stable three-hop baseline and a separate switch timestamp.')
finish('failure-2/raw.txt   •   failure-2/reported-windows.csv   •   failure-2/windows.csv')

page('E   /   Topology decision','When is a relay worth its cost?',
     'Use a direct hub where all devices can reach it reliably. Where walls block that link, add powered relays and test each alternate path.')
sub('Coverage, latency and resilience')
tab([145,167,214],[['Property','Star design','Tested BLE mesh'],['Median RTT','51.40 ms direct proxy','153.79 ms at 2 hops, 216.58 at 3'],['Path diversity','Single hub connection','Seven 2,1 and eight 2,2 replies with B off'],['Failure exposure','Hub loss stops service','B loss reduced replies to 18.52%'],['Radio availability','Leaf may sleep','Both relays kept awake']])
para('The one-hop experiment provides a direct-link reference. A separate star deployment was outside this test. Three hops each way cost 165.18 ms more at the median than the direct link. A star hub failure interrupts every dependent link until the hub returns or a backup takes over. Mesh relays provide route diversity, though A and D remain single endpoints.')
sub('How loss can compound')
para('If every radio link independently delivers with probability p and each leg uses h links, a single round trip succeeds with probability p raised to 2h. Extra links create more opportunities to miss a message. In this test, repeated transmissions, correlated interference and multiple forwarding paths violate independence. The trial timeout rates apply to placements.')
sub('Energy estimate for two relays')
para('B and C share a project that disables modem sleep. Continuous availability means approximately 24 awake hours per relay per day, or 48 relay-hours for B and C. This measures intended availability. Actual transmit duty and current draw were not measured.')
note('Illustrative power budget','At an assumed average input of 5 V and 80 mA per board, two relays require 2 × 5 × 0.080 × 24 = 19.2 Wh per day. Each additional 10 mA per board adds 2.4 Wh per day across the pair. A leaf awake 1% of the day would need only 14.4 awake minutes, with sleep current still to account for.')
para('Larger networks may offer more overlapping paths. More relays also generate duplicate traffic and compete for airtime. No sleepy devices were tested. BLE managed flooding has no Thread leader election or routing-table repair timer.')
finish('firmware/BC_relay_minus6/sdkconfig.defaults   •   depth/summary.csv   •   failure-1/')

page('F   /   Design memo   •   S1','Building sensors with a 500 ms deadline',
     'Plan for one or two hops in normal operation. Use a third hop for hard-to-reach rooms only after checking on-time delivery at the installed location.')
sub('Decision for the building operator')
para('A single hub cannot cover the entire floor. Place powered relays near doorways and hallway bends, where they can hear devices on both sides of an obstruction. Use the shallowest path that provides adequate coverage. Verify each room with its doors in the expected positions and repeat during busy periods.')
tab([100,125,104,98,99],[['Placement','Fitted mean RTT','95th percentile','On time','On-time rate'],['1 hop','61.99 ms','114.59 ms','377 / 401','94.0%'],['2 hops','146.81 ms','206.28 ms','244 / 302','80.8%'],['3 hops','231.63 ms','276.95 ms','203 / 283','71.7%']])
para('The model and percentiles use only matching round trips. On-time counts include every attempt in each placement. A round trip that finished within 500 ms counts as an acknowledged report. A missing reply counts as a missed acknowledgement even if D received the original request.')
sub('How deep can the network go?')
para('The largest observed successful RTT was 314.09 ms. Every observed success cleared 500 ms, including all 58 matching three-hop replies. Solving 84.82h − 22.82 ≤ 500 yields a theoretical mean crossing near 6.16 hops. The experiment tested through three hops and the configured TTL caps each leg at three. A six-hop deployment is unsupported by these measurements.')
note('The limiting factor was delivery','With a strict deadline for every attempt, none of the placements qualifies. Even a hypothetical target of 95% on-time acknowledgements exceeds the observed direct-link result. The building operator should specify the required fraction before choosing a maximum depth.',True)
sub('Acceptance test')
para('Record acknowledged reports, missing replies and both hop counts for each room. Measure the actual application payload and retry policy. The present 900 ms receive window and 1 Hz schedule cannot launch a timeout-driven retry inside the same 500 ms budget. Test a shorter retry policy under load before relying on it.')
finish('S1   /   Building-wide sensors   •   results/deadline.csv   •   results/fit.csv')

c.save()
Path('report.md').write_text('\n\n'.join(md)+'\n')
