#!/usr/bin/env python3
# Copyright (c) 2026 BalticSeal. All rights reserved.
import curses, os, re, subprocess, pathlib, tempfile, shutil, time, pwd, grp, fcntl
from curses import textpad
import locale, socket
locale.setlocale(locale.LC_ALL, "")
BASE=pathlib.Path('/etc/linux-smb-manager'); FSTAB=pathlib.Path('/etc/fstab'); ROOT=pathlib.Path('/media/nas')
TAG='# linux-smb-manager:'
def run(*args):
    p=subprocess.run(args,capture_output=True,text=True,timeout=25)
    if p.returncode: raise RuntimeError(p.stderr.strip() or 'Befehl fehlgeschlagen')
    return p.stdout

def entries():
    return {l.split(TAG)[1].strip():l for l in FSTAB.read_text().splitlines() if TAG in l and re.fullmatch(r'[A-Za-z0-9_-]+',l.split(TAG)[1].strip())}
def mounts():
    result=[]
    for l in pathlib.Path('/proc/self/mountinfo').read_text().splitlines():
        a,b=l.split(' - ',1); x=a.split(); y=b.split()
        if y[0] in ('cifs','smb3'): result.append((x[4],y[1]))
    return result

def mounted(path): return any(p==str(path) for p,s in mounts())
def save(name,line=None):
    old=FSTAB.read_text(); shutil.copy2(FSTAB,BASE/('fstab-'+str(time.time_ns())+'.bak'))
    lines=[l for l in old.splitlines() if not l.endswith(TAG+name)]
    if line: lines.append(line)
    fd,tmp=tempfile.mkstemp(dir='/etc',prefix='.smb-fstab-')
    with os.fdopen(fd,'w') as f: f.write('\n'.join(lines)+'\n'); f.flush(); os.fsync(f.fileno())
    os.chmod(tmp,FSTAB.stat().st_mode & 0o777); os.replace(tmp,FSTAB)
    run('systemctl','daemon-reload')

