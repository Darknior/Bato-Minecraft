"""Run with Python 3 and matplotlib. Inputs are archived local measurements."""
from pathlib import Path
import statistics as stats
import re
import matplotlib.pyplot as plt

root = Path(__file__).parent
plt.rcParams.update({'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False,
                     'axes.spines.left': False, 'axes.edgecolor': '#bcccdc',
                     'text.color': '#16324a', 'axes.labelcolor': '#16324a'})

def read(label):
    folder = root / label
    times = [tuple(map(int, row.split()[:2])) for row in (folder/'tvrun.tsv').read_text().splitlines()]
    frames = [dt for _, dt in times]
    fps = 1e6 / stats.mean(frames)
    print(label, round(fps, 2), 'FPS, worst ms', max(frames)/1000, 'over 50 ms', sum(dt>50000 for dt in frames))
    return times, fps

def figure(title, subtitle):
    fig, axes = plt.subplots(2, 1, figsize=(11,6.6))
    fig.subplots_adjust(left=.09, right=.97, top=.8, bottom=.11, hspace=.45)
    fig.text(.09,.92,title,fontsize=19,weight='bold')
    fig.text(.09,.865,subtitle,fontsize=11)
    for ax in axes:
        ax.grid(axis='y',color='#dbe5ed')
        ax.set_axisbelow(True)
        ax.tick_params(length=0,pad=7)
    return fig, axes

def line(ax, times, label, color, peak=False):
    bins = [[] for _ in range(120)]
    for ms, dt in times:
        if ms < 120000:
            bins[ms//1000].append(dt)
    values = [max(b)/1000 if peak else 1e6/stats.mean(b) for b in bins]
    ax.plot(range(120),values,color=color,label=label,lw=1.6)
    ax.set_xlim(0,120)
    ax.set_ylabel('Peak frame (ms)' if peak else 'FPS')
    ax.set_xlabel('Walk time (s)')

fig, (joins, walk) = figure('Shared terrain  /  Four local players',
    'Minecraft 26.3   ·   Vulkan   ·   1080p60   ·   32 chunks   ·   One run per build on the same routes')
for i,(label,title,color) in enumerate([('tv-active','Reference','#506781'),('geoTV','Shared terrain','#008673')]):
    times, fps = read(label)
    log = (root/label/'timing.txt').read_text()
    start = int(re.search(r'WALK_BEGIN (\d+)',log)[1])
    samples = [(start-int(t),int(n)) for t,n in re.findall(r'ACTIVE_FPS (\d+) (\d+)',log)]
    lows = [min(n for delta,n in samples if a*1000 < delta <= b*1000) for a,b in [(46,64),(28,46),(10,28)]]
    bars = joins.bar([j+(i-.5)*.32 for j in range(3)],lows,.29,color=color,label=title)
    joins.bar_label(bars,padding=3)
    line(walk,times,f'{title}  {fps:.2f} FPS',color)
joins.set_xticks(range(3),['P2 joins','P3 joins','P4 joins'])
joins.set_ylabel('Lowest 1 s FPS')
joins.set_ylim(0,53)
joins.legend(loc='upper center',ncol=2,frameon=False)
walk.set_ylim(30,75)
walk.legend(loc='lower right',ncol=2,frameon=False)
fig.savefig(root/'terrain.png',dpi=150)
