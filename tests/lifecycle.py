"""Compile actual lookup guards, command registration, callbacks, bind and polling.
Only the host layer, native widgets, label lookup, command registry and disk are simulated.
"""

import subprocess
import tempfile
from pathlib import Path

src = Path(__file__).resolve().parents[1] / "src"
s = (src / "bridge.h").read_text()


def block(a, b):
    return s[s.index(a) : s.index(b)]


bar_ids = block("typedef float (*GetBarValue)", "static void *widget")
guard = block("static int resolve_bars(", "static volatile LONG saved;")
commands = block("typedef void (*DisplayCommand)", "static void label_check").split(
    '#include "title.h"'
)[0]
bind = block("static void focus_action", "static void script(void)").replace(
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
static Bar style={table,-1},color={table,-1};
static Bar *sz,*op,*pal;
static int contrast=1;
static Settings current(void){return unpack(values);}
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
 if(!strcmp(name,bars[2]))return &style;
 if(!strcmp(name,bars[3]))return pal;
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
static DisplayCommand acts[9];
static void register_command(void *layer,const char *n,DisplayCommand fn,void *ctx){
 assert(layer==visible && layer==ctx && n && fn);
 const char *names[]={"ReticleDisplayOpened","ReticleSizeChanged","ReticleOpacityChanged",
    "ReticleStyleChanged","ReticleColorChanged","ReticleRestoreDefaults","ReticleCommit",
    "ReticleFocus","ReticleBlur"};
 assert(!strcmp(n,names[counts%9]));
 acts[counts++%9]=fn;
}
static float get(void *p){return ((Bar*)p)->v;}
static void set(void *p,float v){
 assert(p==sz || p==op || p==&style || p==pal);assert(p!=&sub && p!=&brightness);
 ((Bar*)p)->v=v;sets++;
 DisplayEvent e={.registeredLayer=visible};acts[p==sz?1:p==op?2:p==&style?3:4](&e);
}
"""
    + bind
    + r"""
int main(void){
 table[0x480/sizeof(void*)]=(void*)get;table[0x4b8/sizeof(void*)]=(void*)set;
 values=saved=pack((Settings){150,100,1,2});
 DisplayEvent e={.registeredLayer=layers};
 bind_display();assert(!counts);
 visible=layers;sz=&size;
 bind_display();assert(counts==9 && !ready && !sets);
 acts[0](&e);assert(!ready && !sets);
 op=&opacity;bind_display();
 assert(!ready && !sets);
 pal=&color;bind_display();
 assert(style.v==1 && color.v==.5f);
 assert(counts==9 && sets==4 && ready && size.v==.5f && opacity.v==1);
 for(int i=0;i<3600;i++)bind_display();
 assert(counts==9 && sets==4);
 contrast=0;size.v=opacity.v=-1;acts[0](&e);
 assert(ready && size.v==.5f && opacity.v==1 && sets==8 && !changes);
 size.v=opacity.v=-1;acts[7](&e);
 assert(sets==12 && size.v==.5f && opacity.v==1);
 op=NULL;bind_display();assert(!ready);op=&opacity;acts[7](&e);assert(ready && sets==16);
 size.v=.75f;acts[1](&e);opacity.v=.75f;acts[2](&e);acts[6](&e);
 assert(changes==2 && saved==pack((Settings){200,75,1,2}));
 sz=&newSize;acts[1](&e);
 assert(newSize.v==.75f && changes==2 && sets==20);
 sz=&sub;bind_display();assert(!ready);acts[7](&e);assert(!ready && sets==20);
 sz=&size;size.type=wrong;bind_display();assert(!ready && sets==20);
 size.type=table;bind_display();assert(ready && sets==24);
 visible=NULL;bind_display();assert(!ready);visible=layers+1;bind_display();
 assert(counts==18 && ready && sets==28);acts[5](&e);assert(saved==values && changes==2);
 e.registeredLayer=visible;acts[5](&e);assert(saved==pack(stock_settings()) && changes==3);
 assert(color.v==0 && style.v==0);
 assert(sub.v==.75f && brightness.v==.3f && size.v==.25f && opacity.v==1);
 puts("PASS late widgets, 3600 idle polls, missing Contrast, focus repair, replacement, alias/type rejection, stale event, reset, native registration counts");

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
            str(c),
            "-o",
            str(binary),
        ],
        check=True,
    )
    subprocess.run([binary], check=True)
