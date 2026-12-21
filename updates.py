"""Gestion locale des composants de Minecraft Lab, sous le verrou du menu."""
from pathlib import Path
import concurrent.futures as futures
import hashlib, io, json, os, re, shutil, tempfile, time, urllib.request, urllib.parse, zipfile
from packaging.version import Version
from packaging.specifiers import SpecifierSet

ROOT = Path(__file__).resolve().parent
MC = "26.3"
BOTH = ("solo", "coop")
# nom, identifiant Modrinth, sous-dossier, préfixe, profils
COMP = {
 "sodium": ("Sodium","AANobbMI","mods","sodium-fabric-",BOTH),
 "iris": ("Iris","YL57xq9U","mods","iris-fabric-",("solo",)),
 "couchcraft_omega": ("Couchcraft Omega",None,"mods","couchcraft-omega-",("coop",)),
 "shader": ("Complementary Unbound","R6NEzAwj","shaderpacks","ComplementaryUnbound_r",("solo",)),
 "vb": ("Visual Brilliance","qTJIHgKw","resourcepacks","visual-brilliance-",BOTH),
 "controlify": ("Controlify","DOUdJVEm","mods","controlify-",("solo",)),
 "yet_another_config_lib_v3": ("YACL","1eAoo2KR","mods","yet_another_config_lib_v3-",("solo",)),
 "fabric-api": ("Fabric API","P7dR8mSH","mods","fabric-api-",BOTH),
}
OMEGA="Vasissualiyp/CouchcraftOmega"
HUD="dev/couchcraft/render/CouchHud.class"
POST="assets/minecraft/post_effect/end_of_frame.json"
TERRAIN="assets/sodium/shaders/blocks/block_layer_opaque."
FOG={"vsh":"0cb84db2d11654ca90e9ef68c5ff617336557f34d6c44f3e3650c9d8a8bee0f9",
     "fsh":"2b474e0b32611811294741fb73643d78e882abc02a73575e1b990f56b58c9742"}
def require(ok,msg):
    if not ok: raise ValueError(msg)
def log(s):
    (ROOT/"logs").mkdir(exist_ok=True)
    with (ROOT/"logs/updates.log").open("a") as f: print(time.strftime("%F %T"),s,file=f)
def sha(data): return hashlib.sha256(data).hexdigest()
def ver(s):
    m=re.match(r"^v?(\d+(?:\.\d+){1,3})(?:[+_-]|$)",s)
    require(m,"Version illisible : "+s)
    return m[1]
def ext(k):return ".jar" if COMP[k][2]=="mods" else ".zip"
def path_for(k,mode):
    _,_,folder,prefix,_=COMP[k]
    items=list((ROOT/mode/folder).glob(prefix+"*"+ext(k)))
    require(len(items)==1 and not items[0].is_symlink(),COMP[k][0]+" absent ou en double")
    return items[0]
def version(k,path):
    if ext(k)==".jar":
        with zipfile.ZipFile(path) as z:
            meta=json.loads(z.read("fabric.mod.json"))
            require(meta["id"]==k,"Identifiant différent : "+k)
            return ver(meta["version"])
    return ver(path.stem[len(COMP[k][3]):])
def installed():
    result={}
    for k,(_,_,_,_,modes) in COMP.items():
        vs={version(k,path_for(k,m)) for m in modes}
        require(len(vs)==1,"Versions divergentes : "+k)
        result[k]=vs.pop()
    return result

def fetch(url,limit,timeout=6):
    req=urllib.request.Request(url,headers={"User-Agent":"MinecraftLab-Batocera/1.1"})
    with urllib.request.urlopen(req,timeout=timeout) as f:
        require(f.geturl().startswith("https://"),"Redirection non sécurisée")
        data=f.read(limit+1)
        require(len(data)<=limit,"Réponse trop grande")
        return data
