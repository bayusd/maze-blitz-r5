# Maze Blitz r5 — Junction-Gated Bitboard BFS with Pocket Probe and Turn-Portal Corridors
import os,sys
T=bytes.maketrans(b'#\n.SE',b'00111')
TB=bytes.maketrans(b'#\n.SE',b'\x01\x01\x00\x00\x00')
REV=bytes.fromhex('008040c020a060e0109050d030b070f0088848c828a868e8189858d838b878f8048444c424a464e4149454d434b474f40c8c4ccc2cac6cec1c9c5cdc3cbc7cfc028242c222a262e2129252d232b272f20a8a4aca2aaa6aea1a9a5ada3aba7afa068646c626a666e6169656d636b676f60e8e4ece2eae6eee1e9e5ede3ebe7efe018141c121a161e1119151d131b171f1098949c929a969e9199959d939b979f9058545c525a565e5159555d535b575f50d8d4dcd2dad6ded1d9d5ddd3dbd7dfd038343c323a363e3139353d333b373f30b8b4bcb2bab6beb1b9b5bdb3bbb7bfb078747c727a767e7179757d737b777f70f8f4fcf2faf6fef1f9f5fdf3fbf7fff')
def revbits(op,L):
	n=(L+7)//8
	return int.from_bytes(op.to_bytes(n,'little')[::-1].translate(REV),'little')>>(n*8-L)
def bitbfs(op,sb,tb,W,p):
	f=1<<sb;af=op&~f;tpos=tb;d=0;base=0;low=0;lm=(1<<(9*W))-1
	while f:
		if base and f&lm:
			af=low|(af<<base);f<<=base;tpos+=base;base=0;low=0
		for _ in range(4):
			a=(f<<1|f>>1|f<<W|f>>W)&af;d+=1
			if p and a>>tpos&1:return d
			af^=a;f=(a<<1|a>>1|a<<W|a>>W)&af;d+=1
			if not p and f>>tpos&1:return d
			af^=f
			if not f:break
		if not f:break
		if f.bit_length()>=40*W:
			rows=((f&-f).bit_length()-1)//W
			if rows>=32:
				sh=(rows-12)*W
				if tpos-sh<12*W:sh=tpos-12*W
				if sh>0:
					low|=(af&((1<<sh)-1))<<base;af>>=sh;f>>=sh;tpos-=sh;base+=sh
	return -1
def probe(op,sb,tb,W,p,cap):
	f=1<<sb;af=op&~f;tm=1<<tb;d=0
	while d<cap:
		f=(f<<1|f>>1|f<<W|f>>W)&af;d+=1
		if (d&1)==p and f&tm:return d
		if not f:return -1
		af^=f
		if f.bit_count()>12:return -4 if d<=10 else None
	return -2
_P=None
_PS='''def portal(op,s,e,W,P,opc):
	tn=P.bit_count()
	if tn>900 or tn*8>=opc:return None
	nb=(op.bit_length()+7)//8;Pb=P.to_bytes(nb,'little');offs=[]
	for bi,bv in enumerate(Pb):
		while bv:
			l=bv&-bv;bv^=l;offs.append(bi*8+l.bit_length()-1)
	n=len(offs);si=offs.index(s.bit_length()-1);ei=offs.index(e.bit_length()-1)
	adj=[[] for _ in range(n)];opb=op.to_bytes(nb,'little');hm={}
	for i in range(n-1):
		o1=offs[i];o2=offs[i+1]
		if o1//W==o2//W:
			dd=o2-o1;m=hm.get(dd)
			if m is None:m=(1<<(dd+1))-1;hm[dd]=m
			if int.from_bytes(opb[o1>>3:(o2>>3)+1],'little')>>(o1&7)&m==m:
				adj[i].append((i+1,dd));adj[i+1].append((i,dd))
	VRb=[];vm=op;VRb.append(vm.to_bytes(nb,'little'))
	for k in range(1,7):
		vm=vm&(vm>>((1<<(k-1))*W));VRb.append(vm.to_bytes(nb,'little'))
	cols={}
	for i,o in enumerate(offs):cols.setdefault(o%W,[]).append(i)
	for ixs in cols.values():
		for a,b in zip(ixs,ixs[1:]):
			o1=offs[a];o2=offs[b];rows=(o2-o1)//W;ln=rows+1;cur=o1;ok=True;k=0
			while ln:
				if ln&1:
					vb=VRb[k]
					if not (vb[cur>>3]>>(cur&7))&1:ok=False;break
					cur+=(1<<k)*W
				ln>>=1;k+=1
			if ok:adj[a].append((b,rows));adj[b].append((a,rows))
	dist=[opc+1]*n;dist[si]=0;bk=[0]*128;bk[0]=1<<si;slots=1;d=0
	while slots:
		s0=d&127;m=slots>>s0
		if m:d+=(m&-m).bit_length()-1
		else:d+=128-s0+(slots&-slots).bit_length()-1
		sl=d&127;slots^=1<<sl;b=bk[sl];bk[sl]=0
		while b:
			l=b&-b;b^=l;i=l.bit_length()-1
			if dist[i]!=d:continue
			if i==ei:return d
			for j,w in adj[i]:
				nd=d+w
				if nd<dist[j]:dist[j]=nd;bk[nd&127]|=1<<j;slots|=1<<(nd&127)
	return -1
def listbfs(blk,s,e,W,TB):
	vis=bytearray(b'\x01'*W+blk.translate(TB)+b'\x01'*W)
	s+=W;e+=W;vis[s]=1
	fr=[s];d=0
	while fr:
		d+=1;nxt=[];ap=nxt.append
		for x in fr:
			y=x-1
			if not vis[y]:
				if y==e:return d
				vis[y]=1;ap(y)
			y=x+1
			if not vis[y]:
				if y==e:return d
				vis[y]=1;ap(y)
			y=x-W
			if not vis[y]:
				if y==e:return d
				vis[y]=1;ap(y)
			y=x+W
			if not vis[y]:
				if y==e:return d
				vis[y]=1;ap(y)
		fr=nxt
	return -1'''
