from pathlib import Path
import base64,sys,struct,zlib,marshal,hashlib,importlib.abc,importlib.util,os,json,types,dis
base=Path(__file__).resolve().parent
codec=base/'Codec';codec.mkdir(exist_ok=True)
p=Path.home()/'Downloads'/'Palworld-Save-Editor_Windows_1.1.9_d218fd0.exe'
if not p.is_file():
 import tkinter as tk
 from tkinter.filedialog import askopenfilename
 win=tk.Tk();win.withdraw();choice=askopenfilename(title='Locate the official Palworld Save Editor 1.1.9 download',filetypes=[('Windows executable','*.exe')]);win.destroy()
 if not choice:raise SystemExit('No dependency selected.')
 p=Path(choice)
b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='061366c6057d9c095eaf36521078ef67ea4886540be588dd572d58aee47e3005'
i=b.rfind(b'MEI\014\013\012\013\016');magic,n,t,l,py,lib=struct.unpack_from('!8sIIII64s',b,i);start=i+88-n;off=start+t
assets={}; portraits={}
while off<start+t+l:
 m,pos,size,plain,flag,k=struct.unpack_from('!IIIIBc',b,off);name=b[off+18:off+m].rstrip(b'\0').decode();off+=m
 if name.lower().startswith('assets\\icons\\pals\\') and name.lower().endswith('.png'):
  portraits[Path(name).stem.casefold()]=(pos,size,plain,flag);continue
 if name not in ('PYZ.pyz','ooz.pyd',r'assets\data\pal_passives.json',r'assets\data\pal_attacks.json',r'assets\data\pal_data.json',r'assets\data\pal_exp_table.json'):continue
 data=b[start+pos:start+pos+size];assets[name]=zlib.decompress(data) if flag else data
 assert len(assets[name])==plain
f=codec/'ooz.pyd'
if not f.exists():f.write_bytes(assets['ooz.pyd'])
assert f.read_bytes()==assets['ooz.pyd']
a=assets['PYZ.pyz'];md=dict(marshal.loads(a[struct.unpack_from('!I',a,8)[0]:]))
def code(name):
 typ,pos,size=md[name]
 return marshal.loads(zlib.decompress(a[pos:pos+size]))
class Reader(importlib.abc.MetaPathFinder,importlib.abc.Loader):
 def find_spec(self,fullname,path=None,target=None):
  if fullname in md and (fullname=='palworld_save_tools' or fullname.startswith('palworld_save_tools.')):
   return importlib.util.spec_from_loader(fullname,self,is_package=md[fullname][0]==1)
 def create_module(self,spec):return None
 def exec_module(self,module):exec(code(module.__name__),module.__dict__)
sys.path.insert(0,str(codec));sys.meta_path.insert(0,Reader())
from palworld_save_tools.palsav import decompress_sav_to_gvas,compress_gvas_to_sav
from palworld_save_tools.gvas import GvasFile
import contextlib,io,copy
def quiet(fn,*args):
 with contextlib.redirect_stdout(io.StringIO()):return fn(*args)

import re,datetime,tempfile,subprocess
root_folder=Path(os.environ['LOCALAPPDATA'])/'Pal/Saved/SaveGames'
species=json.loads(assets[r'assets\data\pal_data.json'])
palnames={k:x.get('I18n',{}).get('en',k) for k,x in species.items()}
passives=json.loads(assets[r'assets\data\pal_passives.json'])
attacks=json.loads(assets[r'assets\data\pal_attacks.json'])
palxp={int(k):v['PalTotalEXP'] for k,v in json.loads(assets[r'assets\data\pal_exp_table.json']).items()}
def state(p):
 raw,fmt=quiet(decompress_sav_to_gvas,p.read_bytes())
 return raw,fmt,GvasFile.read(raw)
def portrait(code):
 def entry(code): return portraits.get(code.casefold())
 row=entry(code)
 if not row and code.startswith('BOSS_'):
  child=species.get(code,{}); primary=species.get(code[5:],{})
  if primary and child.get('Elements')==primary.get('Elements') and palnames.get(code)==palnames.get(code[5:]):
   row=entry(code[5:])
 if not row:return None
 pos,size,plain,flag=row
 raw=b[start+pos:start+pos+size];raw=zlib.decompress(raw) if flag else raw
 if len(raw)!=plain:raise ValueError('Corrupt portrait data')
 return raw
def friendly(catalog,k):
 d=catalog.get(k,{}).get('I18n',{}).get('en',{})
 return (d.get('Name') or k.split('::')[-1].replace('_',' '),d.get('Description','')) if isinstance(d,dict) else (d or k,'')
