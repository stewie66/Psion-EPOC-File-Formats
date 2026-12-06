import sys
def typ(s):
    out=[]
    for ch in s:
        if ch==' ': out.append('key 5')
        elif ch.isalpha(): out.append('key %d'%ord(ch.upper()))
        elif ch.isdigit(): out.append('key %d'%ord(ch))
        elif ch=='.': out.append('key 122')
        elif ch=='-': out.append('key 130')
        elif ch=='/': out.append('key 123')
        elif ch==':': out.append('key 18 125')
        else: raise SystemExit('char '+ch)
    return ';'.join(out)
if __name__=='__main__': print(typ(sys.argv[1]))
