"""Read-only point map for PalDB Paldeck habitats; no game changes or network calls."""
import tkinter as tk
from tkinter import ttk
import collections,math

class SpawnMap:
 def __init__(self,parent,db,code,name,preview=False):
  self.db=db;self.code=code;self.name=name;self.filtered=[];self.selected=None
  self.row=db.get('species',{}).get(code,{});self.points=self.row.get('points',[])
  self.maps=sorted({p[3] for p in self.points}) or ['Palpagos Islands']
  self.w=tk.Toplevel(parent,bg='#09131f')
  if preview:self.w.withdraw()
  self.w.title(name+' | Spawn Map');self.w.geometry('1130x760');self.w.minsize(900,620)
  self.world=tk.StringVar(value=self.maps[0]);self.period=tk.StringVar(value='All');self.caption=tk.StringVar();self.coord=tk.StringVar(value='Select a marker or a coordinate.')
  title=tk.Frame(self.w,bg='#09131f');title.pack(fill='x',padx=18,pady=(13,7))
  tk.Label(title,text='PALDECK  /  LOCATION',bg='#09131f',fg='#68ead4',font=('Segoe UI',9,'bold')).pack(anchor='w')
  tk.Label(title,text=name+' — Spawn map',bg='#09131f',fg='#eff8fc',font=('Segoe UI',22,'bold')).pack(anchor='w')
  bar=ttk.Frame(self.w,padding=6);bar.pack(fill='x',padx=18,pady=(0,7))
  ttk.Label(bar,text='Map').pack(side='left',padx=5)
  mp=ttk.Combobox(bar,state='readonly',values=self.maps,textvariable=self.world,width=21);mp.pack(side='left');mp.bind('<<ComboboxSelected>>',lambda _:self.refresh())
  ttk.Label(bar,text='Time').pack(side='left',padx=(12,4))
  per=ttk.Combobox(bar,state='readonly',values=('All','Day','Night'),textvariable=self.period,width=9);per.pack(side='left');per.bind('<<ComboboxSelected>>',lambda _:self.refresh())
  ttk.Label(bar,text='Zoom: wheel  •  Pan: right-drag',foreground='#9db7ca').pack(side='left',padx=13)
  ttk.Button(bar,text='Fit Points',command=lambda:self.fit(False)).pack(side='right')
  ttk.Button(bar,text='Show Entire Map',command=lambda:self.fit(True)).pack(side='right',padx=4)
  split=ttk.Frame(self.w);split.pack(fill='both',expand=True,padx=18);split.columnconfigure(0,weight=1);split.rowconfigure(0,weight=1)
  self.canvas=tk.Canvas(split,bg='#0d2030',highlightthickness=0);self.canvas.grid(row=0,column=0,sticky='nsew')
  side=ttk.Frame(split,padding=8);side.grid(row=0,column=1,sticky='nsew',padx=(8,0))
  ttk.Label(side,text='COORDINATES',foreground='#68ead4',font=('Segoe UI',10,'bold')).pack(anchor='w')
  ttk.Label(side,textvariable=self.coord,wraplength=250,justify='left').pack(anchor='w',pady=(7,4))
  ttk.Button(side,text='Copy X/Y',command=self.copy).pack(anchor='w',pady=(0,8))
  listing=ttk.Frame(side);listing.pack(fill='both',expand=True)
  self.tree=ttk.Treeview(listing,columns=('x','y','t'),show='headings',height=14,selectmode='browse')
  for col,label,width in [('x','X',61),('y','Y',61),('t','Time',79)]:
   self.tree.heading(col,text=label);self.tree.column(col,width=width,anchor='center',stretch=False)
  ys=ttk.Scrollbar(listing,command=self.tree.yview);self.tree.configure(yscrollcommand=ys.set);ys.pack(side='right',fill='y');self.tree.pack(fill='both',expand=True)
  self.tree.bind('<<TreeviewSelect>>',self.select_row)
  foot=ttk.Frame(self.w,padding=6);foot.pack(fill='x',padx=18,pady=(6,9))
  ttk.Label(foot,textvariable=self.caption,wraplength=970,justify='left').pack(anchor='w')
  self.center=(0,0);self.span=2200;self.last=None; self.visible=[]
  self.canvas.bind('<Configure>',lambda _:self.draw())
  self.canvas.bind('<MouseWheel>',self.zoom)
  self.canvas.bind('<ButtonPress-3>',lambda e:setattr(self,'last',(e.x,e.y)))
  self.canvas.bind('<B3-Motion>',self.pan)
  self.canvas.bind('<Button-1>',self.click)
  self.refresh()
 def refresh(self):
  grouped=collections.defaultdict(set)
  for x,y,t,w in self.points:
   if w==self.world.get() and (self.period.get()=='All' or self.period.get()==t):
    grouped[int(x),int(y)].add(t)
  self.filtered=sorted(grouped.items(),key=lambda q:(-q[0][1],q[0][0]))
  self.selected=None;self.coord.set('Select a marker or a coordinate.')
  self.tree.delete(*self.tree.get_children())
  for i,((x,y),times) in enumerate(self.filtered):
   self.tree.insert('','end',iid=str(i),values=(x,y,self.time(times)))
  if self.filtered:
   self.caption.set(f'{len(self.filtered):,} coordinate points   •   Day = gold   •   Night = blue   •   Both = green\nPalpagos habitat overlay from PalDB. Coordinates are in-game X/Y; markers show documented habitat, not guaranteed current spawns. Other maps and exact installed version are unverified.')
  else:
   self.caption.set('No confirmed Palpagos habitat points for this species and time. This does not prove it is unavailable in the wild. Check the Habitat tab for other documented ways to find it.')
  self.fit(False)
 def time(self,ts):
  return 'Both' if len(ts)>1 else next(iter(ts),'Unknown')
 def fit(self,whole):
  pts=[xy for xy,_ in self.filtered]
  if whole or not pts:pts=[(x,y) for x,y,_ in self.db.get('regions',{}).get(self.world.get(),[])]
  if pts:
   xx,yy=zip(*pts);low,high=min(xx),max(xx);bottom,top=min(yy),max(yy)
   self.center=((low+high)/2,(top+bottom)/2)
   self.span=max(200,max(high-low,(top-bottom)*1.32)*1.20)
  else: self.center=(0,0);self.span=2200
  self.draw()
 def scale(self):
  return max(1,self.canvas.winfo_width()-30)/self.span
 def project(self,x,y):
  c=self.canvas;s=self.scale()
  return c.winfo_width()/2+(x-self.center[0])*s,c.winfo_height()/2-(y-self.center[1])*s
 def unproject(self,x,y):
  c=self.canvas;s=self.scale()
  return self.center[0]+(x-c.winfo_width()/2)/s,self.center[1]-(y-c.winfo_height()/2)/s
 def draw(self):
  c=self.canvas;c.delete('all');w,h=c.winfo_width(),c.winfo_height()
  if w<80 or h<80:return
  lx,ty=self.unproject(0,0);rx,by=self.unproject(w,h)
  step=next((v for v in (10,20,50,100,200,500,1000,2000) if v*self.scale()>62),2000)
  for x in range(math.ceil(lx/step)*step,math.floor(rx/step)*step+1,step):
   px,_=self.project(x,0);c.create_line(px,0,px,h,fill='#214152' if x else '#426379');c.create_text(px+3,h-4,text=str(x),anchor='sw',fill='#8fadc2',font=('Segoe UI',8))
  for y in range(math.ceil(by/step)*step,math.floor(ty/step)*step+1,step):
   _,py=self.project(0,y);c.create_line(0,py,w,py,fill='#214152' if y else '#426379');c.create_text(4,py-2,text=str(y),anchor='sw',fill='#8fadc2',font=('Segoe UI',8))
  used=[]
  for x,y,label in self.db.get('regions',{}).get(self.world.get(),[]):
   px,py=self.project(x,y)
   if not(20<px<w-35 and 32<py<h-30) or any(abs(px-a)<68 and abs(py-b)<25 for a,b in used):continue
   used.append((px,py));c.create_oval(px-2,py-2,px+2,py+2,fill='#7696a8',outline='');c.create_text(px+5,py-4,text=label,fill='#a3bac9',anchor='sw',font=('Segoe UI',8))
  colors={'Day':'#ffd37d','Night':'#89b7ff','Both':'#64ebcb'}
  shown={};self.visible=[]
  for i,((x,y),times) in enumerate(self.filtered):
   px,py=self.project(x,y)
   if not (10<=px<=w-10 and 12<=py<=h-12):continue
   self.visible.append((px,py,i))
   k=(int(px)//5,int(py)//5)
   shown.setdefault(k,(px,py,set()))[2].update(times)
  for px,py,times in shown.values():
   c.create_oval(px-3,py-3,px+3,py+3,fill=colors.get(self.time(times),'#e3f3ff'),outline='#0b2434')
  if self.selected is not None:
   (x,y),ts=self.filtered[self.selected];px,py=self.project(x,y)
   if 8<=px<=w-8 and 10<=py<=h-10:
    c.create_oval(px-8,py-8,px+8,py+8,outline='#fff',width=2)
    c.create_text(px,py-13,text=f'{x}, {y}',anchor='s',fill='#fff',font=('Segoe UI',10,'bold'))
  c.create_text(w-12,11,text='N ↑    Y ↑',anchor='ne',fill='#a3bac9',font=('Segoe UI',9,'bold'))
  c.create_text(w-12,h-5,text='X →',anchor='se',fill='#a3bac9',font=('Segoe UI',8))
 def zoom(self,e):
  target=self.unproject(e.x,e.y);self.span=max(50,min(11000,self.span*(.80 if e.delta>0 else 1.25)))
  moved=self.unproject(e.x,e.y);self.center=(self.center[0]+target[0]-moved[0],self.center[1]+target[1]-moved[1]);self.draw()
 def pan(self,e):
  if not self.last:return
  x,y=self.last;s=self.scale();self.center=(self.center[0]-(e.x-x)/s,self.center[1]+(e.y-y)/s);self.last=(e.x,e.y);self.draw()
 def click(self,e):
  if not self.visible:return
  a,b,i=min(self.visible,key=lambda p:(p[0]-e.x)**2+(p[1]-e.y)**2)
  if (a-e.x)**2+(b-e.y)**2>144:return
  self.tree.selection_set(str(i));self.tree.see(str(i));self.select_row()
 def select_row(self,*_):
  ids=self.tree.selection()
  if not ids:return
  self.selected=int(ids[0]);(x,y),ts=self.filtered[self.selected]
  self.coord.set(f'X: {x:+d}     Y: {y:+d}\n{self.time(ts)}   •   {self.world.get()}')
  px,py=self.project(x,y)
  if not (8<px<self.canvas.winfo_width()-8 and 10<py<self.canvas.winfo_height()-10):self.center=(x,y)
  self.draw()
 def copy(self):
  if self.selected is None:return
  (x,y),_=self.filtered[self.selected];self.w.clipboard_clear();self.w.clipboard_append(f'{x}, {y}')
