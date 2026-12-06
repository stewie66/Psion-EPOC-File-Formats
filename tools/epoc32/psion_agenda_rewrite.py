"""Rewrite an Agenda file into a freshly laid-out permanent store (round-trip test).

Usage: python3 psion_agenda_rewrite.py <input> <output>
Rewritten files opened in Agenda on an emulated Series 7 (ER5) and an emulated
Series 5 (ROM 1.01(145)). Not tested on real hardware.
"""
import struct, sys
from psion_agenda import *
FRAME=0x4000
def build(uids,root,free,toc,streams):
    """toc: list of (generation, free_link or None); streams: {index: bytes}"""
    d=bytearray(0x1E); refs={}
    def room(): return FRAME-((len(d)-0x20)%FRAME) if len(d)>=0x20 else FRAME+(0x20-len(d))
    conts={}
    def cell(kind,body):
        nonlocal d
        space=room()
        if len(body)+2<=space and len(body)<=0x3FFF:
            ref=len(d)-0x1E; d+=struct.pack('<H',kind<<14|len(body))+body; return ref
        if space<3: raise ValueError('cell header would straddle a frame: not handled')
        ref=len(d)-0x1E; d+=struct.pack('<H',kind<<14); head=space-2; d+=body[:head]
        rest=body[head:]
        while len(rest)>FRAME:      # whole frames are marked 0xC000
            conts[len(d)]=0xC000; d+=rest[:FRAME]; rest=rest[FRAME:]
        if len(rest)==FRAME: raise ValueError('stream ends exactly on a frame end: not handled')
        conts[len(d)]=0xC000|len(rest); d+=rest; return ref
    for i,b in streams.items():
        refs[i]=cell(1,b)
    body=struct.pack('<III',root,free,len(toc))
    for i,(gen,link) in enumerate(toc,1):
        body+=struct.pack('<BI',gen,refs[i] if link is None else link)
    if len(body)+2>room(): raise ValueError('TOC would cross a frame: pad first')
    tocref=cell(2,body)+12
    d[0:16]=struct.pack('<III',*uids)+struct.pack('<I',crc16(struct.pack('<III',*uids)[1::2])<<16|crc16(struct.pack('<III',*uids)[0::2]))
    b=tocref<<1
    d[16:30]=struct.pack('<III',b,0,tocref)+struct.pack('<H',crc16(struct.pack('<III',b,0,tocref)))
    out=bytearray(d[:0x20]); p=0x20
    while p<len(d):
        out+=d[p:p+FRAME]; p+=FRAME
        if p<len(d): out+=struct.pack('<H',conts.get(p,0xC000))
    return bytes(out)

def rewrite(src,dst):
    s=Store(src); toc=[]; streams={}
    for i,(gen,ref) in enumerate(s.toc,1):
        if ref&0x80000000 or (ref==0 and gen&0x80): toc.append((gen,ref))
        elif i==len(s.toc) and ref==0 and gen&0x80: toc.append((gen,0))
        else:
            try: streams[i]=s.stream(gen<<24|i); toc.append((gen,None))
            except KeyError: toc.append((gen,ref))
    open(dst,'wb').write(build((0x10000050,0x1000006D,0x10000084),s.root,s.free,toc,streams))

if __name__=='__main__':
    rewrite(sys.argv[1],sys.argv[2])
    a,oa=load(sys.argv[1]); b,ob=load(sys.argv[2])
    live=[(g<<24|i) for i,(g,r) in enumerate(a.toc,1) if not r&0x80000000 and not (r==0 and g&0x80)]
    assert all(a.stream(i)==b.stream(i) for i in live)
    assert oa==ob
    print('ok',len(live),'streams; sizes',len(open(sys.argv[1],'rb').read()),'->',len(open(sys.argv[2],'rb').read()))
