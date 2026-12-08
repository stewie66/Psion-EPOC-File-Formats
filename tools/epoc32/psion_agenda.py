"""Reference reader for EPOC32 (ER5) Psion Agenda files. Python 3, standard library only.

Usage: python3 psion_agenda.py <agenda file>
Tested on the sample files in Psion's ER5 SDK and on files saved by Agenda on an
emulated Series 7 (ER5) and an emulated Series 5 (ROM 1.01(145)). Not tested on
real hardware.
Limits: no inline style data (style flag), no attendee records, no pending TOC deltas.
Inline formatting (markup flag) is read. Records it cannot decode are listed in
'problems'; entries marked deleted (stored without text) are listed in 'skipped'.
Objects embedded in entry text are read by psion_objects.py.
"""
import struct, sys, datetime as dt

def _tab():
    t=[]
    for i in range(256):
        c=i<<8
        for _ in range(8): c=((c<<1)^0x1021)&0xffff if c&0x8000 else (c<<1)&0xffff
        t.append(c)
    return t
T=_tab()
def crc16(b,c=0):
    for x in b: c=((c<<8)^T[((c>>8)^x)&255])&0xffff
    return c

class R:
    def __init__(s,b): s.b,s.p=b,0
    def raw(s,n):
        if s.p+n>len(s.b): raise ValueError('short read at %d (+%d of %d)'%(s.p,n,len(s.b)))
        v=s.b[s.p:s.p+n]; s.p+=n; return v
    def u8(s): return s.raw(1)[0]
    def u16(s): return struct.unpack('<H',s.raw(2))[0]
    def i16(s): return struct.unpack('<h',s.raw(2))[0]
    def u32(s): return struct.unpack('<I',s.raw(4))[0]
    def card(s):
        a=s.u8()
        if not a&1: return a>>1
        if not a&2: return (a|s.u8()<<8)>>2
        if not a&4: return (a|int.from_bytes(s.raw(3),'little')<<8)>>3
        raise ValueError('bad cardinality')
    def desc(s):
        h=s.card()
        if not h&1: raise ValueError('expected 8-bit descriptor')
        return s.raw(h>>1).decode('cp1252','replace')
    def date(s):
        d=s.u16()
        return None if d==0xFFFF else dt.date(1980,1,1)+dt.timedelta(d)
    def time(s):
        t=s.u16()
        return None if t==0xFFFF else '%02d:%02d'%divmod(t,60)
    def datetime(s): return (s.date(),s.time())
    def end(s): return s.p==len(s.b)

class Store:
    def __init__(s,path):
        raw=open(path,'rb').read()
        u1,u2,u3,u4=struct.unpack_from('<4I',raw)
        if (u1,u2,u3)!=(0x10000050,0x1000006D,0x10000084): raise ValueError('not an Agenda file')
        if u4!=(crc16(raw[1:12:2])<<16|crc16(raw[0:12:2])): raise ValueError('bad UID checksum')
        backup,handle,ref,crc=struct.unpack_from('<IIIH',raw,16)
        if backup&1: toc,s.dirty=backup>>1,True
        else:
            toc,s.dirty=(ref if handle==0 else backup>>1),False
            if crc16(struct.pack('<III',toc<<1 if handle==0 else backup,handle,ref))!=crc: raise ValueError('bad header CRC')
            if handle: raise ValueError('pending TOC delta: not supported')
        d=bytearray(raw[:0x20]); anchors={}; p=0x20
        while p<len(raw):
            d+=raw[p:p+0x4000]; p+=0x4000
            if p+2<=len(raw): anchors[len(d)]=struct.unpack_from('<H',raw,p)[0]
            p+=2
        s.d,s.anchors=bytes(d),anchors
        a=0x20+toc
        s.root,s.free,n=struct.unpack_from('<III',s.d,a-12)
        s.toc=[struct.unpack_from('<BI',s.d,a+5*i) for i in range(n)]
    def stream(s,sid):
        i=sid&0xFFFFFF
        gen,ref=s.toc[i-1]
        if ref&0x80000000: raise KeyError('no stream %#x'%sid)
        a=0x1E+ref; w=struct.unpack_from('<H',s.d,a)[0]; n=w&0x3FFF; a+=2
        if n: return s.d[a:a+n]
        out,whole=b'',False
        while True:
            end=min([x for x in s.anchors if (x>a if whole else x>=a)]+[len(s.d)])
            out+=s.d[a:end]
            if end not in s.anchors: return out
            w=s.anchors[end]
            if w>>14!=3: raise ValueError('bad continuation word')
            if w&0x3FFF: return out+s.d[end:end+(w&0x3FFF)]
            a,whole=end,True           # 0xC000: the whole next frame belongs too

def replication(r):
    return dict(status=r.u8(),deleted=r.u8(),count=r.u8(),changed=r.datetime())