def arr(a,k):
 return a.get(k,{}).get('value',{}).get('values',[])
def metadata(w):
 try:
  o=GvasFile.read(quiet(decompress_sav_to_gvas,(w/'LevelMeta.sav').read_bytes())[0]).properties['SaveData']['value']
  return [str(o.get(k,{}).get('value','')) for k in ('WorldName','HostPlayerName','HostPlayerLevel')]
 except Exception:return ['', '', '']
def worlds():
 result={}
 for p in sorted(root_folder.glob('*/*')):
  if not re.fullmatch(r'[0-9A-Fa-f]{32}',p.name) or not (p/'Level.sav').is_file() or not (p/'Players').is_dir():continue
  name,host,level=metadata(p)
  result[f'{name or "Unnamed island"}  [{p.name[-8:]}]']=p
 return result
from palworld_save_tools.paltypes import PALWORLD_TYPE_HINTS,PALWORLD_CUSTOM_PROPERTIES
CHAR_CODECS={k:v for k,v in PALWORLD_CUSTOM_PROPERTIES.items() if 'CharacterSaveParameterMap' in k}
num=lambda a,k,d=0: a.get(k,{}).get('value',d)
def scalar(a,k,d=0):
 x=num(a,k,d)
 return x.get('value',d) if isinstance(x,dict) else x
guid=lambda x:str(x).replace('-','').lower()
def world_data(f):
 raw,fmt=quiet(decompress_sav_to_gvas,f.read_bytes())
 o=quiet(GvasFile.read,raw,PALWORLD_TYPE_HINTS,CHAR_CODECS)
 nodes={}
 for r in o.properties['worldSaveData']['value']['CharacterSaveParameterMap']['value']:
  v=r['value']['RawData']['value']
  a=(v.get('object') or {}).get('SaveParameter',{}).get('value',{}) if isinstance(v,dict) else {}
  if not a:continue
  key=r['key'];ik=guid(key['InstanceId']['value'])
  if ik not in nodes:nodes[ik]=(guid(key['PlayerUId']['value']),a)
 return raw,fmt,o,nodes
def dps_data(path):
 raw,fmt=quiet(decompress_sav_to_gvas,path.read_bytes())
 obj=quiet(GvasFile.read,raw)
 nodes={}
 for row in obj.properties['SaveParameterArray']['value']['values']:
  a=row['SaveParameter']['value'];k=row['InstanceId']['value']
  if num(a,'CharacterID','None') in ('','None'):continue
  ik=guid(k['InstanceId']['value'])
  if ik in nodes:raise ValueError('Ambiguous dimensional Pal ID.')
  nodes[ik]=(guid(num(a,'OwnerPlayerUId','')),a)
 return raw,fmt,obj,nodes
profiles={}
def chars(w):
 host=metadata(w)[1]; f=w/'Level.sav'
 world=world_data(f)[3]
 users={key:a for key,a in world.values() if num(a,'IsPlayer',False)}
 result={}
 for f in sorted((w/'Players').glob('*.sav')):
  if not re.fullmatch(r'[0-9A-Fa-f]{32}',f.stem):continue
  uid=f.stem.lower();_raw,_fmt,o,*_=state(f)
  uid=guid(o.properties['SaveData']['value']['PlayerUId']['value'])
  a=users.get(uid,{})
  player=num(a,'NickName','') or (host if uid=='0'*31+'1' else '') or f'Unnamed player [{uid[-8:]}]'
  owned={k:('world',v) for k,(_,v) in world.items() if guid(num(v,'OwnerPlayerUId',''))==uid and num(v,'CharacterID','None') not in ('','None') and not num(v,'IsPlayer',False)}
  ds=f.with_name(f.stem+'_dps.sav'); suffix=''
  if ds.is_file():
   try:
    for k,(owner,v) in dps_data(ds)[3].items():
     if owner==uid or not owner.strip('0'):owned.setdefault(k,('dps',v))
   except Exception:suffix=' (dimensional storage not counted)'
  profiles[f]=(uid,owned)
  lv=scalar(a,'Level',None)
  result[f'{player}  |  Lv {lv if lv is not None else "?"}  |  {len(owned)} Pals{suffix}']=f
 return result