def main(s):
    curses.curs_set(0); curses.start_color(); curses.use_default_colors()
    for i,c in enumerate([curses.COLOR_CYAN,curses.COLOR_GREEN,curses.COLOR_YELLOW,curses.COLOR_RED],1): curses.init_pair(i,c,-1)
    if curses.COLORS >= 256:
        curses.init_pair(3,214,-1)
        curses.init_pair(5,0,214)
    else: curses.init_pair(5,curses.COLOR_BLACK,curses.COLOR_YELLOW)
    menu=['Quelle hinzufügen','Quelle bearbeiten','Quelle entfernen','Verbinden','Trennen','Verbindungen prüfen','Beenden']; idx=0; offset=0
    def put(y,x,t,attr=0):
        h,w=s.getmaxyx()
        if 0<=y<h and x<w-1: s.addnstr(y,x,str(t),w-x-1,attr)
    def ask(label,default='',secret=False):
        s.erase(); put(1,2,label); put(2,2,'ENTER bestätigen · ESC abbrechen'); s.refresh(); val=default
        curses.curs_set(1)
        try:
            while True:
                h,w=s.getmaxyx(); s.move(4,2); s.clrtoeol(); put(4,2,('*'*len(val) if secret else val)[-max(1,w-4):]); s.refresh(); k=s.get_wch()
                if k in ('\n','\r',curses.KEY_ENTER): return val
                if k=='\x1b': raise InterruptedError()
                if k in ('\b','\x7f',curses.KEY_BACKSPACE): val=val[:-1]
                elif isinstance(k,str) and k.isprintable(): val+=k
        finally: curses.curs_set(0)
    def msg(t):
        s.erase(); h,w=s.getmaxyx(); import textwrap
        for i,l in enumerate(textwrap.wrap(str(t),max(10,w-5))[:h-4]): put(i+1,2,l)
        put(h-2,2,'Taste drücken'); s.refresh(); s.timeout(-1); s.getch(); s.timeout(5000)
    def choose():
        names=list(entries()); return ask('Quelle wählen: '+', '.join(names))
    def disconnect(path):
        if mounted(path): run('umount',str(path))
    def configure(name=None):
        old=entries().get(name,'') if name else ''
        if not name: name=ask('Quellenname (Buchstaben, Zahlen, _ und -)')
        if not re.fullmatch(r'[A-Za-z0-9_-]{1,48}',name): raise ValueError('Ungültiger Name')
        if not old and name in entries(): raise ValueError('Name existiert bereits')
        source=old.split()[0] if old else '//NAS/Multimedia'
        source=ask('SMB-Quelle //Server/Freigabe (Leerzeichen erlaubt)',source.replace('\\040',' '))
        if not re.fullmatch(r'//[A-Za-z0-9_.-]+/[^/\\\n\r\t]+',source) or '#' in source: raise ValueError('Ungültige SMB-Quelle')
        user=ask('SMB-Benutzer'); password=ask('SMB-Passwort',secret=True); domain=ask('SMB-Domäne (optional)')
        uid=pwd.getpwnam(ask('Lokaler Linux-Benutzer','root')).pw_uid; gid=grp.getgrnam(ask('Lokale Linux-Gruppe','root')).gr_gid
        mode=ask('Schreibschutz? (j/n)','j'); auto=ask('Beim Systemstart verbinden? (j/n)','j')
        if mode not in ('j','n') or auto not in ('j','n'): raise ValueError('Bitte j oder n eingeben')
        path=ROOT/name; cred=BASE/(name+'.credentials'); previous=cred.read_bytes() if cred.exists() else None
        if path.is_symlink(): raise ValueError('Mountpoint ist ein Symlink')
        if not old and (mounted(path) or any(l.split()[1:2]==[str(path)] for l in FSTAB.read_text().splitlines())): raise ValueError('Mountpoint bereits belegt')
        path.mkdir(parents=True,exist_ok=True)
        if old: disconnect(path)
        if any(path.iterdir()): raise ValueError('Mountpoint ist nicht leer')
        fd=os.open(cred,os.O_WRONLY|os.O_CREAT|os.O_TRUNC|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'w') as f: f.write(f'username={user}\npassword={password}\n'+(f'domain={domain}\n' if domain else ''))
        opts=f'credentials={cred},vers=3.0,uid={uid},gid={gid},file_mode=0640,dir_mode=0750,_netdev,nofail,nosuid,nodev,noexec,'+('ro' if mode=='j' else 'rw,file_mode=0660,dir_mode=0770')+('' if auto=='j' else ',noauto')
        line=source.replace(' ','\\040')+' '+str(path)+' cifs '+opts+' 0 0 '+TAG+name
        try:
            save(name,line); run('mount',str(path))
        except Exception:
            if not mounted(path):
                save(name,old or None)
                if previous is None: cred.unlink(missing_ok=True)
                else: cred.write_bytes(previous)
            raise
        msg('Quelle verbunden: '+str(path))
    s.keypad(True); s.timeout(5000)
    while True:
        s.erase(); h,w=s.getmaxyx()
        cyan=curses.color_pair(1)|curses.A_BOLD
        orange=curses.color_pair(3)|curses.A_BOLD
        def frame(y,x,hh,ww,title,attr):
            put(y,x,'┌'+'─'*(ww-2)+'┐',attr)
            for yy in range(y+1,y+hh-1):
                put(yy,x,'│',attr); put(yy,x+ww-1,'│',attr)
            put(y+hh-1,x,'└'+'─'*(ww-2)+'┘',attr)
            put(y,x+2,' '+title[:ww-6]+' ',attr)
        if h<19 or w<45:
            put(2,2,'Terminal vergrößern (mind. 45 x 19)')
        else:
            rows=mounts(); managed=entries(); active=len(rows)
            connected={p for p,src in rows}
            rows += [(str(ROOT/n),'GETRENNT') for n in managed if str(ROOT/n) not in connected]
            if w>=100 and h>=26:
                left=34; right=w-left-3; bottom=h-7
                frame(0,0,5,w-1,'BalticSeal',cyan)
                put(1,3,'LINUX SMB MANAGER  |  v1.1.0 Beta',cyan)
                put(2,3,'SMB-Freigaben verbinden · verwalten · dauerhaft einbinden')
                put(3,3,'Host: '+socket.gethostname()+'  |  '+time.strftime('%d.%m.%Y %H:%M:%S'))
                frame(5,0,bottom-5,left,'Hauptmenü',orange)
                for i,t in enumerate(menu):
                    put(7+i,2,(' '+str(i+1)+'. '+t).ljust(left-4),curses.color_pair(5)|curses.A_BOLD if i==idx else 0)
                frame(5,left+1,bottom-5,right,'Aktuell verbundene SMB-Laufwerke',orange)
                col=(right-17)//2
                put(7,left+3,'Mountpoint'.ljust(col)+'Freigabe'.ljust(col)+'Status',cyan)
                count=max(1,bottom-10); offset=min(offset,max(0,len(rows)-count))
                for i,(path,src) in enumerate(rows[offset:offset+count]):
                    put(9+i,left+3,path[:col-1].ljust(col)+('—' if src=='GETRENNT' else src[:col-1]).ljust(col)+('Getrennt' if src=='GETRENNT' else 'Verbunden'),curses.color_pair(4 if src=='GETRENNT' else 2))
                if not rows: put(9,left+3,'Keine SMB-Laufwerke')
                frame(bottom,0,5,w-1,'Systeminformationen',cyan)
                put(bottom+1,3,f'Verbunden: {active}  |  Verwaltete Quellen: {len(managed)}  |  Zugriff: Root')
                put(bottom+2,3,'Aktualisierung: '+time.strftime('%H:%M:%S')+'  |  Intervall: 5 Sekunden')
            else:
                put(0,2,'LINUX SMB MANAGER | BalticSeal | v1.1.0 Beta',cyan)
                for i,t in enumerate(menu): put(i+2,2,('> ' if i==idx else '  ')+t,curses.color_pair(5) if i==idx else 0)
                count=max(1,h-13); offset=min(offset,max(0,len(rows)-count))
                put(10,2,f'SMB-LAUFWERKE ({active} verbunden)',orange)
                for i,(path,src) in enumerate(rows[offset:offset+count]): put(11+i,2,path+'  '+src,curses.color_pair(4 if src=='GETRENNT' else 2))
                if not rows: put(11,2,'Keine SMB-Laufwerke')
            put(h-1,1,'↑↓ Menü | Enter | PgUp/PgDn Laufwerke | F5 | ESC',cyan)
        s.refresh(); k=s.getch()
        if k==27: break
        if k==curses.KEY_UP: idx=(idx-1)%len(menu)
        elif k==curses.KEY_DOWN: idx=(idx+1)%len(menu)
        elif k==curses.KEY_NPAGE: offset+=1
        elif k==curses.KEY_PPAGE: offset=max(0,offset-1)
        elif k in (10,13,curses.KEY_ENTER):
            s.timeout(-1)
            try:
                if idx==6: break
                if idx==0: configure()
                elif idx==5: msg('\n'.join(p+' '+src for p,src in mounts()) or 'Keine SMB-Mounts')
                else:
                    n=choose()
                    if n not in entries(): raise ValueError('Unbekannte Quelle')
                    p=ROOT/n
                    if idx==1: configure(n)
                    elif idx==2:
                        if ask('Quelle entfernen? (ja/nein)','nein')=='ja': disconnect(p); save(n); (BASE/(n+'.credentials')).unlink(missing_ok=True); msg('Eintrag entfernt; Mediendaten unverändert.')
                    elif idx==3:
                        if not mounted(p): run('mount',str(p))
                    elif idx==4: disconnect(p)
            except InterruptedError: pass
            except Exception as e: msg(str(e))
            finally: s.timeout(5000)
if __name__=='__main__':
    if os.geteuid()!=0: raise SystemExit('Bitte mit sudo starten.')
    os.umask(0o077); BASE.mkdir(mode=0o700,exist_ok=True); ROOT.mkdir(parents=True,exist_ok=True)
    with open(BASE/'lock','w') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB); curses.wrapper(main)
