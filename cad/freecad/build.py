"""Generate an offline FreeCAD model from the released R01 stock, maps and STEP.
Use FreeCAD 1.0 modules. No FeaturePython objects or runtime dependencies in FCStd.
"""
import csv, gzip, json, math, sys
from pathlib import Path
from collections import defaultdict
import FreeCAD as App
import Part, Spreadsheet, Import

HERE = Path(__file__).resolve().parent
OUT = HERE.parent/'t2c/z40/out'
STEP = OUT/'PCB160_R01_Z40.step'
FILE = HERE/'PCB160_R01.FCStd'
V = App.Vector
axes = [V(1,0,0),V(0,1,0),V(0,0,1)]
def rows(path):
    with (OUT/path).open(encoding='utf-8-sig') as f:
        return list(csv.reader(f,delimiter=';'))[1:]

def reference():
    doc=App.newDocument('Source')
    Import.insert(str(STEP),doc.Name)
    doc.recompute()
    data={o.Label:o.Shape.copy() for o in doc.Objects if o.TypeId=='Part::Feature'}
    assert len(data)==514 and all(len(s.Solids)==1 for s in data.values())
    App.closeDocument(doc.Name)
    return data

# First column is a stable alias. All inputs are lengths in mm.
params=[
 ('WorkX',160,'Поле X','До 160. Заготовка шире на 20, штифты в припуске'),
 ('WorkY',160,'Поле Y','До 160. По 10 с каждой стороны под обрезку'),
 ('TravelZ',40,'Рабочий ход Z','36–40. Меняет положение датчиков и сверление'),
 ('BaseWidth',280,'Ширина основания','280–288. Симметрично. Меняет длину X и стяжек'),
 ('BaseDepth',280,'Глубина основания','280–288. Задняя кромка остаётся на Y = 140'),
 ('RodDia',8,'Диаметр шпилек','М8. Геометрия стержня и печатных проходов'),
 ('LeadDia',8,'Диаметр Tr по гребням','Tr8×2. Рабочие части винтов и отверстия трёх гаек'),
 ('BoardThick',1.6,'Толщина FR4','Высота медной поверхности влияет на ноль Z'),
 ('ToolOut',16,'Вылет фрезы','От нижнего торца ER11 до кончика'),
 ('SpindleDia',52,'Посадка шпинделя','Габарит корпуса и обе половины хомута'),
 ('PlateSize',100,'Квадратные плиты','A01, A12 и A03. Базы отверстий сохраняются'),
 ('BridgeWidth',80,'Ширина перемычки','A09. База отверстий по центру'),
 ('BridgeDepth',50,'Глубина перемычки','A09. База отверстий по центру'),
 ('MotorPitch',31,'Шаг крепления NEMA 17','Квадрат отверстий, винты и фланцы X, Y, Z'),
 ('RailBore',3.4,'Проход М3 в планках','Только переходные полосы X и Y'),
 ('PilotDia',23,'Проход буртика двигателя','Все три фланца. Буртик двигателя Ø22'),
 ('PosX',0,'Позиция X','Каретка от центра. В пределах половины поля'),
 ('PosY',0,'Позиция стола Y','Плюс к двигателю. Координата стола, не инструмента'),
 ('PosZ',0,'Позиция Z','Плюс вверх. Проверьте зазор до платы'),
 ('ProfileFace',40,'Широкая грань 2040','По центру рельса. Базы пазов остаются ±10'),
 ('ProfileDepth',20,'Толщина 2040','Меняет толщину планок X и опор Y'),
 ('SideShift','(BaseWidth - 280 mm) / 2','Сдвиг каждой стойки','Наружу от центра'),
 ('FrontShift','BaseDepth - 280 mm','Удлинение спереди','Вдоль отрицательной Y'),
 ('BeamLength','BaseWidth + 108 mm','Длина обоих профилей X','Сечение 20 × 40, паз 6, широкая грань к рельсу'),
 ('RailLength','300 mm','Длина профилей Y','Сечение 20 × 40. Рельсы 300, длина неизменна'),
 ('TieLength','BaseWidth + 150 mm','Длина стяжек','Две одинаковые шпильки'),
 ('PinOffset','WorkX / 2 + 5 mm','Смещение штифта','По обе стороны оси X'),
 ('PitchDelta','(MotorPitch - 31 mm) / 2','Сдвиг отверстий моторов','По каждой координате от исходного положения'),
 ('TipGap','31 mm - ToolOut + PosZ - BoardThick','Просвет до платы','Минус означает погружение в материал'),
 ('LimitZ','TravelZ / 2','Предел Z от центра','Положение ограничено расчётным ходом'),
 ('MarginX','WorkX / 2 - abs(PosX)','Остаток поля X','Отрицательное значение означает выход за поле'),
 ('MarginY','WorkY / 2 - abs(PosY)','Остаток поля Y','Отрицательное значение означает выход за поле'),
 ('MarginZ','LimitZ - abs(PosZ)','Остаток хода Z','Отрицательное значение означает выход за ход'),
 ('TravelGap','TipGap - PosZ - LimitZ','Зазор в нижней точке','Минус показывает максимальное погружение'),
 ('MarginBed','(300 mm - max(BaseWidth; BaseDepth)) / 2','Поле для каймы','Запас с каждой стороны при печати основания'),
 ('StockX','WorkX + 20 mm','Ширина заготовки FR4','Припуски и отверстия под переворот'),
 ('StockY','WorkY + 20 mm','Длина заготовки FR4','Припуски с двух сторон'),
]
def sheet():
    t=d.addObject('Spreadsheet::Sheet','Params')
    t.Label='00  Параметры  ·  мм'
    for k,w in zip('ABCD',[245,138,178,520]): t.setColumnWidth(k,w)
    for k,v in zip('ABCD',['PCB160   /   R01','Размер','Имя','Что изменится']):
        t.set(k+'1',v)
    t.setBackground('A1:D1',(0.04,0.22,0.25))
    t.setForeground('A1:D1',(1.,1.,1.))
    t.setStyle('A1:D1','bold','add')
    t.setRowHeight('1',30)
    for i,(name,val,title,note) in enumerate(params,2):
        c='B'+str(i)
        t.set('A'+str(i),title)
        t.set('C'+str(i),name)
        t.set('D'+str(i),note)
        expr=isinstance(val,str)
        t.set(c,'='+val if expr else f'{val} mm')
        t.setAlias(c,name)
        t.setBackground(c,(.87,.91,.94) if expr else ((1.,.89,.63) if name.startswith('Pos') else (.68,.93,.87)))
        t.setStyle(c,'bold','add')
        t.setRowHeight(str(i),23)
    d.recompute()
    for name,val,*_ in params: assert hasattr(t,name),name
    return t