def latest(k):
    _,project,_,prefix,_=COMP[k]
    if project:
        params={"game_versions":json.dumps([MC])}
        if ext(k)==".jar":params["loaders"]='["fabric"]'
        url="https://api.modrinth.com/v2/project/"+project+"/version?"+urllib.parse.urlencode(params)
        releases=json.loads(fetch(url,8000000))
        for r in releases:
            if r["version_type"]!="release" or r["project_id"]!=project or MC not in r["game_versions"]:continue
            if ext(k)==".jar" and "fabric" not in r["loaders"]:continue
            a=next((x for x in r["files"] if x["primary"] and x["filename"].endswith(ext(k))),None)
            if not a:continue
            name=a["filename"]
            require(name.startswith(prefix) and a["url"].startswith("https://cdn.modrinth.com/data/"+project+"/"),"Source ou format inattendu")
            return (ver(name[len(prefix):-4]),name,a["url"],"sha512",a["hashes"]["sha512"])
    else:
        r=json.loads(fetch("https://api.github.com/repos/"+OMEGA+"/releases/latest",1000000))
        require(not r["draft"] and not r["prerelease"],"Pas de version stable")
        v=ver(r["tag_name"]);name=prefix+v+".jar"
        a=next(x for x in r["assets"] if x["name"]==name)
        url=a["browser_download_url"]
        require(url.startswith("https://github.com/"+OMEGA+"/releases/download/"),"Source Omega inattendue")
        return (v,name,url,"sha256",a["digest"].removeprefix("sha256:"))
    raise ValueError("Aucune version stable compatible")
def check():
    current=installed()
    pending={};failed=[]
    with futures.ThreadPoolExecutor(max_workers=8) as pool:
        jobs={k:pool.submit(latest,k) for k in COMP}
        for k,job in jobs.items():
            try:
                entry=job.result()
                if Version(entry[0])>Version(current[k]):pending[k]=entry
            except Exception as e:
                failed.append(k);log(f"Contrôle {k} : {e!r}")
    log(f"Disponibles {list(pending)} • non vérifiés {failed}")
    return pending,failed

def patch(name,data):
    if name==HUD:
        if sha(data)=="b5e27c2699aaf397ddf989848ac66fc79fbd8b65f81fa26e5dba30c17be4a27e":return data
        require(sha(data)=="e943b86a851ffc7bf44a722d47f370cb813c09892db52c1fa6f56c5b243ef0ae","Omega : nouveau code du curseur J1 à valider")
        old=bytes.fromhex("2bb400329a003d2cb4006f")
        require(data.count(old)==1,"Curseur J1 inconnu")
        return data.replace(old,bytes.fromhex("2bb4005ac6003d2cb4006f"))
    if name==POST:
        j=json.loads(data);p=j["passes"]
        require([a["fragment_shader"] for a in p[-4:]]==["vb:post/taa","vb:post/camera_store","vb:post/copy_history","vb:post/copy_history"] and p[-5]["output"]=="composited" and p[-1]["output"]=="minecraft:main","Visual Brilliance : anticrénelage à vérifier")
        p[-1]["inputs"][0]["target"]="composited"
        del p[-4:-1]
        for k in ("history","previous_camera"):del j["targets"][k]
        return json.dumps(j,indent=2).encode()
    if name.startswith(TERRAIN):
        require(sha(data)==FOG[name.split(".")[-1]],"Visual Brilliance : brouillard Sodium à vérifier")
        return data.replace(b"#ifdef USE_FOG",b"#if 1 // Sodium 0.9.4 always supplies fog")
    return data

