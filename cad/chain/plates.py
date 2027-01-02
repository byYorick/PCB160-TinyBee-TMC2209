# From lower left of the top face, +X right, +Y rear. No counterbores.
plates={'A09':(80,50,8,340,34,[(40,25,23)]+[(x,31,5.5) for x in (8,72)]+
              [(x,y,3.5) for x in (24.5,55.5) for y in (9.5,40.5)]),
        'A10':(80,20,6,134,55,[(8,10,5.5),(72,10,5.5)])}
for z in [192,262]:
    holes=[]
    for h in [10,30]:
        ends=[-172.5,172.5] if h+z==202 else [-183,-162,162,183]
        holes.extend((x+194,h,5.5) for x in [-125,-75,-25,25,75,125]+ends)
    plates['X_Back_'+str(z)]=(388,40,8,z,118,holes)

# A02 solid bar. Front / rear are measured from the SAME lower end.
FRONT=tuple(range(15,166,25))
REAR=(20,45,96,123,160,175)
SHIFTS={140:236,255:263,285:300}
def taps(x):
    for h in FRONT:yield (x,55,h+140),(0,1,0),3,10
    for h in REAR:yield (x,75,h+140),(0,-1,0),4,10
    yield (x,65,140),(0,0,1),5,11
    yield (x,65,340),(0,0,-1),5,16

# A01 stock in machine coordinates. Datum is the lower left corner, seen from -Y.
BACK_Z=132
BACK_HEIGHT=200
OLD_DATUM={'A01':130, 'A12':232}
