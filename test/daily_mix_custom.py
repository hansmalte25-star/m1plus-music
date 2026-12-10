#!/usr/bin/env python3
"""Standalone custom Daily Mix checks with host and MIPS clang compilation.
Compiles the exact selection functions from patch/dailymix.c with a minimal job harness.
Does not test the whole target payload or actual player widgets.
"""
import ctypes as C
import random
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tools'))
import pod_mix as X
import pod_dailymix as D
import pod_ui as U
import mod_icons as M
from PIL import Image

src = (ROOT / 'patch/dailymix.c').read_text()

def chunk(start, end):
    return src[src.index(start):src.index(end, src.index(start))]

# Extract the exact firmware candidate type and pure selection functions.
c = '#include <stdint.h>\n' + '\n'.join(f'#define {k} {v}' for k,v in X.O.items() if k.startswith('MIX_')) + '\n'
c += chunk('typedef struct {\n    int score;', 'typedef struct {\n    unsigned char raw')
c += 'typedef struct { cand_t *c; unsigned nc,known; unsigned short pick[MIX_SONGS]; unsigned npick,lvl,known_target,seed,phase; } job_t;\n#define PH_COPY 1\n'
c += chunk('static unsigned dm_xs(', '/* FNV-1a')
c += chunk('static unsigned dm_lg(', 'static unsigned dm_lum(')
c += chunk('static int dm_score(', 'static int dm_ph_score(')
c += chunk('static const unsigned char dm_cap_artist[3]', '/* The picked records, copied out')
# Use the exact quota computation in the library phase, including shortages.
quota = chunk('        unsigned known = j->known, target;', '        dm_small =')
c += '''int choose(cand_t *c, unsigned n, unsigned seed, unsigned short *out, unsigned *totals) {
 job_t job = {0}, *j = &job; unsigned i; j->c=c; j->nc=n; j->seed=seed;
 if(n < MIX_MIN_LIB) return 0;
 for(i=0;i<n;++i)if(c[i].plays || c[i].rec || c[i].fav)++j->known;
'''+quota+'''
 for(i=0;i<n;++i)c[i].score=dm_score(&c[i], totals[i],seed);
 while(!j->phase) if(!dm_ph_pick(j)) return 0;
 for(i=0;i<j->npick;++i)out[i]=j->pick[i];
 return j->npick;
}
'''

class Candidate(C.Structure):
    _fields_ = [('score',C.c_int),('path',C.c_uint),('artist',C.c_uint),('album',C.c_uint),('plays',C.c_ushort),('idx',C.c_ushort)] + [(n,C.c_ubyte) for n in ('rec','fav','ca','cb','used','previous')]

with tempfile.TemporaryDirectory() as tmp:
    path = Path(tmp)/'pick.c'; path.write_text(c)
    so = Path(tmp)/'pick.so'; subprocess.run(['cc','-shared','-fPIC','-O2','-Wall','-Wextra','-o',str(so),str(path)],check=True)
    # Also compile the extracted selection code for the actual CPU target, without linking stock firmware.
    subprocess.run(['clang','--target=mipsel-linux-gnu','-march=mips32r2','-mabi=32','-ffreestanding','-fno-pic','-mno-abicalls','-Oz','-c',str(path),'-o',str(Path(tmp)/'pick-mips.o')],check=True)
    lib = C.CDLL(str(so)); lib.choose.argtypes=[C.POINTER(Candidate),C.c_uint,C.c_uint,C.POINTER(C.c_ushort),C.POINTER(C.c_uint)]; lib.choose.restype=C.c_int
    def compare(songs, seed, previous=()):
        n=len(songs); known=lambda s: bool(s['plays'] or s['recpos'] is not None or s['fav'])
        art=[X.tag_hash(s['artist'],s['path']) for s in songs]; totals={}
        for a,s in zip(art,songs): totals[a]=min(65535,totals.get(a,0)+min(65535,s['plays']))
        data=(Candidate*n)(*[Candidate(0,X.cc_fnv(s['path']),a,X.tag_hash(s['album'],s['path']),min(65535,s['plays']),i,0 if s['recpos'] is None else s['recpos']+1,int(s['fav']),0,0,0,int(s['path'] in previous)) for i,(a,s) in enumerate(zip(art,songs))]); out=(C.c_ushort*25)()
        nc=lib.choose(data,n,seed,out,(C.c_uint*n)(*[totals[a] for a in art])); picks=list(out)[:nc]
        assert picks==X.select(songs,seed,previous),(picks,X.select(songs,seed,previous))
        if n<50: assert not picks; return picks
        nk=sum(map(known,songs)); target=max(min(5,nk),25-(n-nk))
        assert len(picks)==len(set(picks))==25 and sum(known(songs[i]) for i in picks)==target
        return picks
    rng=random.Random(92026); count=0
    for n in (10,49,50,80,150,500,1200):
        for rate in (0,.02,.1,.4,.8,.99,1):
            songs=[dict(path=f'/mnt/mmc/Music/{i}.flac',artist=f'Artist {i%max(1,n//8)}',album=f'Album {i%max(1,n//5)}',plays=rng.randrange(1,100) if rng.random()<rate else 0,recpos=0 if i==0 and rate>.1 else None,fav=(i==1 and rate>.1)) for i in range(n)]
            p=compare(songs,X.seed_for(20795,0)); count+=1
            for regen in (1,2,255,0):
                p=compare(songs,X.seed_for(20795,regen),{songs[i]['path'] for i in p}); count+=1
    # An ample, diverse library: all 25 songs can change on each Remix, with 5/20 preserved.
    songs=[dict(path=f'/{i}',artist=f'A{i}',album=f'B{i}',plays=int(i<100),recpos=None,fav=False) for i in range(500)]
    p=compare(songs,X.seed_for(20795,0)); q=compare(songs,X.seed_for(20795,1),{songs[i]['path'] for i in p}); assert not set(p)&set(q); count+=2
    print(f'PASS: {count} C/Python selection comparisons; exact feasible quotas, no repeated indices, shortage fallback, wrap and Remix preference.')
    print('PASS: extracted selection code compiled for native host and MIPS32 little-endian.')

sec=U.daily(); assert (sec.w,sec.h)==(310,142)
card=sec.find('pod_dm_card'); assert card.get('style:normal:bg_image')=='dm_home'
assert Image.open(ROOT/'assets/icons/png/dm_home.png').size==(296,126)
for name,icon,x in D.DM_HOME_BUTTONS:
    b=sec.find(name); assert b.type=='button' and (b.x,b.y,b.w,b.h)==(12+x,74,88,49)
    assert b.get('style:normal:icon')=='dm_home_'+icon and b.get('style:pressed:icon')=='dm_home_'+icon+'_down'
    for suffix in ('','_down'):
        name='dm_home_'+icon+suffix; assert name in M.pod_names()
        f=ROOT/'assets/icons/png'/f'{name}.png'; assert Image.open(f).size==(88,49)
        assert f.read_bytes()==(ROOT/'assets/daily-home'/f.name).read_bytes()
assert all(x+88<=y for (_,_,x),(_,_,y) in zip(D.DM_HOME_BUTTONS,D.DM_HOME_BUTTONS[1:]))
for widget,callback in [('playlist','dm_on_playlist'),('remix','dm_on_remix'),('disc','dm_on_play')]:
    assert re.search(r'widget_on\(dm\.'+widget+r', EVT_CLICK, '+callback+r'\b',src)
print('PASS: native button geometry, non-overlap, committed image assets and C callback registrations.')