def repeat(r):
    t=r.u8()
    d=dict(type={1:'daily',2:'weekly',3:'monthlyByDates',4:'monthlyByDays',5:'yearlyByDate',6:'yearlyByDay'}[t],
           start=r.date(),end=r.date(),interval=r.u16(),nextOnly=r.u8(),forever=r.u8())
    if t==2: d.update(days=r.u8(),weekStart=r.u8())
    if t==3: d.update(dateMask=r.u32())
    if t==4: d.update(weekMasks=list(r.raw(5)))
    if t==6: d.update(week=r.u8(),weekday=r.u8())
    if r.u8(): d['exceptions']=[r.date() for _ in range(r.card())]
    return d

def inline_markup(r):
    """Formatting stored inline (markup flag non-zero): the same layout as a text
    stream's formatting (OBJECTS.md, "Formatting"), just before the text. Returns the
    paragraphs as (length, character runs as (length, character list))."""
    import psion_objects as po
    c=po.Cursor(bytes(r.b),r.p)
    styled=c.u16()
    if styled not in (0,1): raise ValueError('bad inline markup flag %d'%styled)
    types={}
    for _ in c.count(c.u8(),4):
        number=c.u32(); para=po.para_list(c); style=c.u8() if styled else None
        types[number]=(para,style,po.char_list(c))
    paragraphs=[]
    for _ in c.count(c.u32(),5):
        length,kind=c.u32(),c.u8()
        if kind==0:
            po.para_list(c)
            if styled: c.u8()
            paragraphs.append([length,c.u32()])
        elif kind in types: paragraphs.append([length,0])
        else: raise ValueError('unknown inline paragraph type %d'%kind)
    runs=[]
    for _ in c.count(c.u32(),9):
        kind,length,chars=c.u8(),c.u32(),po.char_list(c)
        if kind!=0: raise ValueError('inline formatting refers to an object')
        runs.append((length,chars))
    r.p=c.p
    out,i=[],0
    for length,n in paragraphs:
        out.append((length,runs[i:i+n])); i+=n
    if i!=len(runs): raise ValueError('inline markup run count mismatch')
    return out

def entry(r):
    t=r.u8()
    if t>3: raise ValueError('bad entry type %d at %d'%(t,r.p-1))
    e=dict(type=('appt','todo','event','anniv')[t],id=r.u32(),attr=r.u16(),uid=r.u32(),repl=replication(r))
    a=e['attr']
    if a&0x0002: e['repeat']=repeat(r)
    if a&0x0080: e['symbol']=chr(r.u16())
    if a&0x0010: e['alarm']=dict(sound=r.desc(),preMinutes=r.u32())
    if e['repl']['deleted']:
        e['tombstone']=True       # a deleted entry has no text section
    elif r.u8():
        if r.u8()!=0: raise ValueError('styled inline text: style data not decoded')
        if r.u8()!=0: e['markup']=inline_markup(r)
        e['text']=r.raw(r.card()).decode('cp1252','replace')
    else: e['textStream']=r.u32()
    if t==0: e.update(start=r.datetime(),end=r.datetime())
    elif t in (2,3):
        e.update(start=r.date(),end=r.date(),displayTime=r.time())
        if t==3: e.update(baseYear=r.i16(),displayAs=r.u8(),hasBaseYear=r.u8())
    else:
        e.update(list=r.u32(),due=r.date())
        if a&0x0001: e['crossedOut']=r.date()
        if e['due'] is not None: e['durationDays']=r.u16()
        e.update(alarmFrom=r.u8(),displayTime=r.time(),priority=r.u8(),displayDueAs=r.u8())
    return e

def extended(r):
    if r.u32()!=0x110000F1: raise ValueError('bad extended marker')
    x=dict(globalId=r.raw(r.u32()),location=r.raw(r.u32()))
    if r.u32(): raise ValueError('attendees not decoded')
    x.update(created=r.date(),reserved=r.u8()); return x

def note(b):
    """Plain text of a note held in its own stream (an embedded store)."""
    r=R(b); r.p=struct.unpack_from('<I',b)[0]
    if r.u32()!=0x1000005C: raise ValueError('unexpected rich text root')
    while True:
        uid=r.u32()
        if uid==0x10000064: return r.raw(r.card()).decode('cp1252','replace')
        if uid not in (0x10000063,0x10000065,0x10000066): raise ValueError('unknown rich text section %#x'%uid)
        r.u32()

def alarm(pre,origin_date,origin_minutes):
    """origin_minutes: appointment start, or 0xFFFF for date-only entries."""
    days,rem=divmod(pre-origin_minutes,1440)
    return origin_date-dt.timedelta(days), '%02d:%02d'%divmod((1440-rem)%1440,60)

# What a damaged or unsupported record can raise while being decoded.
DECODE_ERRORS=(ValueError,KeyError,IndexError,OverflowError,struct.error)

