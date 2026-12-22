"""Generate the optional shadow benchmark from archived frame logs."""
from plot import figure, line, read, root

fig, (bench, walk) = figure('Experimental solid shadows  /  Four local players',
    'Top   Same 25 s stress route, one run each      ·      Bottom   Separate 121 s TV walk, groups split every 30 s')
labels = ['Independent','Opaque prototype','Solid only']
means = [read(label)[1] for label in ('shBase','sh1','sh2')]
bars = bench.bar(labels, means, width=.54, color=['#008673','#526c88','#c75934'])
bench.bar_label(bars, fmt='%.2f',padding=3)
bench.set_ylim(0,68)
bench.set_ylabel('Mean FPS')
line(walk,read('shTV')[0],'Solid only','#c75934',peak=True)
for second in (30,60,90):
    walk.axvline(second,ls='--',color='#526c88',lw=1)
walk.set_ylim(0,120)
fig.savefig(root/'shadows.png',dpi=150)