def prepare(k,item,mode,raw,dest):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        require(len(set(z.namelist()))==len(z.infolist()) and sum(i.file_size for i in z.infolist())<384*1024**2 and z.testzip() is None,"Archive invalide")
        if k=="shader":require("shaders/shaders.properties" in z.namelist(),"Shader invalide")
        if k=="vb":
            x=json.loads(z.read("pack.mcmeta"))["pack"]
            def major(v):return v[0] if isinstance(v,list) else v
            require(major(x["min_format"])<=97<=major(x["max_format"]),"Format du pack incompatible")
        needed=({HUD} if k=="couchcraft_omega" else {POST,TERRAIN+"vsh",TERRAIN+"fsh"} if k=="vb" else set()) if mode=="coop" else set()
        if needed:
            require(needed.issubset(z.namelist()),"Correctifs locaux à réexaminer")
            require(not any(n.upper().endswith((".RSA",".SF",".DSA")) for n in z.namelist()),"Archive signée non modifiable")
            with zipfile.ZipFile(dest,"w") as w:
                for i in z.infolist():
                    data=z.read(i)
                    w.writestr(i,patch(i.filename,data) if i.filename in needed else data)
        else:dest.write_bytes(raw)
    require(version(k,dest)==item[0],"Version interne inattendue : "+k)

def matches(v,rule):
    if isinstance(rule,list):return any(matches(v,r) for r in rule)
    if rule=="*":return True
    for part in rule.split():
        part=part.rstrip("-")
        if part.startswith("~"):part="~="+part[1:]+(".0" if part.count(".")==1 else "")
        if part[0].isdigit():part="=="+part.replace(".x",".*")
        if not SpecifierSet(part).contains(v.split("+")[0],prereleases=True):return False
    return True
def validate(files):
    for mode in BOTH:
        ids={"minecraft":MC,"java":"25","fabricloader":"0.20.1"}
        metas=[]
        for k,(_,_,folder,_,modes) in COMP.items():
            if folder!="mods" or mode not in modes:continue
            with zipfile.ZipFile(files.get((k,mode)) or path_for(k,mode)) as z:
                m=json.loads(z.read("fabric.mod.json"))
                require(m["id"]==k,"Mod inattendu")
                ids[k]=m["version"];metas.append(m)
                for entry in m.get("jars",[]):
                    with zipfile.ZipFile(io.BytesIO(z.read(entry["file"]))) as dep:
                        if "fabric.mod.json" in dep.namelist():
                            d=json.loads(dep.read("fabric.mod.json"))
                            ids.setdefault(d["id"],d["version"])
        for m in metas:
            for dep,rule in m.get("depends",{}).items():
                require(dep in ids and matches(ids[dep],rule),f"{mode} / {m['id']} requiert {dep} {rule}")
            for dep,rule in m.get("breaks",{}).items():
                require(dep not in ids or not matches(ids[dep],rule),f"{m['id']} incompatible avec {dep}")

STORE=ROOT/'backups/updates'
JOURNAL=STORE/'pending.json'
LAST=STORE/'last.json'
def atomic(p,data):
    p.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        f.write(data);f.flush();os.fsync(f.fileno())
    os.replace(f.name,p)
    fd=os.open(p.parent,os.O_DIRECTORY)
    try:os.fsync(fd)
    finally:os.close(fd)
def safe(rel):
    p=Path(rel)
    require(not p.is_absolute() and '..' not in p.parts and p.parts[0] in BOTH,"Chemin non géré")
    require((len(p.parts)==3 and p.parts[1] in ('mods','resourcepacks','shaderpacks')) or str(p) in ('solo/config/iris.properties','solo/options.txt','coop/options.txt'),"Fichier non géré")
    require((ROOT/p).resolve()==ROOT/p,"Lien inattendu")
    return ROOT/p
def snapshot(paths):
    STORE.mkdir(parents=True,exist_ok=True)
    folder=Path(tempfile.mkdtemp(prefix=time.strftime('%Y%m%d-%H%M%S-'),dir=STORE))
    state={}
    for rel in paths:
        p=safe(rel)
        state[rel]=None
        if p.exists():
            data=p.read_bytes()
            atomic(folder/rel,data)
            state[rel]=sha(data)
    atomic(folder/'manifest.json',json.dumps(state,indent=2).encode())
    return folder.name
def contents(name):
    require(bool(re.fullmatch(r'\d{8}-\d{6}-[a-z0-9_]+',name)),"Sauvegarde inconnue")
    d=STORE/name
    out={}
    for rel,h in json.loads((d/'manifest.json').read_text()).items():
        safe(rel)
        out[rel]=None if h is None else (d/rel).read_bytes()
        require(h is None or sha(out[rel])==h,"Sauvegarde endommagée")
    return out
