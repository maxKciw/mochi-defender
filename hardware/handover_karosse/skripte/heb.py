import sys; sys.path.insert(0,'parts'); import assemble as a; g=a.g
p=a.build(); body=p['karosse'][0]
rest={k:v[0] for k,v in p.items() if k in ('chassis','iphone','akku','platine','schalter','getriebe','lenkservo','spurstange','achsschenkel','felgen','reifen')}
print('Sitz (dz=0):', {k: round((body^m).volume(),1) for k,m in rest.items()})
worst={}
for dz in range(2,92,3):
    b=body.translate([0,0,dz])
    for k,m in rest.items():
        v=(b^m).volume()
        if v>0.05: worst[k]=max(worst.get(k,(0,0)),(round(v,1),dz))
print('Abheben 2..90 mm, groesste Ueberschneidung (mm3, bei dz):', worst or 'keine')
