"""Recompute paired CPU timings and throughput from the Vulkan probe."""
import csv
from statistics import mean

import matplotlib.pyplot as plt

scenes = ['Walk', 'Walk*', 'Ore', 'Ore*']
drivers = ['x11', 'mailbox', 'wayland']
rows = {}
with open('display.csv', 'w', newline='') as output:
    writer = csv.writer(output, lineterminator='\n')
    writer.writerow(['scene', 'driver', 'fps', 'acquire_ms', 'present_ms', 'mean_p95_ms'])
    for scene, pair in zip(scenes, [(0, 3), (1, 2), (4, 7), (5, 6)], strict=True):
        for driver in drivers:
            with open(driver + '.txt') as source:
                samples = [line.split() for line in source]
            data = []
            for n in pair:
                result, = [r for r in samples if r[:2] == ['RUN_RESULT', str(n)]]
                wait, = [r for r in samples if r[:2] == ['WAIT', str(n)]]
                assert wait[2] == wait[3] and float(wait[6]) < 0.1
                data.append(list(map(float, [result[4], wait[4], wait[5], result[8]])))
            values = list(map(mean, zip(*data)))
            rows[scene, driver] = values
            writer.writerow([scene, driver, *(round(x, p) for x, p in zip(values, [1, 3, 3, 1]))])

fig, axes = plt.subplots(1, 2, figsize=(11, 3.8))
fig.subplots_adjust(left=.1, right=.97, top=.7, bottom=.23, wspace=.28)
fig.text(.03, .89, 'Four views on Vulkan   /   Same Iris build', weight='bold', size=17)
fig.text(.03, .80, 'Batocera Wayland session    •    1080p    •    32 chunks    •    HIGH    •    Normal shadows')
for i, ax in enumerate(axes):
    ax.set_title(['Frames per second', 'CPU wait for next image (ms)'][i], loc='left')
    for offset, driver, label, color in [(.17,'x11','XWayland','#416197'),(-.17,'wayland','Native Wayland','#14846c')]:
        bars = ax.barh([1+offset, offset], [rows[s, driver][i] for s in ('Walk','Ore')],
                       height=.29, color=color, label=label)
        ax.bar_label(bars, fmt=['%.1f','%.3f'][i], padding=4)
    ax.margins(x=.23)
    ax.set_yticks([1,0], ['Walk','Ore'])
    ax.spines[['left','right','top']].set_visible(False)
    ax.tick_params(length=0)
axes[0].legend(loc='upper left', bbox_to_anchor=(-.05,-.17), ncol=2, frameon=False)
fig.text(.53,.07,'Two short samples per scene and driver. Indoor test only.', size=10)
fig.savefig('display.png', dpi=155)