def write_changes(changes):
    for rel,data in changes.items():
        if data is not None:atomic(safe(rel),data)
    for rel,data in changes.items():
        if data is None:safe(rel).unlink(missing_ok=True)
def recover():
    if JOURNAL.exists():
        j=json.loads(JOURNAL.read_text())
        write_changes(contents(j['before']))
        if j['prior'] is None:LAST.unlink(missing_ok=True)
        else:atomic(LAST,json.dumps(j['prior']).encode())
        JOURNAL.unlink()
        log('Opération interrompue annulée')
def transaction(changes,pairs):
    require(not JOURNAL.exists(),"Restauration nécessaire")
    before=snapshot(changes)
    j=dict(before=before,prior=json.loads(LAST.read_text()) if LAST.exists() else None)
    atomic(JOURNAL,json.dumps(j).encode())
    try:
        write_changes(changes)
        for rel,data in changes.items():
            p=safe(rel)
            require((not p.exists()) if data is None else p.read_bytes()==data,"Vérification après écriture impossible")
        validate({})
        result=installed()
        atomic(LAST,json.dumps(dict(before=before,pairs=pairs),indent=2).encode())
        JOURNAL.unlink()
    except Exception:
        recover()
        raise
    log(f"Opération terminée, sauvegarde {before} : {result}")
    return result

def redirects(pairs,changes):
    for old,new in pairs:
        a,b=safe(old),safe(new)
        if a==b or a.suffix!='.zip':continue
        rel='solo/config/iris.properties' if a.parent.name=='shaderpacks' else str(Path(old).parents[1]/'options.txt')
        f=safe(rel)
        if f.exists():
            data=changes.get(rel,f.read_bytes())
            changes[rel]=data.replace(a.name.encode(),b.name.encode())
        if a.parent.name=='shaderpacks' and Path(str(a)+'.txt').exists():
            require(not Path(str(b)+'.txt').exists(),"Deux profils de shader à départager")
            changes[new+'.txt']=safe(old+'.txt').read_bytes()
            changes[old+'.txt']=None
def rollback():
    j=json.loads(LAST.read_text())
    pairs=[(b,a) for a,b in j['pairs']]
    backup=contents(j['before'])
    changes={}
    for old,new in pairs:
        require(safe(old).is_file() and (old==new or not safe(new).exists()),"Installation modifiée depuis la sauvegarde")
        changes[old]=None
        changes[new]=backup[new]
    redirects(pairs,changes)
    return transaction(changes,pairs)
def apply(items):
    require(items,"Aucune mise à jour sélectionnée")
    changes={};pairs=[];files={}
    STORE.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=STORE) as folder:
        for k,item in items.items():
            v,name,url,alg,digest=item
            require(re.fullmatch(r'[a-zA-Z0-9_.+ -]+',name) and name.startswith(COMP[k][3]) and name.endswith(ext(k)),"Nom de fichier inattendu")
            require(Version(v)>Version(version(k,path_for(k,COMP[k][4][0]))),"Version déjà installée ou antérieure")
            raw=fetch(url,96*1024**2,30)
            require(alg in ('sha256','sha512') and hashlib.new(alg,raw).hexdigest()==digest,"Empreinte invalide : "+COMP[k][0])
            for mode in COMP[k][4]:
                old=path_for(k,mode)
                new=old.with_name(name)
                require(not new.exists() or old==new,"Fichier déjà présent")
                temp=Path(folder)/mode/name
                temp.parent.mkdir(exist_ok=True)
                prepare(k,item,mode,raw,temp)
                files[k,mode]=temp
                a,b=str(old.relative_to(ROOT)),str(new.relative_to(ROOT))
                pairs.append((a,b));changes[a]=None;changes[b]=temp.read_bytes()
        validate(files)
        redirects(pairs,changes)
        return transaction(changes,pairs)
