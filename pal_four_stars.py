'''Four-star condensation preview using native Pal save fields.'''
from copy import deepcopy

def starter_rank_hp(base_hp, iv, stars):
    return (505 + base_hp * (1000 + 3 * iv) // 2000) * (100 + 5*stars) // 100 * 1000

def preview_four_stars(api, path, uid, pal_id, location, catalog):
    a=api
    if location not in ('world','dps'):
        raise ValueError('Unknown Pal storage type.')
    reader=a['world_data'] if location=='world' else a['dps_data']
    codecs=a['CHAR_CODECS'] if location=='world' else {}
    hints=a['PALWORLD_TYPE_HINTS'] if codecs else {}
    raw,fmt,obj,nodes=reader(path)
    if deepcopy(obj).write(codecs)!=raw:
        raise ValueError('The source save did not round-trip. No changes made.')
    owner,p=nodes[pal_id]
    if (a['guid'](a['num'](p,'OwnerPlayerUId',''))!=uid or a['num'](p,'IsPlayer',False)
        or a['num'](p,'CharacterID','None') in ('','None') or (location=='dps' and owner not in ('0'*32,uid))):
        raise ValueError('The selected Pal is not verified as owned by this player.')
    original=deepcopy(p)
    old=a['pal_value'](p,'Rank')
    if not 0<=old<=4:
        raise ValueError('Unknown condensation rank.')
    if 'Rank' in p and p['Rank'].get('type')!='ByteProperty':
        raise ValueError('Unknown rank storage.')
    if 'RankUpExp' in p and (p['RankUpExp'].get('type')!='UInt16Property' or
                             type(p['RankUpExp'].get('value')) is not int or p['RankUpExp']['value']<0):
        raise ValueError('Unknown condensation progress storage.')
    p.setdefault('Rank',dict(id=None,value=dict(type='None',value=1),type='ByteProperty'))['value']['value']=5
    p.pop('RankUpExp',None)
    mode='Current HP kept as saved'
    # With no additional modifiers, native level-one records prove the exact max HP.
    # Boost only an alive, full-health Pal; injured/fainted records are not healed.
    species=a['num'](p,'CharacterID')
    base=catalog.get(species,{}).get('Stats',{}).get('HP')
    stats=a['num'](p,'Hp',{})
    hp=stats.get('Value',{}).get('value') if isinstance(stats,dict) else None
    if (old!=4 and type(base) is int and base>0 and type(hp) is int and hp>0 and
        a['pal_value'](p,'Level')==1 and not a['arr'](p,'PassiveSkillList') and
        not a['scalar'](p,'Rank_HP') and not a['scalar'](p,'FriendshipPoint') and
        not any(a['num'](p,k) for k in ('FoodWithStatusEffect','FoodRegeneEffectInfo','SkinAppliedCharacterId'))):
        iv=a['pal_value'](p,'Talent_HP')
        if type(iv) is int and 0<=iv<=100 and hp==starter_rank_hp(base,iv,old):
            stats['Value']['value']=starter_rank_hp(base,iv,4)
            mode='Kept at full health using verified level-one scaling'
    expected=deepcopy(p)
    result=a['pack_bytes'](obj.write(codecs),fmt)
    check,fmt2=a['quiet'](a['decompress_sav_to_gvas'],result)
    if fmt2!=fmt: raise ValueError('Save compression type changed.')
    after=a['quiet'](a['GvasFile'].read,check,hints,codecs)
    if location=='world':
        rows=after.properties['worldSaveData']['value']['CharacterSaveParameterMap']['value']
        new=next(r['value']['RawData']['value']['object']['SaveParameter']['value'] for r in rows 
                 if a['guid'](r['key']['InstanceId']['value'])==pal_id)
    else:
        rows=after.properties['SaveParameterArray']['value']['values']
        new=next(r['SaveParameter']['value'] for r in rows
                 if a['guid'](r['InstanceId']['value']['InstanceId']['value'])==pal_id)
    if new!=expected:
        raise ValueError('Four-star record did not survive reopening.')
    new.clear(); new.update(original)
    if after.write(codecs)!=raw:
        raise ValueError('Unexpected bytes changed outside selected Pal.')
    return result,mode