def _lazy():
	global _P
	if _P is None:
		ns={};exec(_PS,ns);_P=ns
	return _P
def portal(op,s,e,W,P,opc):
	return _lazy()['portal'](op,s,e,W,P,opc)
def listbfs(blk,s,e,W):
	return _lazy()['listbfs'](blk,s,e,W,TB)
def solve(data):
	out=[];nl=data.find(b'\n');n=int(data[:nl]);pos=nl+1
	for _ in range(n):
		sp=data.find(b' ',pos);nl=data.find(b'\n',sp);R=int(data[pos:sp]);C=int(data[sp+1:nl]);pos=nl+1
		W=C+1;L=R*W;blk=data[pos:pos+L];pos+=L
		s0=blk.find(b'S');e0=blk.find(b'E');op=int(blk.translate(T)[::-1],2)
		p=(s0//W+s0%W+e0//W+e0%W)&1
		lo=s0 if s0<e0 else e0;hi=e0 if s0<e0 else s0
		if L<2000:
			out.append(str(bitbfs(op,lo,hi,W,p)));continue
		if lo<=L-1-hi:mu=op;ms=lo;mt=hi
		else:mu=revbits(op,L);ms=L-1-hi;mt=L-1-lo
		pr=probe(mu,mt,ms,W,p,24)
		if pr is not None and pr>=0:out.append(str(pr));continue
		if pr==-1:out.append('-1');continue
		if pr==-4:out.append(str(bitbfs(mu,ms,mt,W,p)));continue
		opc=op.bit_count()
		up=op>>W;dn=op<<W;lf=op<<1;rt=op>>1
		j3=((up&dn&(lf|rt))|(lf&rt&(up|dn)))&op
		if j3.bit_count()*25<opc*2:
			P=(op&(up|dn))&(op&(lf|rt))|(1<<lo)|(1<<hi)
			r=portal(op,1<<lo,1<<hi,W,P,opc)
			if r is not None:out.append(str(r));continue
			out.append(str(listbfs(blk,s0,e0,W)));continue
		out.append(str(bitbfs(mu,ms,mt,W,p)))
	return ('\n'.join(out)+'\n').encode()
def _run():
	envin=os.environ.get('MAKEFUN_INPUT_DIR');envout=os.environ.get('MAKEFUN_OUTPUT_DIR')
	for cand in ([envin] if envin else [])+['/input']:
		try:names=os.listdir(cand)
		except Exception:continue
		if not names:continue
		nm=names[0];outdir=envout or '/output'
		try:os.makedirs(outdir,exist_ok=True)
		except Exception:pass
		op=os.path.join(outdir,nm.rsplit('.',1)[0]+'.out')
		with open(os.path.join(cand,nm),'rb') as fh,open(op,'wb') as oh:oh.write(solve(fh.read()))
		os.chmod(op,0o644)
		return
	data=sys.stdin.buffer.read()
	if data:os.write(1,solve(data))
_run()
os._exit(0)
