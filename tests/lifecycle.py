"""Compile actual lookup guards, command registration, callbacks, bind and polling.
Only the host layer, native widgets, label lookup, command registry and disk are simulated.
"""

import argparse
import subprocess
import tempfile
from pathlib import Path

ap = argparse.ArgumentParser()
ap.add_argument("--negative", type=Path)
args = ap.parse_args()
src = (args.negative or Path(__file__).resolve().parents[1]) / "src"
s = (src / "bridge.h").read_text()


def block(a, b):
    return s[s.index(a) : s.index(b)]


bar_ids = block("typedef float (*GetBarValue)", "static void *widget")
guard = block("static void *bar(int", "static volatile LONG saved;")
commands = block("typedef void (*DisplayCommand)", "static void label_check").split(
    '#include "title.h"'
)[0]
bind = block("static void size_focus", "static void script(void)").replace(
    "(RegisterCommand)(image + 0xff3c0)", "register_command"
)
assert "register_command" in bind
harness = (
    r"""
#include <string.h>
#include <assert.h>
#include <stdio.h>
#include <stddef.h>
#include "settings.h"
typedef int BOOL;
#define TRUE 1
#define FALSE 0
static int inSync,ready,tracing=1,values,saved,sets,counts,changes;
static char layers[2];
static void *owner,*visible;
static void *table[152],*wrong[152];
typedef struct { void **type; float v; } Bar;
static Bar brightness={table,.3f},sub={table,.75f},others[4],size={table,-1},opacity={table,-1},newSize={table,0};
static Bar *sz,*op;
static int contrast=1;
static int pack(Settings s){return (s.size<<16)|s.opacity;}
static Settings current(void){return (Settings){values>>16,values&65535};}
static void InterlockedExchange(int *p,int n){*p=n;++changes;}
static void note(const char *s,int x,int y){(void)s;(void)x;(void)y;}
static void flush_choice(void){saved=values;}
static void label_check(const char *s,const char *v,int i){(void)s;(void)v;(void)i;}
"""
    + bar_ids
    + r"""
static void *widget(const char *name){
 if(!strcmp(name,"OptionsLayer"))return visible;
 if(!strcmp(name,bars[0]))return sz;
 if(!strcmp(name,bars[1]))return op;
 if(!strcmp(name,"DisplayOption_Brightness"))return &brightness;
 if(!strcmp(name,"DisplayOption_SubtitleScale"))return &sub;
 if(!strcmp(name,"DisplayOption_Contrast"))return contrast?others:NULL;
 if(!strcmp(name,"DisplayOption_Saturation"))return others+1;
 if(!strcmp(name,"DisplayOption_HelpScale"))return others+2;
 if(!strcmp(name,"DisplayOption_ObjectiveScale"))return others+3;
 return NULL;
}
"""
    + guard
    + r"""
#include "display_callbacks.h"
"""
    + commands
    + r"""
static DisplayCommand acts[8];
static void register_command(void *layer,const char *n,DisplayCommand fn,void *ctx){
 assert(layer==visible && layer==ctx && n && fn);
 acts[counts++%8]=fn;
}
static float get(void *p){return ((Bar*)p)->v;}
static void set(void *p,float v){
 assert(p==sz || p==op);assert(p!=&sub && p!=&brightness);
 ((Bar*)p)->v=v;sets++;
 DisplayEvent e={.registeredLayer=visible};acts[p==sz?1:2](&e);
}
"""
    + bind
    + r"""
int main(void){
 table[0x480/sizeof(void*)]=(void*)get;table[0x4b8/sizeof(void*)]=(void*)set;
 values=saved=pack((Settings){150,100});
 DisplayEvent e={.registeredLayer=layers};
 bind_display();assert(!counts);
 visible=layers;sz=&size;
 bind_display();assert(counts==8 && !ready && !sets);
 acts[0](&e);assert(!ready && !sets);
 op=&opacity;bind_display();
#ifdef NEGATIVE
 (void)wrong;(void)newSize;
 assert(counts==8 && !sets && !ready);acts[5](&e);assert(!sets && !ready);
 contrast=0;acts[0](&e);assert(!sets && !ready);
 contrast=1;acts[0](&e);assert(sets==2 && ready);
 puts("Reproduced r4: late construction and focus never seed either bar; missing Contrast blocks onshow; later complete onshow succeeds.");
#else
 assert(counts==8 && sets==2 && ready && size.v==.5f && opacity.v==1);
 for(int i=0;i<3600;i++)bind_display();
 assert(counts==8 && sets==2);
 contrast=0;size.v=opacity.v=-1;acts[0](&e);
 assert(ready && size.v==.5f && opacity.v==1 && sets==4 && !changes);
 size.v=opacity.v=-1;acts[5](&e);
 assert(sets==6 && size.v==.5f && opacity.v==1);
 op=NULL;bind_display();assert(!ready);op=&opacity;acts[6](&e);assert(ready && sets==8);
 size.v=.75f;acts[1](&e);opacity.v=.75f;acts[2](&e);acts[4](&e);
 assert(changes==2 && saved==pack((Settings){200,75}));
 sz=&newSize;acts[1](&e);
 assert(newSize.v==.75f && changes==2 && sets==10);
 sz=&sub;bind_display();assert(!ready);acts[5](&e);assert(!ready && sets==10);
 sz=&size;size.type=wrong;bind_display();assert(!ready && sets==10);
 size.type=table;bind_display();assert(ready && sets==12);
 visible=NULL;bind_display();assert(!ready);visible=layers+1;bind_display();
 assert(counts==16 && ready && sets==14);acts[3](&e);assert(saved==values && changes==2);
 e.registeredLayer=visible;acts[3](&e);assert(saved==pack(stock_settings()) && changes==3);
 assert(sub.v==.75f && brightness.v==.3f && size.v==.25f && opacity.v==1);
 puts("PASS late widgets, 3600 idle polls, missing Contrast, both focus repairs, replacement, alias/type rejection, stale event, reset, native registration counts");
#endif
}
"""
)
with tempfile.TemporaryDirectory() as t:
    c = Path(t) / "sim.c"
    c.write_text(harness)
    binary = c.with_suffix("")
    subprocess.run(
        [
            "clang",
            "-std=c17",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-fsanitize=address,undefined",
            "-I",
            str(src),
            "-DNEGATIVE" if args.negative else "-DCANDIDATE",
            str(c),
            "-o",
            str(binary),
        ],
        check=True,
    )
    subprocess.run([binary], check=True)