def obj(typ,label):
    o=d.addObject('Part::'+typ,typ)
    o.Label=label
    return o

def feature(s,label):
    o=obj('Feature',label)
    o.Shape=s
    return o

def setprop(o,key,v):
    if isinstance(v,str):o.setExpression(key,v)
    elif '.' not in key:setattr(o,key,v)
    else:
        p=o.Placement
        b=p.Base
        setattr(b,key[-1],float(v))
        p.Base=b
        o.Placement=p

def off(x,delta):
    if not delta:return x
    return f'({x} mm) + ({delta})' if isinstance(delta,str) else x+delta

def move(o,i,delta):
    if delta:
        key='Placement.Base.'+'xyz'[i]
        prev=dict(o.ExpressionEngine).get('.'+key)
        setprop(o,key,f'({prev}) + ({delta})' if prev else off(o.Placement.Base[i],delta))
    return o

def position(o,pt):
    for i,x in enumerate(pt):setprop(o,'Placement.Base.'+'xyz'[i],x)
    return o

def box(p,s):
    o=obj('Box','Заготовка')
    position(o,p)
    for k,x in zip(['Length','Width','Height'],s):setprop(o,k,x)
    return o

def cyl(i,p,h,dia,txt='Проход'):
    o=obj('Cylinder',txt+'  ·  '+('XYZ'[i]))
    o.Placement=App.Placement(V(),App.Rotation(axes[2],axes[i]))
    setprop(o,'Height',h)
    setprop(o,'Radius',f'({dia}) / 2' if isinstance(dia,str) else dia/2)
    return position(o,p)

def merge(tools,label='Объединение',union=True):
    if len(tools)==1:return tools[0]
    o=obj('MultiFuse' if union else 'Compound',label)
    if union:o.Shapes=tools;o.Refine=True
    else:o.Links=tools
    return o

