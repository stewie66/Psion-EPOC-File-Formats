import os,re,struct,sys
WORK=os.environ.get('PSION_WORK','/tmp/psion-work')
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','epoc32'))
import storecore as sc
def find(ramfile):
    b=open(ramfile,'rb').read(); out=[]
    sig=struct.pack('<III',0x10000050,0x1000006D,0x10000086)
    for h in [m.start() for m in re.finditer(re.escape(sig),b)]:
        raw=b[h:h+0x10000]
        try:
            backup,handle,ref,crc=struct.unpack_from('<IIIH',raw,16)
            toc=ref if handle==0 else backup>>1
            a=0x20+toc; n=struct.unpack_from('<I',raw,a-4)[0]
            if not 0<n<200: continue
            open(os.path.join(WORK,'_c.bin'),'wb').write(raw[:a+5*n])
            s=sc.Store(os.path.join(WORK,'_c.bin')); out.append((h,raw[:a+5*n],s))
        except Exception as e: pass
    return out
def hx(x):
    for i in range(0,len(x),16): print('%04x  %-47s  %s'%(i,' '.join('%02x'%c for c in x[i:i+16]),''.join(chr(c) if 32<=c<127 else '.' for c in x[i:i+16])))
if __name__=='__main__':
    for h,raw,s in find(sys.argv[1]):
        print(h,len(s.toc),[len(s.stream(i)) if not s.toc[i-1][1]&0x80000000 else -1 for i in range(1,len(s.toc)+1)])
