import datetime as dt
import struct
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
        if (u1,u2)!=(0x10000050,0x1000006D): raise ValueError('not a permanent file store')
        s.uid3=u3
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