BYTE_FIELDS={'Level','Rank','Talent_HP','Talent_Shot','Talent_Defense','Rank_HP','Rank_Attack','Rank_Defence','Rank_CraftSpeed'}
PAL_FIELDS=(
 ('Rank','Stars',0,4),('Level','Level',1,max(palxp)),('Exp','Total XP',0,2**63-1),
 ('Talent_HP','HP talent',0,100),('Talent_Shot','Attack talent',0,100),('Talent_Defense','Defense talent',0,100),
 ('Rank_HP','HP Soul rank',0,20),('Rank_Attack','Attack Soul rank',0,20),('Rank_Defence','Defense Soul rank',0,20),
 ('Rank_CraftSpeed','Work Speed Soul rank',0,20),('FullStomach','Satiety',0,1000),('Hp','Current HP',0,100000000))
def pal_value(a,k):
 if k=='Rank':return max(0,int(scalar(a,k,1))-1)
 if k=='Hp':return num(num(a,k,{}),'Value',0)/1000
 return scalar(a,k,1 if k=='Level' else 0)
def patch_pal(path,uid,ik,place,edits):
 raw,fmt,obj,nodes=(world_data(path) if place=='world' else dps_data(path))
 cp=CHAR_CODECS if place=='world' else {}
 if (copy.deepcopy(obj).write(cp) if cp else obj.write(cp))!=raw:raise ValueError('World format did not round-trip exactly; editing is blocked.')
 owner,a=nodes[ik]
 assert (guid(num(a,'OwnerPlayerUId',''))==uid or (place=='dps' and (owner==uid or not owner.strip('0')))) and not num(a,'IsPlayer',False)
 bounds={k:(lo,hi) for k,label,lo,hi in PAL_FIELDS}
 for k,v in edits.items():
  if k=='PassiveSkillList':
   if not isinstance(v,list) or len(v)>4 or len(set(v))!=len(v) or any(x not in passives and x not in arr(a,k) for x in v):raise ValueError('Choose up to four different passive skills.')
   continue
  if k=='EquipWaza':
   if not isinstance(v,list) or len(v)>3 or len(set(v))!=len(v) or any(x not in arr(a,'MasteredWaza') and x not in arr(a,k) for x in v):raise ValueError('Choose up to three different moves the Pal already knows.')
   continue
  if k not in bounds or not bounds[k][0]<=v<=bounds[k][1]:raise ValueError('Invalid value for '+k)
 if 'Level' in edits and 'Exp' not in edits:edits=dict(edits,Exp=palxp[int(edits['Level'])])
 if 'Exp' in edits:
  lv=int(edits.get('Level',pal_value(a,'Level')))
  if lv not in palxp or not palxp[lv]<=edits['Exp'] or (lv<max(palxp) and edits['Exp']>=palxp[lv+1]):
   raise ValueError('XP must match the selected level. Clear XP or leave it unchanged to use the new level’s starting XP.')
 orig={k:copy.deepcopy(a[k]) for k in edits if k in a}; expected={}
 for k,v in edits.items():
  if k in ('PassiveSkillList','EquipWaza'):
   typ='NameProperty' if k=='PassiveSkillList' else 'EnumProperty'
   if k not in a:a[k]=dict(array_type=typ,id=None,value=dict(values=[]),type='ArrayProperty')
   if a[k].get('type')!='ArrayProperty' or a[k].get('array_type')!=typ:raise ValueError('Unsupported array format for '+k)
   a[k]['value']['values']=list(v);expected[k]=list(v)
   continue
  if k=='Rank':v+=1
  if k=='Hp':
   if k not in a:raise ValueError('Current HP is absent from this Pal record.')
   old=num(a,k,{})['Value'];old['value']=round(v*1000);expected[k]=v
  elif k in BYTE_FIELDS:
   if k not in a:a[k]=dict(id=None,value=dict(type='None',value=0),type='ByteProperty')
   if a[k]['type']!='ByteProperty':raise ValueError(f'Unsupported format for {k}.')
   a[k]['value']['value']=int(v);expected[k]=v-1 if k=='Rank' else v
  else:
   typ='FloatProperty' if k=='FullStomach' else 'Int64Property'
   if k not in a:a[k]=dict(id=None,value=0,type=typ)
   if a[k]['type']!=typ:raise ValueError(f'Unsupported format for {k}.')
   a[k]['value']=v;expected[k]=v
 after=obj.write(cp)
 data=quiet(compress_gvas_to_sav,after,fmt)
 check,current_fmt=quiet(decompress_sav_to_gvas,data)
 assert check==after and current_fmt==fmt
 checkobj=quiet(GvasFile.read,check,PALWORLD_TYPE_HINTS if cp else {},cp)
 if cp:
  rawrows=checkobj.properties['worldSaveData']['value']['CharacterSaveParameterMap']['value']
  param=next(q['value']['RawData']['value']['object']['SaveParameter']['value'] for q in rawrows if guid(q['key']['InstanceId']['value'])==ik)
 else:
  rawrows=checkobj.properties['SaveParameterArray']['value']['values']
  param=next(q['SaveParameter']['value'] for q in rawrows if guid(q['InstanceId']['value']['InstanceId']['value'])==ik)
 for k,v in expected.items():
  if isinstance(v,list):
   assert arr(param,k)==v
  else:
   assert abs(pal_value(param,k)-v)<.001
  if k in orig:param[k]=orig[k]
  else:del param[k]
 assert checkobj.write(cp)==raw,'Edit touched data outside the selected Pal stats.'
 return data