def cut(s,tools,label='Сверление',union=False):
    if not tools:return s
    o=obj('Cut',label)
    o.Base=s
    o.Tool=merge(tools,label+' · инструменты',union)
    o.Refine=True
    return o

def poly(i,start,points,length,r=0):
    def point(a,b):
        p=[a,b];p.insert(i,start);return V(*p)
    wire=Part.makePolygon([point(a,b) for a,b in points+[points[0]]])
    s=Part.Face(wire).extrude(axes[i]*length)
    return s.makeFillet(r,[e for e in s.Edges if abs(e.tangentAt(0)[i])>.999]) if r else s

def rect_round(p,s,i,r):
    a=Part.makeBox(*s,V(*p))
    return a.makeFillet(r,[e for e in a.Edges if abs(e.tangentAt(0)[i])>.999])

def size(sh):
    b=sh.optimalBoundingBox(False)
    return ([round(x,5) for x in (b.XMin,b.YMin,b.ZMin)],[round(x,5) for x in (b.XLength,b.YLength,b.ZLength)])

def bore(i,u,v,lo,hi,dia,txt='Отверстие'):
    p=[u,v];p.insert(i,lo)
    return cyl(i,p,hi-lo,dia,txt)

def motor_holes(n,p):
    # Two local radial coordinates about the pilot. Only the four M3 holes move.
    return {i:('' if p[i]>a else '-')+'Params.PitchDelta'
            for i,a in motor_axes[n]}

motor_axes={'X_Flange':[(1,113),(2,247)],'YD_Flange':[(0,0),(2,43)],'A09':[(0,0),(1,59)]}
def machine(n,base,holes):
    groups=defaultdict(list)
    for i,u,v,a,b,dia,seat in holes:
        pt=[u,v];pt.insert(i,a)
        delta=motor_holes(n,pt) if n in motor_axes and dia==3.5 else {}
        if n in motor_axes and dia==23:dia='Params.PilotDia'
        if n.startswith(('X_Strip','Y_Top')) and dia==3.4:dia='Params.RailBore'
        if dia==8.05:dia='Params.LeadDia + 0.05 mm'
        for cb,(lo,hi,diam) in enumerate([(a,b,dia)]+([seat] if seat else [])):
            if not diam:continue
            if (n.startswith('Y_Riser') and i==2) or (n.startswith('X_Strip') and i==1):
                if not cb:hi+=2
            label=('Цековка' if cb else 'Отверстие')+f'  Ø{diam}  ({u}, {v})'
            tool=bore(i,u,v,lo,hi,diam,label)
            for j,dx in delta.items():move(tool,j,dx)
            if n in ('A01','A12') and i==1 and u==10 and v in (163,281):
                move(tool,2,'20 mm - Params.LimitZ' if v==163 else 'Params.LimitZ - 20 mm')
            groups[i,cb].append(tool)
    for (i,c),tools in sorted(groups.items()):
        base=cut(base,tools,('Цековки ' if c else 'Сверление ')+'XYZ'[i])
    return base

