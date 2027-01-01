"""Суммы известных строк R01. Это сравнение кандидатов, не заказ."""
import csv
from pathlib import Path
from collections import Counter
with Path(__file__).with_name('parts.csv').open(encoding='utf-8-sig',newline='') as f:
    header,*rows=csv.reader(f)
assert len(header)==18 and len(rows)==53
items={r[0]:r for r in rows}
assert len(items)==len(rows)
for row in rows:
    assert len(row)==len(header) and int(row[5])>0 and all(row)
    assert row[7]=='отложено'
    assert row[9]==('неизвестно' if row[8]=='неизвестно' else str(int(row[5])*int(row[8])))
    if row[8]!='неизвестно':
        assert row[13].startswith('https://')
def missing_drivers(verified):
    return None if verified is None else max(0,3-verified)
assert [missing_drivers(n) for n in [None,0,1,2,3,4]]==[None,3,2,1,0,0]
assert items['E02'][5:7]==['3','неизвестно']
def total(label,codes):
    ids=codes.split()
    assert len(ids)==len(set(ids))
    result=Counter()
    for i in ids:
        result[items[i][1]]+=int(items[i][9])
    print(label,codes,dict(result),'RUB',sum(result.values()))
    return sum(result.values())
print('R01. Цены известных строк без доставки, адаптации и работ.')
total('A','Z01 A01 A02 A03 S01')
total('B','Z01 B01 B02 S01')
print('Y09 и Y10 — текущий привод Y, оценка ожидает обмера. Y-A и Y-B ниже относятся к архиву.')
total('Y-A','Y01 Y02 Y03 Y05')
total('Y-B','Y01 Y02 Y04 Y05')
print('Добавочный материал ПОМ-С, руб.',total('Две','P02')-total('Одна','P01'))
total('Граверы','T01')
for g in sorted({r[1] for r in rows}):
    print(g, 'без цены:', ' '.join(r[0] for r in rows if r[1]==g and r[8]=='неизвестно'))
