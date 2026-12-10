#!/usr/bin/env python3
"""Native tests of extracted firmware functions with simulated SD directory entries.
No target firmware or physical card is used.
"""
import ctypes as C
import subprocess, tempfile, sys, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
import palette, pod_pages, pod_ui, mod_icons
from PIL import Image
s=(ROOT/'patch/search.c').read_text(); f=(ROOT/'patch/folders.c').read_text()
def take(src,a,b): return src[src.index(a):src.index(b,src.index(a))]
c='''#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#define SE_HZ0 0x4e00u
#define SE_HZN 0x5200u
#define SE_MASK 0x80000000u
#define SE_KEY 160
#define SE_QMAX 64
#define SE_TERMS 8
static struct { int seen,nterms,nq; char query[64]; unsigned q[66],toff[8],tlen[8];
 int nrows,press,down,chip,scan; unsigned nc[4],*cand[4]; unsigned char *sc[4]; } se;
static unsigned se_hanzi(unsigned c) { (void)c; return 0; }
'''+take(s,'static unsigned\nse_next','/* The initials of a character')+take(s,'/* The folded s,','/* The key of a record')+'''
int song(const char *title,const char *q) {unsigned key[162],n=se_fold(title,key,160);se_set_query(q);return se_test(key,n,n);}
int fields(const char *title,const char *artist,const char *album,const char *q) {unsigned key[162],pn=se_fold(title,key,160),n=se_cat(artist,key,pn,160,0);n=se_cat(album,key,n,160,0);se_set_query(q);return se_test(key,n,pn);}
'''+re.search(r'^#define SE_TIERS .*$',s,re.M).group()+'\n'+ '''
#define SE_KINDS 4
#define CH_TOP 0
#define SE_CAP_TOP 30
static const int se_top_order[]={0,1,3,2},se_chip_kind[]={-1,0,1,2,3},se_cap[]={100,100,200,100};
static unsigned result_rows[200];
static void se_add(int kind,unsigned idx){(void)kind;result_rows[se.nrows++]=idx;}
static void se_grids_reset(void){}
'''+take(s,'static void se_build(void) {','/* ---------------------------------------------------------------------------')+'''
int capped_phrase(int chip){unsigned cand[241];unsigned char sc[241];int i;
 for(i=0;i<241;i++){cand[i]=i;sc[i]=song(i==240?"Shine On You Crazy Diamond":"Every Crazy You On", "e on you c");}
 se.nc[2]=241;se.cand[2]=cand;se.sc[2]=sc;se.chip=chip;se_build();
 i=(result_rows[0]==240 && se.nrows==(chip==0?30:200));
 se.scan=1;se_build();i=i && se.nrows==0;
 se.scan=0;se.nc[2]=0;return i;}
#define FO_SEARCH_DEPTH 24
#define FO_SEARCH_MAX 512
#define FO_SEARCH_BATCH 48
#define PIN_PATH 256
#define FO_AT_FDCWD -100
#define RET_OK 0
#define RET_REPEAT 1
#define TR(x) (x)
static struct {void *win;char query[64];int g;} fo;
'''+take(f,'static struct {\n    char **results;','static void fo_walk').replace(' __attribute__((section(".scratch")))','')+'''
static int card=1, handles, ticks;
static int so_card(void){return card;}
static int m1_is_top(void *p){return !!p;}
static void pod_toast(const char *s){(void)s;}
static void m1_timer_stop(unsigned *p){*p=0;}
static void grid_drop(int *p){*p=0;}
static void fo_search_layout(const char *s){(void)s;}
static int ft_statx(int fd,const char *p,int flags,int mask,unsigned *sx){(void)fd;(void)p;(void)flags;(void)mask;sx[0]=1;sx[7]=0x4000;return 0;}
typedef struct {int kind,i;} Handle;
static int mode;
static void *fake_open(const char *p){int k=-1;
 if(!strcmp(p,"/mnt/mmc"))k=0;
 else if(!strcmp(p,"/mnt/mmc/Music"))k=1;
 else if(!strcmp(p,"/mnt/mmc/Other"))k=2;
 else if(!strcmp(p,"/mnt/mmc/Music/Nested"))k=3;
 else if(mode && !strncmp(p,"/mnt/mmc/Album",14))k=4;
 else if(strstr(p,"Album") || strstr(p,"Don't") || strstr(p,"Unknown"))k=4;
 if(k<0)return NULL; Handle *h=calloc(1,sizeof *h);h->kind=k;handles++;return h;}
static int fake_close(void *p){free(p);handles--;return 0;}
static char *fake_read(void *p){Handle *h=p;static char e[256];const char *name=NULL;int type=4;int i=h->i++;
 if(h->kind==0){if(mode){if(i<600){snprintf(e+11,245,"Album%03d",i);e[10]=4;return e;}return NULL;}
 const char *names[]={"Music","Other",".hidden","System Volume Information","Album.mp3","AlbumLink","Unknown Album"};if(i<7){name=names[i];if(i==4)type=8;if(i==5)type=10;if(i==6)type=0;}}
 else if(h->kind==1){const char *names[]={"Album","Nested","Don't Stop"};if(i<3)name=names[i];}
 else if(h->kind==2 && i==0)name="Album";
 else if(h->kind==3 && i==0)name="Album";
 if(!name)return NULL;e[10]=type;strcpy(e+11,name);return e;}
#define opendir fake_open
#define closedir fake_close
#define readdir fake_read
'''+take(f,'static void fo_search_end(void) {','static void fo_search_layout')+take(f,'static int fo_search_tick(const void *unused) {','static void fo_search_done')+'''
int scan(const char *q,int many,int remove){fo_search_clear();mode=many;card=1;ticks=0;fo.win=(void*)1;strcpy(fo.query,q);fsearch.results=calloc(FO_SEARCH_MAX,sizeof(char*));strcpy(fsearch.path,"/mnt/mmc");fsearch.dirs[0]=fake_open(fsearch.path);fsearch.ends[0]=8;fsearch.depth=1;while(1){ticks++;if(remove && ticks==2)card=0;if(!fo_search_tick(0))break;}return fsearch.n;}
const char *result(int i){return fsearch.results[i];}
int partial(void){return fsearch.partial;}
int count_ticks(void){return ticks;}
int clean(void){fo_search_clear();return handles;}
'''
with tempfile.TemporaryDirectory() as d:
 p=Path(d)/'check.c';p.write_text(c);so=Path(d)/'check.so'
 subprocess.run(['cc','-shared','-fPIC','-O2',str(p),'-o',str(so)],check=True)
 lib=C.CDLL(str(so));lib.song.argtypes=lib.search_folder_match.argtypes=[C.c_char_p,C.c_char_p]
 lib.scan.argtypes=[C.c_char_p,C.c_int,C.c_int];lib.result.argtypes=[C.c_int];lib.result.restype=C.c_char_p
 for a in ("'",'‘','’','‛','ʼ','＇',''):
  for b in ("'",'’',''):
   assert lib.song(f'Don{a}t let me down'.encode(),f'Don{b}t let me down'.encode())==0
 lib.fields.argtypes=[C.c_char_p]*4
 title=b'Shine On You Crazy Diamond'
 for q in (b'e on you c',b'E ON YOU C',b'  e   on you  c ',b'ine on you cra',b'on you crazy',b'you crazy diamond'):
  assert lib.song(title,q)==2, q
 assert lib.song(title,b'shine on you c')==1
 assert lib.song(title,b'shine on you crazy diamond')==0
 assert lib.song(title,b'crazy shine')==4
 assert lib.song(title,b'e on you zzz')==-1
 assert lib.song(b'Shine again, shine on you crazy diamond',b'e on you c')==2
 assert lib.song(b'Shine  On You Crazy Diamond',b'e on you c')==2
 assert lib.fields(b'E',b'On You',b'Crazy',b'e on you c')==3
 assert lib.fields(b'Other',b'Shine On You Crazy Diamond',b'Album',b'e on you c')==4
 assert lib.song(b'Love',b'love')==0 and lib.song(b'Lovely',b'love')==1 and lib.song(b'I Love You',b'love')==2
 assert lib.song(b'Dont let me down',b"t let me d")==2
 # Every typed prefix remains a match, so incremental filtering is sound.
 for i in range(1,len(b'e on you c')+1):
  assert lib.song(title,b'e on you c'[:i])>=0
 assert lib.capped_phrase(0)==1 and lib.capped_phrase(3)==1
 print('PASS: phrase/ranking assertions, partial words, mixed case, repeated spaces, field boundaries, incremental prefixes and actual capped row builder (240 distractors).')
 assert lib.song(b'Other song',b'Dont let me down')==-1
 assert lib.song('Beyoncé'.encode(),b'beyonce')==0
 assert lib.song(b'AC-DC',b'ACDC')==-1
 assert lib.search_folder_match(b'Album',b"'")==0
 assert lib.scan(b'Album',0,0)==4
 assert {lib.result(i).decode() for i in range(4)}=={'/mnt/mmc/Music/Album','/mnt/mmc/Music/Nested/Album','/mnt/mmc/Other/Album','/mnt/mmc/Unknown Album'}
 assert lib.scan(b'Dont Stop',0,0)==1 and lib.result(0)==b"/mnt/mmc/Music/Don't Stop"
 assert lib.scan(b'no match',0,0)==0
 assert lib.scan(b'Album',1,0)==512 and lib.partial()==1 and lib.count_ticks()>1
 assert lib.scan(b'Album',1,1)==0 and lib.clean()==0
 print('PASS: 21 apostrophe combinations, other search regressions, recursive SD paths, duplicate names, excluded files/symlinks, result cap, timer batching and removal cleanup (simulated).')
assert palette.ACCENT_RGB['pink']==(255,69,225)
assert pod_pages.ACCENT_VALUES[-1]=='Pink'
assert 'pod_sw7' in mod_icons.pod_names()
im=Image.open(ROOT/'assets/icons/png/pod_sw7.png');assert im.getpixel((im.width//2,im.height//2))==(255,69,225,255)
page=pod_ui.build_page(next(p for p in pod_pages.PAGES if p.key=='m1plus_folders'))
assert page.find('vs_label6').get('tr_text')=='Search Folders'
assert page.find('label_row_sub') is not None
print('PASS: exact RGB swatch and generated folder-search menu widgets.')