def cluster(b,problems=None):
    """Returns (category, entries, bytes left over). A record that cannot be decoded
    ends the cluster: it is described in problems and the entries before it are kept."""
    problems=[] if problems is None else problems
    r=R(b); ver=r.u8(); es=[]; n=r.u8()
    for i in range(n):
        at=r.p
        try: es.append(entry(r))
        except DECODE_ERRORS as x:
            problems.append('offset %d: entry %d of %d: %s; rest of cluster skipped'%(at,i+1,n,x))
            return ver,es,len(b)-at
    for e in es:
        if e['attr']&0x1000 and not r.end():
            at=r.p
            try: e['ext']=extended(r)
            except DECODE_ERRORS as x:
                problems.append('offset %d: extended data: %s; entries kept'%(at,x))
                e['extRaw']=b[at:]
                return ver,es,len(b)-at
    return ver,es,len(b)-r.p

def idlist(b):
    r=R(b); return [r.u32() for _ in range(r.card())]

def todolist(b):
    r=R(b)
    l=dict(order=[r.u32() for _ in range(r.card())],id=r.u32(),uid=r.u32(),name=r.desc(),sort=r.u8(),
           showCrossedOut=r.u8(),display=r.u32())
    l['defaults']=dict(dated=r.u8(),daysWarning=r.u16(),dueAs=r.u8(),symbol=r.u16(),hasAlarm=r.u8(),
        alarmDays=r.u16(),alarmTime=r.u16(),sound=r.desc(),status=r.u8(),hasSymbol=r.u8())
    l['repl']=replication(r); l['unread']=len(b)-r.p
    return l

def load(path):
    s=Store(path)
    r=R(s.stream(s.root)); d={}
    for _ in range(r.card()):
        k=r.u32(); d[k]=r.u32()
    m=R(s.stream(d[0x100000F1])); version=m.raw(4)
    ids=[m.u32() for _ in range(8)]
    opt=lambda i: s.stream(i) if i else None
    out=dict(version=version.hex(),streams=ids,dictionary=d,problems=[],skipped=[])
    bad=out['problems']
    out['todoLists']=[]
    for n,i in enumerate(idlist(s.stream(ids[0])),1):
        try: out['todoLists'].append(dict(todolist(s.stream(i)),page=n))
        except DECODE_ERRORS as x: bad.append('to-do list stream %#x: %s'%(i,x))
    if 0x10000233 in d:
        try:
            r=R(s.stream(d[0x10000233])); out['todoView']=dict(wrap=r.u8(),zoom=r.u32(),flags=r.u32())
        except DECODE_ERRORS as x: bad.append('to-do view settings: %s'%x)
    out['clusters']=[]
    for i in idlist(s.stream(ids[2])):
        found=[]
        try: out['clusters'].append((i,)+cluster(s.stream(i),found))
        except DECODE_ERRORS as x: found.append(str(x))
        bad.extend('cluster %#x: %s'%(i,m) for m in found)
    out['lastUid']=R(s.stream(ids[4])).u32()
    for cid,_,es,_ in out['clusters']:
        out['skipped'].extend(dict(e,cluster=cid) for e in es if e['repl']['deleted'])
        es[:]=[e for e in es if not e['repl']['deleted']]
        for e in es:
            if 'textStream' in e:
                try: e['text']=note(s.stream(e['textStream']))
                except DECODE_ERRORS as x: bad.append('entry %#x: text stream: %s'%(e['id'],x))
            if 'alarm' in e:
                try: alarm_time(e)
                except DECODE_ERRORS+(TypeError,) as x: bad.append('entry %#x: alarm: %s'%(e['id'],x))
    return s,out

def alarm_time(e):
    """Adds alarm['at'], the first instance if the entry repeats."""
    a=e['alarm']
    if e['type']=='appt':
        day,t=e['start']
        timed=t is not None and not e['attr']&0x100
        base=int(t[:2])*60+int(t[3:]) if timed else 0xFFFF    # day notes are date-only
    elif e['type']=='todo':
        day,base=e['due'],0xFFFF
        if day is not None and e['alarmFrom']==1: day-=dt.timedelta(e['durationDays'])
    else: day,base=e['start'],0xFFFF
    if day is not None: a['at']=alarm(a['preMinutes'],day,base)

if __name__=='__main__':
    s,o=load(sys.argv[1])
    print('version',o['version'],'streams',o['streams'],'lastUid',o['lastUid'])
    for m in o['problems']: print('PROBLEM',m)
    for e in o['skipped']: print('SKIPPED (marked deleted)',e)
    if 'todoView' in o: print('TODOVIEW',o['todoView'])
    for l in o['todoLists']: print('LIST',l)
    for c,v,es,left in o['clusters']:
        print('CLUSTER',hex(c),'ver',v,'n',len(es),'unread',left)
        for e in es: print('  ',e)