def guard_running():
 q=subprocess.run([str(Path(os.environ['WINDIR'])/'System32/tasklist.exe'),'/FO','CSV','/NH'],capture_output=True,text=True,check=True,creationflags=0x08000000)
 if any(re.match(r'"(?:palworld(?:-win64|-wingdk|-windows)?(?:-shipping)?|palserver[^"]*)\.exe"',line,re.I) for line in q.stdout.splitlines()):raise ValueError('Close Palworld or its server before applying a change.')
def sha(b):return hashlib.sha256(b).hexdigest()
SNAPSHOT_MANIFEST='Pal Editor Backup.json'
def save_files(w):
 paths=list(w.glob('*.sav'))+list((w/'Players').glob('*.sav'))
 if not (w/'Level.sav').is_file() or not (w/'Players').is_dir() or not paths or any(not f.is_file() or f.is_symlink() or f.resolve().parent not in (w.resolve(),(w/'Players').resolve()) for f in paths):
  raise ValueError('The island does not have a supported, local save layout.')
 return {f.relative_to(w).as_posix():f for f in paths}
def make_backup(w):
 guard_running()
 files=save_files(w)
 now=datetime.datetime.now().astimezone()
 dest=base/'Backups'/now.strftime('%Y%m%d-%H%M%S-%f')/w.name
 dest.mkdir(parents=True)
 digest={}
 for rel,f in files.items():
  data=f.read_bytes();digest[rel]=sha(data)
  b=dest/rel;b.parent.mkdir(exist_ok=True)
  with b.open('xb') as q:q.write(data);q.flush();os.fsync(q.fileno())
  assert sha(b.read_bytes())==digest[rel]
 assert all(sha(f.read_bytes())==digest[rel] for rel,f in files.items()),'Save changed while making backup.'
 (dest/SNAPSHOT_MANIFEST).write_text(json.dumps(dict(world_id=w.name,created=now.isoformat(),files=digest),indent=2),encoding='utf-8')
 return dest,digest
def stage_bytes(path,data):
 with tempfile.NamedTemporaryFile(prefix='.pal-editor-',suffix='.tmp',dir=path.parent,delete=False) as f:
  temp=Path(f.name);f.write(data);f.flush();os.fsync(f.fileno())
 assert temp.read_bytes()==data
 return temp
def apply(path,result,expected):
 guard_running()
 assert (path.parent.name=='Players' or path.name=='Level.sav') and path.is_file() and not path.is_symlink()
 assert sha(path.read_bytes())==expected,'Save changed after loading. Refresh it and preview again.'
 w=path.parent.parent if path.parent.name=='Players' else path.parent; rel=path.relative_to(w).as_posix()
 snap,checks=make_backup(w)
 assert checks[rel]==expected
 temp=stage_bytes(path,result)
 try:
  guard_running()
  assert all(sha((w/n).read_bytes())==x for n,x in checks.items())
  os.replace(temp,path)
  try:
   assert path.read_bytes()==result and all(sha((w/n).read_bytes())==x for n,x in checks.items() if n!=rel)
  except Exception:
   original=(snap/rel).read_bytes()
   if sha(original)==expected and path.read_bytes()==result:
    guard_running()
    os.replace(stage_bytes(path,original),path)
    assert sha(path.read_bytes())==expected
   raise
 finally:
  if temp.exists():temp.unlink()
 return snap
def inspect_backup(w,snap):
 files=save_files(w)
 other=save_files(snap)
 doc=json.loads((snap/SNAPSHOT_MANIFEST).read_text(encoding='utf-8'))
 checks=doc.get('files',{})
 if snap.name!=w.name or doc.get('world_id')!=w.name:
  raise ValueError('That backup belongs to a different island.')
 if set(files)!=set(checks) or set(files)!=set(other):
  raise ValueError('This backup has a different set of save files. No files changed.')
 if not all(re.fullmatch(r'[0-9a-f]{64}',v) and sha(other[k].read_bytes())==v for k,v in checks.items()):
  raise ValueError('Backup verification failed. No files changed.')
 return doc
