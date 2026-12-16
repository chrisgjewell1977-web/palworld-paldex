'''Preview-only Palbox insertion. Caller must separately back up and commit.'''
from copy import deepcopy
from uuid import uuid4
import datetime
import re

def choices(catalog):
    return sorted(k for k,d in catalog.items()
                  if re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',k)
                  and not k.upper().startswith(('BOSS_', 'RAID_', 'TOWER_', 'PREDATOR_', 'NPC_', 'GYM_', 'SUMMON_', 'QUEST_'))
                  and not k.upper().endswith(('_OILRIG','_TOWER'))
                  and k!='PlantSlime_Flower'
                  and re.fullmatch(r'[1-9][0-9]*[A-Za-z]*', str(d.get('SortingKey',{}).get('paldeck','')))
                  and d.get('Stats',{}).get('HP',0)>0
                  and any(lv==1 for lv in d.get('Attacks',{}).values()))

START_IV = 20

def starter_hp(base_hp, hp_iv=START_IV):
    """Level-one, zero-star, unboosted HP in game's milli-HP storage."""
    if type(base_hp) is not int or base_hp <= 0 or type(hp_iv) is not int or not 0 <= hp_iv <= 100:
        raise ValueError('Invalid base HP or HP talent.')
    return (505 + base_hp * (1000 + 3 * hp_iv) // 2000) * 1000

def preview_add(api, player_path, species, catalog, donor_player_path=None):
    '''Return (proposed Level.sav bytes, zero-based slot, new instance UUID). No disk writes.'''
    a=api
    def required(ok, message):
        if not ok: raise ValueError(message)
    required(species in choices(catalog),'This Pal is not in the supported standard species catalog.')
    def open_box(path):
        _,_,player=a['transfer_read'](path)
        pd=a['sv'](player)
        uid=a['uidstr'](a['value'](pd,'PlayerUId'))
        required(uid=='0'*31+'1','Only a native Steam solo host is supported.')
        raw,fmt,obj=a['transfer_read'](path.parent.parent/'Level.sav',True)
        w=a['world'](obj)
        box_id=a['pal_keys'](pd)['PalStorageContainerId']
        box=a['mapindex'](w,'CharacterContainerSaveData',a['row_id'])[box_id]
        required(a['value'](box['value'],'bReferenceSlot') is False,'Reference-only Palboxes are unsupported.')
        return raw,fmt,obj,w,box,uid
    raw,fmt,obj,w,box,uid=open_box(player_path)
    ww=box['value']; cap=a['value'](ww,'SlotNum')
    slots=a['rx'](ww['Slots']); idx=[a['value'](q,'SlotIndex') for q in slots]
    required(type(cap) is int and 0<cap<=10000 and len(idx)==len(set(idx)) 
             and all(type(i) is int and 0<=i<cap for i in idx),'Unknown Palbox capacity or slot layout.')
    occupied=set(idx)
    target=next((i for i in range(cap) if i not in occupied),None)
    required(target is not None,'The Palbox has no free slot.')
    _,_,_,dw,db,duid=open_box(donor_player_path) if donor_player_path else (raw,fmt,obj,w,box,uid)
    ds=a['rx'](db['value']['Slots']); owned=a['own_rows'](dw,duid)
    templates=[]
    for q in ds:
        entry=q['RawData']['value']
        d=owned.get(a['uidstr'](entry['instance_id']))
        if not d:continue
        p=a['pstats'](d)
        must={'CharacterID','Gender','Level','Exp','EquipWaza','Hp','OwnerPlayerUId','OldOwnerPlayerUIds','SlotId',
              'Talent_HP','Talent_Shot','Talent_Defense','OwnedTime'}
        if must<=set(p) and a['value'](p,'CharacterID') in catalog:
            templates.append((d,q))
    required(templates,'No matching native Palbox record template. Catch a standard Pal first or select a separate local donor island.')
    donor,donorslot=min(templates,key=lambda dq:(a['value'](a['pstats'](dq[0]),'CharacterID')!=species,len(a['pstats'](dq[0]))))
    pal=deepcopy(donor); data=a['pstats'](pal)
    keep={'CharacterID','Gender','Level','Exp','EquipWaza','Hp','OwnerPlayerUId','OldOwnerPlayerUIds','SlotId',
          'Talent_HP','Talent_Shot','Talent_Defense','OwnedTime','GotStatusPointList','GotExStatusPointList'}
    for k in list(data):
        if k not in keep:del data[k]
    uid_obj=a['player_row'](w,uid)['key']['PlayerUId']['value']
    typ=type(uid_obj); new=typ.from_str(str(uuid4()))
    group=a['keys_of_group'](w,uid)
    a['an'](pal)['group_id']=group['group_id']
    pal['key']['InstanceId']['value']=new
    pal['key']['PlayerUId']['value']=uid_obj
    data['CharacterID']['value']=species
    data['Level']['value']['value']=1
    data['Exp']['value']=0
    data['Hp']['value']['Value']['value']=starter_hp(catalog[species]['Stats']['HP'])
    data['OwnerPlayerUId']['value']=uid_obj
    data['OldOwnerPlayerUIds']['value']['values']=[uid_obj]
    data['OwnedTime']['value']=int((datetime.datetime.now(datetime.timezone.utc)-datetime.datetime(1,1,1,tzinfo=datetime.timezone.utc)).total_seconds()*10_000_000)
    data['EquipWaza']['value']['values']=[k for k,lv in catalog[species]['Attacks'].items() if lv==1][:3]
    for k in ('Talent_HP','Talent_Shot','Talent_Defense'):
        data[k]['value']['value']=START_IV
    for k in ('GotStatusPointList','GotExStatusPointList'):
        if k in data:
            for stat in a['rx'](data[k]):stat['StatusPoint']['value']=0
    sv=data['SlotId']['value'];sv['ContainerId']['value']['ID']['value']=box['key']['ID']['value'];sv['SlotIndex']['value']=target
    slot=deepcopy(donorslot)
    slot['SlotIndex']['value']=target
    slot['RawData']['value'].update(player_uid=uid_obj,instance_id=new)
    rows=a['maprows'](w,'CharacterSaveParameterMap')
    required(a['uidstr'](new) not in {a['instance'](x) for x in rows},'Duplicate instance ID.')
    slots.append(slot); rows.append(pal)
    result=a['pack'](obj,fmt,True)
    check,_=a['quiet'](a['decompress'],result)
    reopened=a['quiet'](a['GvasFile'].read,check,a['paltypes'].PALWORLD_TYPE_HINTS,a['cp'])
    rw=a['world'](reopened); ri=a['uidstr'](new)
    replacement=a['own_rows'](rw,uid).get(ri)
    required(replacement is not None and a['value'](a['pstats'](replacement),'CharacterID')==species,'Added character did not survive decode.')
    rb=a['mapindex'](rw,'CharacterContainerSaveData',a['row_id'])[a['row_id'](box)]
    rslots=a['rx'](rb['value']['Slots'])
    required(a['uidstr'](rslots[-1]['RawData']['value']['instance_id'])==ri and a['value'](rslots[-1],'SlotIndex')==target,'Palbox binding failed.')
    rslots.pop()
    rrows=a['maprows'](rw,'CharacterSaveParameterMap')
    required(a['instance'](rrows[-1])==ri,'Added instance is not unique at intended location.')
    rrows.pop()
    required(reopened.write(a['cp'])==raw,'Edit changes bytes outside the two intended records.')
    return result,target,ri