def drilling():
    maps=defaultdict(list)
    for file in ['2040/Drill.csv','2040/Y_Drill.csv']:
        for row in rows(file):maps[row[0]].append(row)
    for n,s in ref.items():
        key=next((k for k in ('Y_Riser','Y_Top','X_Strip','YD_Link') if n.startswith(k+'_')),n)
        if n.startswith('X_Foot_'):key='Foot_40'
        if key not in maps:continue
        p,w=size(s)
        holes=[]
        for _,plane,U,W,dia,*tail in maps[key]:
            if key.startswith('YD_'):side,cb,dep=tail
            else:cb,dep,side=tail
            i={'XY':2,'XZ':1,'YZ':0}[plane]
            xyz=[v for j,v in enumerate(p) if j!=i]
            u,v=[x+float(y.replace(',','.')) for x,y in zip(xyz,[U,W])]
            a,b=p[i],p[i]+w[i]
            depth=float(dep.split()[0].replace(',','.')) if dep else w[i]
            lower=side in ['слева','низ','перед','-']
            seat=(a,a+depth) if lower else (b-depth,b)
            diam=8.05 if dia=='Tr8x2' else float(dia.lstrip('M').replace(',','.'))
            holes.append((i,u,v,*(seat if dia.startswith('M') else (a,b)),diam,
                          (*seat,float(cb.replace(',','.'))) if cb else None))
        if key=='Y_Riser':p[1]='140 mm - Params.BaseDepth'; w[1]='Params.BaseDepth'
        if key=='Y_Riser':w[2]='40 mm - Params.ProfileDepth'
        if key=='X_Strip':w[1]='28 mm - Params.ProfileDepth'
        if key=='X_Web':p[0]='-Params.BaseWidth / 2';w[0]='Params.BaseWidth'
        model[n]=machine(n,box(p,w),holes)
    data=defaultdict(list)
    for n,i,u,v,a,b,dia,why,c,e,t in rows('holes.csv'):
        data[n].append(('xyz'.index(i),*map(float,(u,v,a,b,dia)),tuple(map(float,(c,e,t))) if t else None))
    for n in ('A04_179','A04_265'):data[n].append((2,0,59,int(n[-3:])-6,int(n[-3:])+6,12,None))
    data['XN'].append((0,113,247,-16,16,8.05,None))
    for n,holes in data.items():
        p,w=size(ref[n])
        if n in ['A01','A12','A03']:
            p[0]='-Params.PlateSize / 2'
            p[2]=f'{p[2]+50} mm - Params.PlateSize / 2'
            w[0]=w[2]='Params.PlateSize'
        if n in ('A02L','A02R'):
            stock=zbar(n,ref[n])
            model[n]=machine(n,stock,holes)
            continue
        if n=='A09':
            p[:2]=['-Params.BridgeWidth / 2','59 mm - Params.BridgeDepth / 2']
            w[:2]=['Params.BridgeWidth','Params.BridgeDepth']
        if n in ['XN','N01','A05']:
            stock=feature(rect_round(p,w,1,{'XN':1.5,'N01':2,'A05':4}[n]),'Скруглённая заготовка')
        elif n=='A06':
            stock=feature(poly(2,185,[(-46,-.5),(-46,-23),(-35,-30),(35,-30),(46,-23),(46,-.5)],60),'Контур крышки')
        else:stock=box(p,w)
        if n in ('A05','A06'):holes.append((2,0,0,184,246,'Params.SpindleDia',None))
        model[n]=machine(n,stock,holes)

def drive():
    # Keep shoulders and coupler lengths unchanged, moving the X end units apart.
    for name,i,uv,ends in [
        ('X_Tr8',0,[113,247],[-178,-161,162,185,222]),
        ('YD_Tr8',1,[0,43],[-137,-125,119,142,163]),
        ('TR8x2',2,[0,59],[157,287,310.5,323])]:
        tools=[]
        for a,b,dia in zip(ends,ends[1:],[6,'Params.LeadDia',6,5] if i!=2 else ['Params.LeadDia',6,5]):
            o=bore(i,*uv,a,b,dia,'Ступень вала')
            if i==0:
                move(o,0,'-Params.SideShift' if a<0 else 'Params.SideShift')
                if a<0<b:o.setExpression('Height','Params.BaseWidth + 43 mm')
            tools.append(o)
        model[name]=merge(tools)
    for n,fl,i in [('X_NEMA17','X_Flange',0),('YD_Motor','YD_Flange',1),('NEMA17','A09',2)]:
        p,w=size(ref[n])
        motor=feature(rect_round(p,w,i,4 if i==2 else 3),'Корпус NEMA 17')
        drills=[]
        for u in (-1,1):
            for v in (-1,1):
                pt=p[:]
                for (j,a),sign in zip(motor_axes[fl],(u,v)):
                    pt[j]=f'{a} mm + ({sign}) * Params.MotorPitch / 2'
                drills.append(cyl(i,pt,5.5 if i!=2 else 6,3,'Резьба М3'))
        model[n]=cut(motor,drills)
    for n,s in ref.items():
        if n.startswith(('Profile_','X_2040_')):
            i=int(n.startswith('Profile_'))
            model[n]=profile(i,s)
        if n.startswith('Rod_M8_'):
            model[n]=cyl(0,['-Params.TieLength / 2',int(n.split('_')[-1]),-10],'Params.TieLength','Params.RodDia')
    model['tool']=cyl(2,[0,0,'122 mm - Params.ToolOut'],'Params.ToolOut',3.175)
    model['D52']=cyl(2,[0,0,169],90,'Params.SpindleDia')

