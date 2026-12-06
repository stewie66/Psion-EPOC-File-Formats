import os,sys,struct
WORK=os.environ.get('PSION_WORK','/tmp/psion-work')
d=open(sys.argv[1],'rb').read()
base=0
if d[0] not in (0xEB,0xE9): base=struct.unpack_from('<I',d,0x1C6)[0]*512
b=d[base:]
bps,spc,rsv,nf,nroot,tot,_,spf=struct.unpack_from('<HBHBHHBH',b,11)
root=(rsv+nf*spf)*bps; data=root+((nroot*32+bps-1)//bps)*bps
clusters=(len(b)-data)//(bps*spc); fat16=clusters>=4085
def nxt(c):
    if fat16: return struct.unpack_from('<H',b,rsv*bps+c*2)[0]
    v=struct.unpack_from('<H',b,rsv*bps+c*3//2)[0]; return v>>4 if c&1 else v&0xfff
def chain(c):
    out=b''
    while 2<=c<(0xfff8 if fat16 else 0xff8):
        out+=b[data+(c-2)*bps*spc:data+(c-1)*bps*spc]; c=nxt(c)
    return out
def walk(buf,path):
    for i in range(0,len(buf),32):
        e=buf[i:i+32]
        if not e or e[0]==0: break
        if e[0]==0xE5 or e[11]==0x0F or e[0]==0x2E or e[11]&8: continue
        n=e[:8].decode('latin1').rstrip(); x=e[8:11].decode('latin1').rstrip(); n+=('.'+x if x else '')
        c,sz=struct.unpack_from('<HI',e,26)
        if e[11]&16: walk(chain(c),path+n+'/')
        else:
            print(path+n,sz)
            open(os.path.join(WORK,sys.argv[2]+'_'+n.replace('/','_')),'wb').write(chain(c)[:sz])
walk(b[root:root+nroot*32],'')
