import struct,sys,os
fn,out=sys.argv[1],sys.argv[2]
f=open(fn,'rb'); hh=struct.unpack('<16I',f.read(64))
f.seek(hh[10]); n=(hh[12]-hh[10])//20; d=f.read(n*20)
for i in range(n):
    id,size,off,fr,cfg=struct.unpack('<5I',d[i*20:i*20+20])
    if not size: continue
    f.seek(off); b=f.read(size)
    if b[:4]!=b'fLaC': print('skip',hex(id),b[:4]); continue
    # STREAMINFO: sample rate 20 bits at byte 18
    sr=(b[18]<<12)|(b[19]<<4)|(b[20]>>4); ch=((b[20]>>1)&7)+1
    tot=((b[21]&15)<<32)|struct.unpack('>I',b[22:26])[0]
    p=os.path.join(out,'%08x.flac'%id); open(p,'wb').write(b)
    print('%08x'%id,size,sr,ch,round(tot/sr,1))