def table():
    blank=box(['-Params.StockX / 2','-Params.StockY / 2',91],
              ['Params.StockX','Params.StockY','Params.BoardThick'])
    slot=Part.makeCylinder(1.525,6,V(-.325,0,90)).fuse(Part.makeCylinder(1.525,6,V(.325,0,90)))
    slot=slot.fuse(Part.makeBox(.65,3.05,6,V(-.325,-1.525,90))).removeSplitter()
    model['FR4_blank']=cut(blank,[cyl(2,['-Params.PinOffset',0,90],6,3.05),
                    move(feature(slot,'Продольный паз 3,7 × 3,05'),0,'Params.PinOffset')])
    deck=feature(rect_round([-107.5,-105,69],[215,210,12],2,4),'Плита стола')
    pad=feature(rect_round([-102.5,-100,81],[205,200,10],2,3),'Плита POM')
    dh=[]; ph=[]
    for sign,n in [(-1,'Pins'),(1,'Pins001')]:
        x='-Params.PinOffset' if sign<0 else 'Params.PinOffset'
        model[n]=cyl(2,[x,0,82.2],10,3)
        ph.append((2,x,0,82.2,92,3,None))
        dh.append((2,18*sign,0,69,81,4.5,(76.5,81,8)))
        for y in (-83,83):
            dh.append((2,95*sign,y,69,81,4,None))
            ph.append((2,95*sign,y,81,91,4.5,(86.5,91,8)))
        for x in (62,82):
            for y in (-38,-18,18,38):
                dh.append((2,sign*x,y,69,81,3.5,(77.7,81,6.5)))
    model['Table_215x210']=machine('Table',deck,dh)
    model['POM_spoilboard']=machine('POM',pad,ph)

