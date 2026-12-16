import io,sys,json,re
from pathlib import Path
import tkinter as tk
from tkinter import ttk, messagebox as mb, filedialog
from PIL import Image, ImageTk
import pal_backend as B
import pal_add_starter as Add
from pal_four_stars import preview_four_stars
from pal_spawn_map import SpawnMap

BG='#09131f'; PANEL='#142538'; TEXT='#eff8fc'; MUTED='#9db7ca'; ACCENT='#68ead4'; EDGE='#263a4d'
stats = B.PAL_FIELDS
def text_name(spec):
 n=B.palnames.get(spec,spec)
 return n if isinstance(n,str) else n.get('Name',spec)

class Editor:
 def __init__(self,w):
  self.w=w; self.cache={};self.rows={};self.sel=None;self.playerfile=None;self.catalog=False;self.reverse=False;self.sort='name'
  w.title('Palworld Pal Editor 0.3 | Chris Jewell');w.geometry('1240x820');w.minsize(1060,690);w.configure(bg=BG)
  style=ttk.Style(w);style.theme_use('clam')
  style.configure('.',font=('Segoe UI',10),background=PANEL,foreground=TEXT,fieldbackground=BG)
  style.configure('TButton',padding=(9,6),bordercolor=EDGE)
  style.map('TButton',background=[('active','#23435b')],foreground=[('disabled',MUTED)])
  style.configure('Treeview',rowheight=36,background=BG,fieldbackground=BG,borderwidth=0)
  style.configure('Treeview.Heading',background=PANEL,foreground=ACCENT)
  style.map('Treeview',background=[('selected','#215364')],foreground=[('selected','#ffffff')])
  style.map('TCombobox',fieldbackground=[('readonly',PANEL)],foreground=[('readonly',TEXT)],selectbackground=[('readonly',PANEL)],selectforeground=[('readonly',TEXT)])
  style.configure('TNotebook',borderwidth=0);style.configure('TNotebook.Tab',padding=(12,6));style.map('TNotebook.Tab',background=[('selected','#215364')],foreground=[('selected',ACCENT)])
  top=tk.Frame(w,bg=BG);top.pack(fill='x',padx=25,pady=(18,10))
  tk.Label(top,text='PALWORLD  /  SAVE TOOLS',bg=BG,fg=ACCENT,font=('Segoe UI',10,'bold')).pack(anchor='w')
  title=tk.Frame(top,bg=BG);title.pack(fill='x')
  tk.Label(title,text='Pal Editor',bg=BG,fg=TEXT,font=('Segoe UI',27,'bold')).pack(side='left')
  tk.Label(title,text='Chris Jewell\nNavy Veteran',bg=BG,fg=MUTED,justify='right',font=('Segoe UI',10)).pack(side='right')
  controls=ttk.Frame(w,padding=9);controls.pack(fill='x',padx=25,pady=(0,10))
  self.island=tk.StringVar();self.player=tk.StringVar()
  ttk.Label(controls,text='Island').pack(side='left',padx=(2,5))
  self.wpick=ttk.Combobox(controls,textvariable=self.island,state='readonly',width=29);self.wpick.pack(side='left');self.wpick.bind('<<ComboboxSelected>>',self.load_world)
  ttk.Label(controls,text='Character').pack(side='left',padx=(14,5))
  self.ppick=ttk.Combobox(controls,textvariable=self.player,state='readonly',width=39);self.ppick.pack(side='left');self.ppick.bind('<<ComboboxSelected>>',self.load_player)
  ttk.Button(controls,text='Refresh',command=self.load_world).pack(side='left',padx=7)
  ttk.Button(controls,text='Restore Backup',command=self.restore).pack(side='right')
  ttk.Button(controls,text='Back Up Save',command=self.backup).pack(side='right',padx=6)
  split=tk.PanedWindow(w,bg=BG,sashwidth=9,bd=0);split.pack(fill='both',expand=True,padx=25)
  left=ttk.Frame(split,padding=10);right=ttk.Frame(split,padding=11);split.add(left,minsize=470,stretch='always');split.add(right,minsize=510,stretch='always')
  actions=ttk.Frame(left);actions.pack(fill='x',pady=(0,8))
  self.switch=ttk.Button(actions,text='Open Paldeck',command=self.toggle);self.switch.pack(side='right')
  self.add=ttk.Button(actions,text='Add Pal',command=self.add_dialog);self.add.pack(side='right',padx=5)
  self.filter=tk.StringVar(); self.filter.trace_add('write',lambda *_:self.refresh())
  ttk.Label(actions,text='Find').pack(side='left',padx=(0,5));ttk.Entry(actions,textvariable=self.filter,width=25).pack(side='left',fill='x',expand=True)
  self.tree=ttk.Treeview(left,columns=('species','lv','star'),show='tree headings',selectmode='browse')
  for k,l,width in [('#0','PAL',135),('species','SPECIES',145),('lv','LEVEL',57),('star','STARS',63)]:
   self.tree.heading(k,text=l,command=lambda x=k:self.resort(x));self.tree.column(k,width=width,anchor='w' if k in ('#0','species') else 'center')
  sb=ttk.Scrollbar(left,command=self.tree.yview);self.tree.config(yscrollcommand=sb.set);sb.pack(side='right',fill='y');self.tree.pack(fill='both',expand=True)
  self.tree.bind('<<TreeviewSelect>>',self.details)
  hero=tk.Frame(right,bg='#132f43',padx=13,pady=8);hero.pack(fill='x',pady=(0,10))
  self.art=tk.Label(hero,text='No selection',bg=hero['bg'],fg=MUTED,width=16,height=7);self.art.pack(side='left',padx=(0,12))
  head=tk.Frame(hero,bg=hero['bg']);head.pack(side='left',fill='both',expand=True)
  self.heading=tk.Label(head,text='Select a Pal',bg=hero['bg'],fg=TEXT,font=('Segoe UI',20,'bold'),anchor='w',wraplength=300,justify='left');self.heading.pack(anchor='w')
  self.sub=tk.Label(head,bg=hero['bg'],fg=ACCENT,font=('Segoe UI',11,'bold'),anchor='w',wraplength=300,justify='left');self.sub.pack(anchor='w',pady=3)
  self.note=ttk.Notebook(right);self.note.pack(fill='both',expand=True)
  self.pages={}
  for k in ('Overview','Stats','Passives','Active skills','Habitat'):
   f=ttk.Frame(self.note,padding=8);self.note.add(f,text=k);self.pages[k]=f
  buttons=ttk.Frame(right);buttons.pack(fill='x',pady=(8,0))
  self.save=ttk.Button(buttons,text='Preview & Save Changes',command=self.submit);self.save.pack(side='right')
  self.location=ttk.Button(buttons,text='Location',command=self.open_location);self.location.pack(side='left')
  self.star=ttk.Button(buttons,text='Set 4 Stars',command=self.set_four_stars);self.star.pack(side='right',padx=6)
  self.entries={}; self.passvars=[];self.movevars=[]
  self.info=tk.StringVar(value='Choose an island and character to load the roster.')
  tk.Label(w,textvariable=self.info,bg=BG,fg=MUTED,anchor='w',font=('Segoe UI',10)).pack(fill='x',padx=25,pady=7)
  self.worlds=B.worlds();self.wpick['values']=list(self.worlds)
  self.players={}
  self.deck={k:v for k,v in B.species.items() if isinstance(v.get('SortingKey'),dict) and bool(re.fullmatch(r'[1-9][0-9]*[A-Za-z]*',str(v['SortingKey'].get('paldeck','')))) and not k.startswith(('BOSS_','RAID_','PREDATOR_','GYM_','TOWER_'))}
  data=B.base/'Habitat index.json';self.habitat=json.loads(data.read_text(encoding='utf-8')) if data.is_file() else {}
  m=B.base/'Spawn points - Checked.json';self.spawn=json.loads(m.read_text(encoding='utf-8')) if m.is_file() else {}
  k=B.base/'Partner skill index 1.0 - Checked.json'
  self.partners=json.loads(k.read_text(encoding='utf-8'))['species'] if k.is_file() else {}
  if self.worlds:self.island.set(next(iter(self.worlds)));self.load_world()
 def toggle(self):
  self.catalog=not self.catalog;self.switch['text']='Back to roster' if self.catalog else 'Open Paldeck';self.filter.set('');self.refresh()
 def resort(self,k):
  k={'#0':'name'}.get(k,k);self.reverse=(not self.reverse if self.sort==k else False);self.sort=k;self.refresh()
 def load_world(self,*_):
  try:
   if self.island.get() not in self.worlds:return
   old=self.playerfile;self.info.set('Reading saved Pals…');self.w.update_idletasks()
   B.profiles.clear();self.players=B.chars(self.worlds[self.island.get()]);self.ppick['values']=list(self.players)
   self.player.set(next((k for k,v in self.players.items() if v==old),next(iter(self.players),'')));self.load_player()
  except Exception as e:self.playerfile=None;self.info.set('Could not read this island.');mb.showerror('Island not loaded',str(e) or 'Unsupported or damaged save.')
 def load_player(self,*_):
  self.playerfile=self.players.get(self.player.get())
  self.loaded_hash={}
  if self.playerfile:
   world=self.playerfile.parent.parent/'Level.sav'
   dim=self.playerfile.with_name(self.playerfile.stem+'_dps.sav')
   for k,p in [('world',world),('dps',dim)]:
    if p.is_file():self.loaded_hash[k]=B.sha(p.read_bytes())
  self.refresh()
 def make_image(self,spec,size):
  key=(spec,size)
  if key not in self.cache:
   raw=B.portrait(spec)
   if raw:
    image=Image.open(io.BytesIO(raw)).convert('RGBA');image.thumbnail((size,size),Image.Resampling.LANCZOS)
    pad=Image.new('RGBA',(size,size));pad.alpha_composite(image,((size-image.width)//2,(size-image.height)//2));self.cache[key]=ImageTk.PhotoImage(pad)
   else:self.cache[key]=''
  return self.cache[key]
 def refresh(self):
  old=self.tree.selection();self.tree.delete(*self.tree.get_children());self.rows={}
  owned=B.profiles.get(self.playerfile,('',{}))[1]
  iterable=((k,'catalog',{}) for k in self.deck) if self.catalog else ((i,p,a) for i,(p,a) in owned.items())
  query=self.filter.get().casefold()
  for i,place,a in iterable:
   spec=i if place=='catalog' else B.num(a,'CharacterID','')
   species=text_name(spec);nick=B.num(a,'NickName','') or species
   needle=' '.join([nick,species,spec]+[B.friendly(B.passives,x)[0] for x in B.arr(a,'PassiveSkillList')])
   if query not in needle.casefold():continue
   self.rows[i]=(place,a,spec,nick,species,B.pal_value(a,'Level'),B.pal_value(a,'Rank'))
  col={'name':3,'species':4,'lv':5,'star':6}[self.sort]
  for i,(p,a,s,n,sp,lv,st) in sorted(self.rows.items(),key=lambda x:(x[1][col].casefold() if isinstance(x[1][col],str) else x[1][col],x[0]),reverse=self.reverse):
   self.tree.insert('','end',iid=i,text=n,image=self.make_image(s,32),values=(sp if n!=sp else ('Paldeck' if self.catalog else ''),'—' if self.catalog else lv,'—' if self.catalog else f'{st}/4'))
  children=self.tree.get_children()
  if children:self.tree.selection_set(old[0] if old and old[0] in self.rows else children[0])
  self.info.set(f'{len(self.rows):,} {"species" if self.catalog else "Pals"} shown  •  {len(owned):,} owned  •  Original saves are never edited without a verified backup.')
  self.details()
 def line(self,p,k,v):
  f=ttk.Frame(p);f.pack(fill='x',pady=2)
  ttk.Label(f,text=k,width=21,foreground=MUTED).pack(side='left')
  ttk.Label(f,text=str(v),wraplength=330,justify='left').pack(side='left',fill='x',expand=True)
 def textblock(self,p,s):
  ttk.Label(p,text=s,justify='left',wraplength=475).pack(anchor='w',fill='x',pady=5)
 def bodytext(self,p,text):
  x=tk.Text(p,bg=BG,fg=TEXT,relief='flat',wrap='word',padx=9,pady=7,height=7,font=('Segoe UI',10));x.insert('1.0',text);x.configure(state='disabled')
  sb=ttk.Scrollbar(p,command=x.yview);x.configure(yscrollcommand=sb.set);sb.pack(side='right',fill='y');x.pack(fill='both',expand=True)
 def details(self,*_):
  sel=self.tree.selection();self.sel=sel[0] if sel else None
  for f in self.pages.values():
   for x in f.winfo_children():x.destroy()
  self.entries={};self.passvars=[];self.movevars=[]
  if self.sel not in self.rows:
   self.heading['text']='Select a Pal';self.sub['text']='';self.art.config(image='',text='No selection',width=16,height=7)
   for b in (self.save,self.star,self.location):b['state']='disabled'
   return
  place,a,spec,nick,name,lv,star=self.rows[self.sel];record=B.species.get(spec,{})
  img=self.make_image(spec,138)
  self.art.config(image=img,text='' if img else 'Portrait unavailable',width=138 if img else 16,height=138 if img else 7)
  self.heading['text']=nick
  ele=' / '.join(record.get('Elements',())) or 'Unknown element'
  variant='  •  Alpha' if spec.startswith('BOSS_') else ''
  self.sub['text']=ele+variant+('  •  Paldeck' if self.catalog else f'  •  Lv {lv}  •  {star}/4 stars\n'+('★'*star+'☆'*(4-star)))
  ov=self.pages['Overview']
  self.line(ov,'Species',name)
  if place!='catalog':self.line(ov,'Level / stars',f'{lv}   /   {star} of 4')
  if place!='catalog':
   self.line(ov,'Storage','Dimensional storage' if place=='dps' else 'Island roster');self.line(ov,'Gender',str(B.scalar(a,'Gender','Not listed')).split('::')[-1]);self.line(ov,'Lucky','Yes' if B.num(a,'IsRarePal',False) else 'No');self.line(ov,'Friendship points',B.scalar(a,'FriendshipPoint',0))
  suit=record.get('Suitabilities',{})
  suittext=' · '.join(f'{k} {v}' for k,v in suit.items() if v) if isinstance(suit,dict) else ', '.join(map(str,suit))
  if suittext:self.line(ov,'Work suitability',suittext)
  entry=self.habitat.get(spec,{})
  if not entry and spec.startswith('BOSS_') and spec[5:] in self.habitat and text_name(spec)==text_name(spec[5:]) and record.get('Elements')==B.species.get(spec[5:],{}).get('Elements'):
   entry=dict(self.habitat[spec[5:]])
   entry['location']='Standard species reference, with Alpha encounters listed separately when available.\n\n'+entry['location']
  lore=entry.get('description') if isinstance(entry,dict) else None
  partner=self.partners.get(spec)
  if not partner and spec.startswith('BOSS_') and text_name(spec)==text_name(spec[5:]) and record.get('Elements')==B.species.get(spec[5:],{}).get('Elements'):
   partner=self.partners.get(spec[5:])
  if partner:
   self.line(ov,'Partner skill (1.0)',partner['partner_skill'])
   if partner.get('rideable'):
    roles=partner.get('mount_type') or 'Yes'
    self.line(ov,'Rideable',str(roles).replace('_',' ').title())
   else:self.line(ov,'Rideable','No')
   if partner.get('nocturnal') is True:self.line(ov,'Activity','Nocturnal')
  self.bodytext(ov,lore or 'No verified Paldeck description is available for this record.')
  pf=self.pages['Passives'];mf=self.pages['Active skills'];sf=self.pages['Stats']
  self.location['state']='normal'
  self.save['state']='disabled' if self.catalog else 'normal'
  self.star['state']='disabled' if self.catalog or star>=4 else 'normal'
  if self.catalog:
   for k,v in record.get('Stats',{}).items():self.line(sf,k,v)
   self.textblock(pf,'Passives are individual to each Pal. Open a saved Pal to view or edit its slots.')
  else:
   for i,(k,label,lo,hi) in enumerate(stats):
    row,col=divmod(i,2);cell=ttk.Frame(sf,padding=(4,1));cell.grid(row=row,column=col,sticky='ew');sf.columnconfigure(col,weight=1)
    ttk.Label(cell,text=label,foreground=MUTED).pack(anchor='w')
    val=B.pal_value(a,k);v=tk.StringVar(value=str(val));ttk.Entry(cell,textvariable=v,width=16).pack(anchor='w',fill='x');self.entries[k]=(v,val)
   self.choices(pf,B.arr(a,'PassiveSkillList'),B.passives,4,self.passvars,'Passive effects')
  if self.catalog:
   attacks=record.get('Attacks',{})
   self.bodytext(mf,'\n'.join(f'Lv {lv}   {B.friendly(B.attacks,k)[0]}' for k,lv in sorted(attacks.items(),key=lambda it:it[1])) or 'No verified active skill entries.')
  else:
   known=set(B.arr(a,'MasteredWaza')) | set(B.arr(a,'EquipWaza')); self.choices(mf,B.arr(a,'EquipWaza'),{k:B.attacks.get(k,{}) for k in known},3,self.movevars,'Equipped move details')
   ttk.Label(mf,text='Known moves: '+', '.join(sorted(B.friendly(B.attacks,k)[0] for k in known)),wraplength=475,foreground=MUTED).pack(anchor='w')
  h=self.pages['Habitat']
  self.bodytext(h,entry.get('location','No verified island or habitat entry is available for this species.') if isinstance(entry,dict) else 'No verified habitat entry.')
 def open_location(self):
  if self.sel not in self.rows:return
  _,_,spec,_,name,*_=self.rows[self.sel]
  SpawnMap(self.w,self.spawn,spec,name)
 def choices(self,p,initial,catalog,count,target,label):
  keys=set(catalog)|set(initial)
  from collections import Counter
  names={k:B.friendly(catalog,k)[0] for k in keys}; freqs=Counter(names.values())
  labels={(name if freqs[name]==1 else f'{name}  [{k}]'):k for k,name in names.items()}; inv={v:k for k,v in labels.items()}
  self.textblock(p,label)
  views=[]
  def redraw(*_):
   for i,(var,lookup) in enumerate(target):
    code=lookup.get(var.get());desc=B.friendly(catalog,code)[1] if code else ''
    views[i].configure(text=desc or ('No effect description available' if code else 'Empty slot'))
  for i in range(max(count,len(initial))):
   row=ttk.Frame(p);row.pack(fill='x',pady=1)
   ttk.Label(row,text=str(i+1),width=3,foreground=ACCENT).pack(side='left')
   v=tk.StringVar(value=inv.get(initial[i],'') if i<len(initial) else '')
   w=ttk.Combobox(row,textvariable=v,state='readonly',values=('',*sorted(labels)),width=38);w.pack(side='left',fill='x',expand=True)
   target.append((v,labels));view=ttk.Label(p,text='',foreground=MUTED,wraplength=455,justify='left');view.pack(anchor='w',padx=20,pady=(0,4));views.append(view);w.bind('<<ComboboxSelected>>',redraw)
  redraw()
 def set_four_stars(self):
  if self.catalog or not self.sel or not self.playerfile:return
  key=self.sel;place,a,spec,nick,_,lv,stars=self.rows[key]
  if stars>=4:return
  uid=B.profiles[self.playerfile][0]
  path=self.playerfile.parent.parent/'Level.sav' if place=='world' else self.playerfile.with_name(self.playerfile.stem+'_dps.sav')
  try:
   B.guard_running();old=self.loaded_hash[place]
   if B.sha(path.read_bytes())!=old:raise ValueError('Save changed since loading. Refresh first.')
   pending=any(v.get()!=str(was) for v,was in self.entries.values())
   pending=pending or any([m[v.get()] for v,m in vars0 if v.get()]!=B.arr(a,k) for k,vars0 in [('PassiveSkillList',self.passvars),('EquipWaza',self.movevars)])
   if pending:return mb.showwarning('Unsaved fields','Save or discard the edits in the right panel before upgrading stars.')
   data,hp=preview_four_stars(vars(B),path,uid,key,place,B.species)
   if not mb.askyesno('Condense to four stars?',f'{nick}: {stars} → 4 stars.\nLevel {lv} and existing talents, souls, and skills stay unchanged.\n{hp}.\nThe game calculates the remaining rank-based bonuses. A verified backup is made first.'):return
   backup=B.apply(path,data,old);self.load_world()
   if key in self.rows:self.tree.selection_set(key);self.tree.see(key)
   mb.showinfo('Four stars saved',f'{nick} is now 4 stars. Backup:\n{backup}')
  except Exception as e:mb.showerror('Four stars not applied',str(e) or 'Save verification failed.')
 def submit(self):
  if self.catalog or not self.sel or not self.playerfile:return
  key=self.sel;place,a,spec,nick,*_=self.rows[key];uid=B.profiles[self.playerfile][0]
  path=self.playerfile.parent.parent/'Level.sav' if place=='world' else self.playerfile.with_name(self.playerfile.stem+'_dps.sav')
  try:
   B.guard_running()
   edits={}
   for k,(v,old) in self.entries.items():
    new=(float if k in ('Hp','FullStomach') else int)(v.get())
    if k=='Rank' and new==4 and old!=4:raise ValueError('Use Set 4 Stars for the verified four-star upgrade.')
    if new!=old:edits[k]=new
   for k,items in [('PassiveSkillList',self.passvars),('EquipWaza',self.movevars)]:
    cur=[m[v.get()] for v,m in items if v.get()]
    if cur!=B.arr(a,k):edits[k]=cur
   if not edits:return
   if not mb.askyesno('Confirm Pal edits',f'{self.island.get()}\n{self.player.get()}\n\n{nick}: change {len(edits)} field(s)?\nA verified island backup is made before writing.'):return
   old=self.loaded_hash[place]
   if B.sha(path.read_bytes())!=old:raise ValueError('Save changed since it was loaded. Refresh first.')
   out=B.patch_pal(path,uid,key,place,edits)
   backup=B.apply(path,out,old);self.load_world()
   if key in self.rows:self.tree.selection_set(key);self.tree.see(key)
   mb.showinfo('Pal changes saved',f'Verified changes. Backup:\n{backup}')
  except Exception as e:mb.showerror('Pal not updated',str(e) or 'Save verification failed.')
 def backup(self):
  try:
   w=self.worlds[self.island.get()];p,_=B.make_backup(w);mb.showinfo('Island backed up',str(p))
  except Exception as e:mb.showerror('Backup failed',str(e))
 def restore(self):
  try:
   w=self.worlds[self.island.get()];picked=filedialog.askdirectory(title='Choose the specific verified island backup folder',initialdir=B.base/'Backups')
   if not picked:return
   p=Path(picked);doc=B.inspect_backup(w,p)
   if mb.askyesno('Restore island?',f'Restore all save files for {self.island.get()}?\nCurrent progress will be backed up first.'):
    undo=B.restore_backup(w,p,doc);self.load_world();mb.showinfo('Island restored',f'Undo backup:\n{undo}')
  except Exception as e:mb.showerror('Restore did not complete',str(e) or 'Save verification failed.')
 def add_dialog(self):
  if not self.playerfile:return mb.showwarning('Choose a save','Choose an island and character first.')
  target=self.playerfile;world=target.parent.parent/'Level.sav';expected=self.loaded_hash['world']
  candidates={f'{text_name(k)}  [{k}]':k for k in Add.choices(B.species)}
  if not candidates:return
  top=tk.Toplevel(self.w,bg=BG);top.title('Add a Pal');top.geometry('555x430');top.transient(self.w)
  f=ttk.Frame(top,padding=15);f.pack(fill='both',expand=True)
  ttk.Label(f,text='Add to regular Palbox',font=('Segoe UI',16,'bold'),foreground=ACCENT).pack(anchor='w')
  ttk.Label(f,text=self.player.get()+'  |  '+self.island.get(),wraplength=515).pack(anchor='w',pady=5)
  filter=tk.StringVar();ttk.Entry(f,textvariable=filter).pack(fill='x',pady=4)
  wrap=ttk.Frame(f);wrap.pack(expand=True,fill='both')
  box=tk.Listbox(wrap,bg=BG,fg=TEXT,highlightthickness=0,relief='flat',font=('Segoe UI',11),selectmode='browse',exportselection=False)
  bar=ttk.Scrollbar(wrap,command=box.yview);box.configure(yscrollcommand=bar.set);bar.pack(side='right',fill='y');box.pack(fill='both',expand=True)
  owned={B.num(v,'CharacterID','') for _,v in B.profiles[target][1].values()}
  missing=tk.BooleanVar(value=True)
  def refresh(*_):
   q=filter.get().casefold();box.delete(0,'end')
   for label,k in sorted(candidates.items()):
    if q in label.casefold() and (not missing.get() or k not in owned):box.insert('end',label)
  filter.trace_add('write',refresh);refresh()
  ttk.Checkbutton(f,text='Show only species I don’t own',variable=missing,command=refresh).pack(anchor='w',pady=4)
  donors={}
  for name,worldfolder in self.worlds.items():
   donor=worldfolder/'Players'/target.name
   if donor!=target and donor.is_file():donors[name]=donor
  donor_value=tk.StringVar(value='Selected island only')
  if donors:
   ttk.Label(f,text='Optional: use a native Pal template from another island',foreground=MUTED).pack(anchor='w')
   ttk.Combobox(f,textvariable=donor_value,state='readonly',values=('Selected island only',*donors)).pack(fill='x')
  if self.catalog and self.sel in candidates.values():
   filter.set(text_name(self.sel))
  def add():
   if not box.curselection():return
   try:
    B.guard_running()
    if B.sha(world.read_bytes())!=expected:raise ValueError('Save changed after loading. Refresh first.')
    label=box.get(box.curselection()[0]);sp=candidates[label]
    data,slot,ident=Add.preview_add(vars(B),target,sp,B.species,donors.get(donor_value.get()))
    if not mb.askyesno('Add this Pal?',f'Add level 1 {text_name(sp)} to regular Palbox slot {slot+1}?\nA verified island backup is made first.',parent=top):return
    backup=B.apply(world,data,expected);top.destroy()
    self.catalog=False;self.switch['text']='Open Paldeck';self.filter.set('');self.load_world()
    if ident in self.rows:self.tree.selection_set(ident);self.tree.see(ident)
    mb.showinfo('Pal added',f'{text_name(sp)} was added to your save.\nVerified backup: {backup}')
   except Exception as e:mb.showerror('Pal not added',str(e) or 'Save verification failed.',parent=top)
  ttk.Button(f,text='Preview Add Pal',command=add).pack(anchor='e',pady=6)
  box.bind('<Double-Button-1>',lambda _:add())


if __name__=='__main__':
 root=tk.Tk()
 if '--ui-test' in sys.argv:root.withdraw()
 app=Editor(root)
 if '--ui-test' in sys.argv:
  root.update()
  assert app.tree.get_children() and app.sel and app.entries and len(app.players)
  app.toggle();root.update();assert len(app.rows)>200 and not app.entries
  app.filter.set('Lamball');root.update()
  assert app.tree.get_children() and app.make_image('SheepBall',138)
  assert app.partners['SheepBall']['partner_skill']=='Fluffy Shield'
  assert app.partners['Anubis']['partner_skill']=='Guardian of the Desert'
  assert len(app.partners)==298
  assert Add.starter_hp_milli if hasattr(Add,'starter_hp_milli') else bool(Add.choices(B.species))
  m=SpawnMap(root,app.spawn,'SheepBall','Lamball',preview=True)
  assert len(app.spawn['species'])==333
  assert any(xy==(-222,-706) and t=={'Day','Night'} for xy,t in m.filtered)
  m.period.set('Night');m.refresh()
  assert any(xy==(-222,-706) and t=={'Night'} for xy,t in m.filtered)
  m.tree.selection_set('0');m.select_row();assert 'X:' in m.coord.get() and 'Y:' in m.coord.get()
  m.w.destroy()
  unknown=SpawnMap(root,app.spawn,'unknown-diagnostic','Unknown',preview=True)
  assert not unknown.filtered and 'No confirmed' in unknown.caption.get()
  unknown.w.destroy()
  print('Windows UI test passed',len(app.worlds),len(app.deck),len(app.cache),'partner rows',len(app.partners))
  root.destroy()
 else:root.mainloop()
