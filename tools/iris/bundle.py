from pathlib import Path
import zipfile,json
for name,out in [('omega','cc'),('iris','ir')]:
 with zipfile.ZipFile('original/'+name+'.jar') as src,zipfile.ZipFile(name+'.jar','w',zipfile.ZIP_DEFLATED) as dst:
  files={str(f.relative_to('out/'+out)):f.read_bytes() for f in Path('out/'+out).rglob('*.class')}
  for item in src.namelist():
   if item in files:continue
   data=src.read(item)
   if item=='fabric.mod.json':
    m=json.loads(data)
    if name=='omega':
     m.pop('breaks')
     m['version']='0.2.0+lab.1'
    else:m['version']='1.12.3+mc26.3.lab.1'
    data=json.dumps(m).encode()
   dst.writestr(item,data)
  for n,b in files.items():dst.writestr(n,b)