def frame():
    # Triangular lightening pockets are separate, movable B-rep tools.
    # Split operations by direction, so a compound never has intersecting tools.
    def pocket(i,t,pts,h,r):
        return feature(poly(i,t,pts,h,r),'Окно  ·  R'+str(r))
    def relief(start,length,y,z,dia,tie=False):
        a=dia/math.sqrt(8)
        roof=pocket(0,start,[(y-a,z+a),(y+a,z+a),(y,z+2*a)],length,0)
        if tie:
            move(roof,2,'(Params.RodDia - 8 mm) / sqrt(2)')
        return merge([roof,cyl(0,[start,y,z],length,'Params.RodDia + 1.6 mm' if tie else dia)],'Канал с печатным сводом')
    def key(s,y,notch):
        g=.30 if notch else 0
        return pocket(2,-31 if notch else -30,[(s*x,y+v) for x,v in [
            (134-g,-11-g),(145,-11-g),(145,11+g),(134-g,11+g)]],48 if notch else 46,2+g)
    def side(s):return 'Params.SideShift' if s>0 else '-Params.SideShift'
    def front(o):return move(o,1,'-Params.FrontShift')
    base=box(['-Params.BaseWidth / 2','140 mm - Params.BaseDepth',-30],['Params.BaseWidth','Params.BaseDepth',46])
    windows=[]; bores=[]; dowels=[]; notches=[]; sides=[]; frontcuts=[]
    for s in [-1,1]:
        for lo,hi in [(-116,-74),(-50,3),(12,80)]:
            for pts in [[(s*5,lo),(s*56,lo),(s*56,hi-12)],[(s*5,lo+12),(s*5,hi),(s*56,hi)]]:
                windows.append(pocket(2,-31,pts,48,2.4))
        for lo,hi in ([(-117,-75),(-25,51),(104,130)] if s<0 else [(-25,51),(104,130)]):
            if lo==104:windows.append(pocket(2,-31,[(s*86,lo),(s*103,lo),(s*103,hi),(s*86,hi)],48,3))
            else:
                for pts in [[(s*86,lo),(s*126,lo),(s*126,hi-12)],[(s*86,lo+12),(s*86,hi),(s*126,hi)]]:
                    windows.append(pocket(2,-31,pts,48,2.5))
        for x,y in [(72,y) for y in (-122,-39,39,122)]+[(18,-128),(26,115)]:
            bores.append(cyl(2,[s*x,y,-31],48,5.6,'Проход М5'))
        for y in (-25,13):
            sides.append(move(pocket(0,-142 if s<0 else 124,[(y,-23),(y+32,-23),(y+16,4)],18,2),0,side(s)))
        for a,b in [(24,60),(86,124)]:
            frontcuts.append(front(pocket(1,-142,[(s*a,-23),(s*b,-23),(s*(a+b)/2,7)],28,2)))
        for y in (-62,92):notches.append(move(key(s,y,True),0,side(s)))
        for y in (-38,65,120):
            dowels.append(move(cyl(2,[s*120,y,-7],24,10.6,'Бочонок М6'),0,side(s)))
            sides.append(move(relief(110 if s>0 else -141,31,y,3,7),0,side(s)))
    frontcuts.append(front(pocket(1,-142,[(-11,-23),(11,-23),(0,5)],28,2)))
    for tools,title in [(windows,'Фермы основания'),(bores,'Опоры привода и направляющих'),(frontcuts,'Фасад'),
            (notches,'Ответные пазы'),(dowels,'Бочонки М6'),(sides,'Боковые окна и стяжка М6'),
            ([cyl(2,[117,-100,-31],48,22.5)],'Аварийная кнопка'),([cyl(2,[117,-100,-31],42,34)],'Выборка кнопки'),
            ([relief(-155,310,y,-10,9.6,True) for y in (-62,92)],'Два канала М8')]:
        base=cut(base,tools,title)
    model['01_Base']=base
    for s,n in [(-1,'02_Left'),(1,'03_Right')]:
        # Preserve the asymmetric beam cover of the released R01, including the coupler relief.
        crown=ref[n].common(Part.makeBox(460,340,100,V(-230,-170,182)))
        top=feature(crown,'Кожух балки R01')
        def mirror(q):return q if s==1 else q.mirror(V(),axes[0])
        body=poly(0,140,[(-101,15),(140,15),(140,182),(77,182),(63,168)],62)
        inset=poly(1,-155,[(135,14),(140,14),(140,74),(148,110),(148,190),(135,190)],310)
        post=feature(mirror(body.cut(inset)),'Наклонная стойка')
        triangles=[[(-58,26),(-18,66),(-18,26)],[(0,26),(0,84),(58,26)],[(14,98),(77,158),(77,35)]]
        post=cut(post,[pocket(0,138 if s>0 else -205,pts,67,5) for pts in triangles],'Окна стойки')
        def floor(y):return 4+(y+101)*153/164
        ramp=poly(0,138,[(-95,floor(-95)),(65,floor(65)),(65,185),(-95,185)],67)
        post=cut(post,[feature(mirror(rect_round([161,a,0],[28,b-a,190],2,6).common(ramp)),'Выборка 11 мм')
                       for a,b in [(-79,-18),(-2,54)]],'Рёбра ската')
        # A constant-radius nose and a variable-length shoe overlap inside an uncut zone.
        nose=Part.makeBox(62,21,46,V(140,-140,-30))
        nose=nose.makeFillet(6,[e for e in nose.Edges if e.CenterOfMass.x>201 and e.CenterOfMass.y<-139 and abs(e.Length-46)<.01])
        shoe=merge([front(feature(mirror(nose),'Носок R6')),box([140 if s>0 else -202,'160 mm - Params.BaseDepth',-30],
                   [62,'Params.BaseDepth - 20 mm',46])]+[key(s,y,False) for y in (-62,92)],'Башмак')
        shoe=cut(shoe,[front(pocket(1,-141,[(s*152,-23),(s*190,-23),(s*171,7)],21,2))],'Фасад')
        shoe=cut(shoe,[pocket(0,138 if s>0 else -204,pts,66,2.3) for pts in
                    [[(-24,-15),(16,-15),(-4,8)],[(23,-15),(52,-15),(40,12)]]],'Боковые окна')
        shoe=cut(shoe,[cyl(2,[s*174,y,-31],15,8.4,'Вставка ножки') for y in (-108,115)],'Ножки')
        shoe=cut(shoe,[relief(133 if s>0 else -203,70,y,-10,9.6,True) for y in (-62,92)]+
                      [relief(139 if s>0 else -203,64,y,3,7) for y in (-38,65,120)],'Стяжки')
        post=cut(post,[box([s*x-5.3,112.9,158.7],[10.6,32.2,5.3]) for x in (162,183)],'Гайки балки')
        post=cut(post,[cyl(2,[s*x,118,152],32,6.8,'М6') for x in (162,183)],'Крепление балки')
        model[n]=merge([shoe,post,top])

