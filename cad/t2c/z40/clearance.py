"""Travel and keep-out limits for unmodified PCB fixture. Nominal CAD only."""
from pathlib import Path
import csv
O=Path(__file__).resolve().parent/'out'
with (O/'travel.csv').open('w',encoding='utf-8-sig',newline='') as f:
    w=csv.writer(f,delimiter=';',lineterminator='\n')
    w.writerow(['projection_mm','q_touch','q_tip_5_above','q_depth_1.8','q_tip_at_table','q_min_if_limit_0.2_into_POM'])
    for t in range(12,23):
        q=92.6+t-122
        assert -20<=q-1.8<q<q+5<=20
        w.writerow([t,round(q,2),round(q+5,2),round(q-1.8,2),t-41,round(q-1.8,2)])
for travel in [20,22,24]:
    margin=(175-52-45.4)/2-travel
    print('q limit',travel,'rail reserve',round(margin,2),'nut to stop',24-travel,
          'collet to copper',round(122-travel-92.6,2))
    assert margin>0 and 24-travel>=0
for name,x,rad in [('Pins',85,1.5),('M4_pad',95,3.5)]:
    gap=x-rad-80-3.175/2
    print(name,'X gap in field for cutter Ø3.175:',gap)
    assert gap>0
print('Z sensed nominal offset 59-37=22; verify magnetic hysteresis and braking physically.')