def restore_backup(w,snap,expected_doc):
 guard_running()
 doc=inspect_backup(w,snap)
 if doc!=expected_doc:raise ValueError('Backup changed after preview.')
 undo,before=make_backup(w);staged={};changed=[]
 try:
  for rel,digest in doc['files'].items():
   data=(snap/rel).read_bytes()
   assert sha(data)==digest
   staged[rel]=stage_bytes(w/rel,data)
  guard_running()
  assert all(sha((w/k).read_bytes())==v for k,v in before.items()),'Current save changed before restore.'
  for rel,tmp in staged.items():
   os.replace(tmp,w/rel);changed.append(rel)
  assert all(sha((w/k).read_bytes())==v for k,v in doc['files'].items())
 except Exception:
  for rel in reversed(changed):
   rollback=(undo/rel).read_bytes();assert sha(rollback)==before[rel]
   os.replace(stage_bytes(w/rel,rollback),w/rel)
  raise
 finally:
  for tmp in staged.values():
   if tmp.exists():tmp.unlink()
 return undo

import uuid
from palworld_save_tools import paltypes
from palworld_save_tools.gvas import GvasFile
cp={k:v for k,v in paltypes.PALWORLD_CUSTOM_PROPERTIES.items() if any(n in k for n in ('CharacterSaveParameterMap','ItemContainerSaveData','CharacterContainerSaveData','DynamicItemSaveData','GroupSaveDataMap'))}
decompress=decompress_sav_to_gvas;compress=compress_gvas_to_sav;uidstr=guid;value=num
ZERO='0'*32
def transfer_read(path,world=False):
 raw,fmt=quiet(decompress,path.read_bytes())
 g=quiet(GvasFile.read,raw,paltypes.PALWORLD_TYPE_HINTS if world else {},cp if world else {})
 if (copy.deepcopy(g).write(cp) if world else g.write())!=raw:raise ValueError('Unsupported world or player structure: '+path.name)
 return raw,fmt,g
def pack(doc,fmt,world=False):
 return pack_bytes(doc.write(cp if world else {}),fmt)
def pack_bytes(raw,fmt):
 b=quiet(compress,raw,fmt)
 if quiet(decompress,b)!=(raw,fmt):raise ValueError('Output compression verification failed.')
 return b
def sv(o):return o.properties['SaveData']['value']
def world(o):return o.properties['worldSaveData']['value']
def guid_slot(v):return uidstr(v['value']['ID']['value'])
def row_id(r):return guid_slot({'value':r['key']})
def instance(x):return uidstr(x['key']['InstanceId']['value'])
def an(r):return r['value']['RawData']['value']
def pstats(r):return ((an(r).get('object') or {}).get('SaveParameter') or {}).get('value') or {}
def rx(x):return x['value']['values']
def quest_fields(player):
 return [k for k in player if 'QuestArray' in k]
def maprows(w,k):return w[k]['value']
def mapindex(w,k,fn):return {fn(r):r for r in maprows(w,k)}
def templ_name(f):return value(sv(transfer_read(f)[2]),'WorldName','')
def keys_of_group(w,uid):
 found=[]
 for x in maprows(w,'GroupSaveDataMap'):
  d=an(x)
  if any(uidstr(p['player_uid'])==uid for p in d.get('players') or []):found.append(d)
 if len(found)!=1:raise ValueError('Could not identify exactly one guild for the player.')
 return found[0]
def item_keys(q):
 return {k:guid_slot(v) for k,v in q['InventoryInfo']['value'].items() if v.get('struct_type')=='PalContainerId'}
def pal_keys(q):return {k:guid_slot(q[k]) for k in ('OtomoCharacterContainerId','PalStorageContainerId')}
def dynamic_key(z):
 item=z['RawData']['value']['id']
 return (uidstr(item['created_world_id']),uidstr(item['local_id_in_created_world']),item['static_id'])
def own_rows(w,uid):
 return {instance(r):r for r in maprows(w,'CharacterSaveParameterMap') if uidstr(value(pstats(r),'OwnerPlayerUId',''))==uid and value(pstats(r),'CharacterID','None') not in ('','None')}
def player_row(w,uid):
 r=[r for r in maprows(w,'CharacterSaveParameterMap') if uidstr(r['key']['PlayerUId']['value'])==uid and value(pstats(r),'IsPlayer',False)]
 assert len(r)==1
 return r[0]