def zbar(n,s):
    # Same slot layout as axis.z2040, then the inner relief beside N01/A04/A07.
    xc=-32 if n=='A02L' else 32
    part=box([xc-20,55,126],[40,20,214])
    slot=[(-3,1),(3,1),(3,-2.2),(5,-2.2),(5,-4),(2,-7.8),(-2,-7.8),(-5,-4),(-5,-2.2),(-3,-2.2)]
    tools=[]
    for sign in (-1,1):
        tools.append(feature(poly(2,125,[(xc+sign*(20+v),65+u) for u,v in slot],216),'Боковой паз'))
        for a in (-10,10):
            tools.append(feature(poly(2,125,[(xc+a+u,65+sign*(10+v)) for u,v in slot],216),'Паз 6'))
        tools.append(bore(2,xc+10*sign,65,125,341,4.2,'Сердцевина'))
    part=cut(part,tools,'Пазы профиля')
    part=cut(part,[box([-18.5 if n=='A02L' else 11.5,54,155],[7,22,164])],'Выборка к гайке')
    return part

def profile(i,s):
    # Local cross section from portal.extrusion. The rail datum is fixed.
    y_axis=i==1
    mid=s.BoundBox.Center
    p=([f'{mid.x} mm - Params.ProfileFace / 2','-Params.RailLength / 2','56 mm - Params.ProfileDepth'] if y_axis
       else ['-Params.BeamLength / 2','98 mm',f'{mid.z} mm - Params.ProfileFace / 2'])
    part=box(p,['Params.'+v for v in (['ProfileFace','RailLength','ProfileDepth'] if y_axis else ['BeamLength','ProfileDepth','ProfileFace'])])
    slot=[(-3,1),(3,1),(3,-2.2),(5,-2.2),(5,-4),(2,-7.8),(-2,-7.8),(-5,-4),(-5,-2.2),(-3,-2.2)]
    tools=[]
    for sign in (-1,1):
        pts=[(mid.x+sign*(20+v),46+u) if y_axis else (108+u,mid.z+sign*(20+v)) for u,v in slot]
        tool=feature(poly(i,-210,pts,420),'Боковой паз')
        move(tool,0 if y_axis else 2,f'({sign}) * (Params.ProfileFace / 2 - 20 mm)')
        half='10 mm - Params.ProfileDepth / 2'
        tools.append(move(tool,2 if y_axis else 1,half))
        drill=bore(i,mid.x+sign*10 if y_axis else 108,46 if y_axis else mid.z+sign*10,-210,210,4.2,'Сердцевина')
        tools.append(move(drill,2 if y_axis else 1,half))
        for a in [-10,10]:
            pts=[(mid.x+a+u,46+sign*(10+v)) if y_axis else (108+sign*(10+v),mid.z+a+u) for u,v in slot]
            tool=feature(poly(i,-210,pts,420),'Паз 6')
            if sign<0:move(tool,2 if y_axis else 1,'20 mm - Params.ProfileDepth')
            tools.append(tool)
    part=cut(part,tools,'Пазы профиля')
    taps=[]
    if y_axis:
        for i in range(12):
            taps.append(bore(2,mid.x,-137.5+i*25,48,56,3,'Резьба M3 рельса'))
    else:
        for i in range(14):
            taps.append(bore(1,-162.5+i*25,mid.z,98,106,3,'Резьба M3 рельса'))
    part=cut(part,taps,'Резьбы рельса')
    return part

def assemble():
    pal,scene=json.loads(gzip.decompress((OUT/'2040/scene.json.gz').read_bytes()))
    info={n.replace('.','_'):(pal[m],g) for n,m,g,*_ in scene}
    info['Pins001']=info['Pins']
    zinfo=json.loads((OUT/'colors.json').read_text())
    Z={r[0]:(r[1],int(r[2])) for r in rows('parts.csv')}
    bolts={r[1] for r in rows('Screw_positions.csv')}
    names=['Рама  ·  PETG','Стяжки и опоры','Y  ·  профили и рельсы','Y  ·  винт и привод','Y  ·  стол и плата',
           'X  ·  балка и рельсы','X  ·  винт и привод','Z  ·  каретка X и направляющие','Z  ·  привод','Z  ·  ползун и шпиндель',
           'Крепёж рамы','Крепёж Y','Крепёж X','Крепёж Z']
    groups=[]
    for i,desc in enumerate(names,1):
        group=d.addObject('App::DocumentObjectGroup','Unit')
        group.Label=f'{i:02}  {desc}'
        groups.append(group)
    for n,s in ref.items():
        native=n in model
        if not native:model[n]=feature(s,n)
        o=model[n]
        o.Label=n
        center=s.BoundBox.Center
        col,tag=info.get(n,('#a8bac2',''))
        delta=defaultdict(list)
        if n in Z:
            kind,moving=Z[n]
            group=9 if moving else 8 if kind in ('bearing','motor','bridge','drive','screw','stops') else 7
            delta[0].append('Params.PosX')
            if moving:delta[2].append('Params.PosZ')
            if n.startswith('Hall_'):delta[2].append('20 mm - Params.LimitZ' if n=='Hall_163' else 'Params.LimitZ - 20 mm')
            col=zinfo.get(n,{'spindle':'#ced8de','motor':'#14222b','trucks':'#145580','cap':'#067872',
                              'nut':'#dc9432','xnut':'#dc9432','saddle':'#758797','bars':'#758797'}.get(kind,'#bdc9d1'))
        elif n.startswith('X_block_'):
            group=7
            delta[0].append('Params.PosX')
        elif tag=='Y':
            group=4
            delta[1].append('Params.PosY')
        elif n.startswith(('YD_','Drive_')):group=3
        elif n.startswith(('Y_','Profile_','Rail_')):group=2
        elif n.startswith('X_'):
            group=5 if n.startswith(('X_guide','X_2040','X_Web','X_Low','X_M3_','X_Plate','X_Strip','X_Foot','X_Cheek','X_End','X_nut','X_bolt')) else 6
        else:group=0 if n in ('01_Base','02_Left','03_Right') else 1
        if n.startswith(('02_Left','03_Right','Washer_M','Bolt_M6','Barrel_M','Lock_M8','Insert_','Foot_','Adjust_')) or (
                group in (5,6) and not n.startswith(('X_Tr8','X_2040','X_Web','X_Low','X_guide','X_M3_','X_Plate','X_Strip'))):
            delta[0].append('Params.SideShift' if center.x>0 else '-Params.SideShift')
        if n.startswith('Y_FootNut'):delta[2].append('20 mm - Params.ProfileDepth')
        if n.startswith(('X_WebNut','X_EndNut')):delta[1].append('Params.ProfileDepth - 20 mm')
        # Counterbores on the outer face stay at stock depth. Bolt seats remain fixed.
        for prefix,key in [('motor_M','A09'),('X_MotorBolt','X_Flange'),('YD_MotorBolt','YD_Flange')]:
            if n.startswith(prefix):
                for i,v in motor_holes(key,center).items():delta[i].append(v)
        if n in bolts or (not native and n.startswith(('X_PlateNut','X_EndNut','X_WebNut','Y_FootNut','X_nut','Drive_nut','Drive_washer','Rail_washer'))):
            if n in bolts:col='#34475a'
            group=10 if group<2 else 11 if group<5 else 12 if group<7 else 13
        for i,terms in delta.items():move(o,i,' + '.join('('+v+')' for v in terms))
        o.addProperty('App::PropertyString','StepID','PCB160')
        o.StepID=n
        o.addProperty('App::PropertyString','Tint','PCB160')
        o.Tint=col
        groups[group].addObject(o)

def main(path):
    global ref,d,t,model
    ref=reference()
    print('STEP imported',len(ref),flush=True)
    d=App.newDocument('PCB160_R01')
    model={}
    t=sheet()
    frame()
    drive()
    table()
    drilling()
    print('Parametric parts',len(model),flush=True)
    d.recompute()
    assemble()
    d.recompute()
    print('Model',len(model),len(d.Objects),flush=True)
    for n,o in model.items():
        if o.Shape.isNull() or len(o.Shape.Solids)!=1 or not o.isValid():
            raise ValueError((n,o.State))
        diff=abs(o.Shape.Volume-ref[n].Volume)
        if diff>.002: print('Volume delta',n,diff,flush=True)
        assert diff<(.2 if n=='01_Base' else .002),n
    d.saveAs(str(path))
    App.closeDocument(d.Name)

if __name__=='__main__':main(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else FILE)
