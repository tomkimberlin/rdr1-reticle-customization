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
bind = block("static void bind_display(void) {", "static void script(void)").replace(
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
static void *table[152],*options[152],*wrong[152];
typedef struct { void **type; float v; } Bar;
static Bar brightness={table,.3f},sub={table,.75f},others[4],size={table,-1},opacity={table,-1},newSize={table,0};
static Bar style={options,-1},color={options,-1},outline={options,-1},width={options,-1},gap={table,-1},subtitles={options,0};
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
static int close_lookup;
static void interrupt(int position);
static void *widget(const char *name){
 if(close_lookup && !--close_lookup)interrupt(0);
 if(!strcmp(name,"OptionsLayer"))return visible;
 if(!strcmp(name,bars[0]))return sz;
 if(!strcmp(name,bars[1]))return op;
 if(!strcmp(name,bars[2]))return &style;
 if(!strcmp(name,bars[3]))return pal;
 if(!strcmp(name,bars[4]))return &outline;
 if(!strcmp(name,bars[5]))return &width;
 if(!strcmp(name,bars[6]))return &gap;
 if(!strcmp(name,"DisplayOption_Subtitles"))return &subtitles;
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
static DisplayCommand acts[24];
static void register_command(void *layer,const char *n,DisplayCommand fn,void *ctx){
 assert(layer==visible && layer==ctx && n && fn);
 const char *names[]={"ReticleDisplayOpened","ReticleSizeChanged","ReticleOpacityChanged",
    "ReticleStyleChanged","ReticleColorChanged","ReticleRestoreDefaults","ReticleCommit",
    "ReticleOutlineChanged","ReticleThicknessChanged","ReticleGapChanged",
    "ReticleSizeFocused","ReticleOpacityFocused","ReticleStyleFocused","ReticleColorFocused",
    "ReticleOutlineFocused","ReticleThicknessFocused","ReticleGapFocused","ReticleDisplayShown","ReticleDisplayClosed",
    "ReticleResetRequest","ReticleResetDialog","ReticleResetCancel","ReticleResetYes","ReticleResetReturn"};
 assert(!strcmp(n,names[counts%24]));
 acts[counts++%24]=fn;
}
// Dispatch the registered Close or Cancel from inside a chosen native call.
static const DisplayEvent *close_event;
static int close_at, interrupt_action=18;
static void interrupt(int position){
 if(close_event && position==close_at){
    const DisplayEvent *event=close_event;
    close_event=NULL;
    acts[interrupt_action](event);
 }
}
static float get(void *p){interrupt(-1);return ((Bar*)p)->v;}
static void set(void *p,float v){
 assert(p==sz || p==op || p==&style || p==pal || p==&outline || p==&width || p==&gap);assert(p!=&sub && p!=&brightness);
 ((Bar*)p)->v=v;sets++;interrupt(sets);
 DisplayEvent e={.registeredLayer=visible};acts[p==sz?1:p==op?2:p==&style?3:p==pal?4:p==&outline?7:p==&gap?9:8](&e);
}
"""
    + r"""
static int get_index(void *p,int arg){assert(!arg);return (int)get(p);}
static void set_index(void *p,int index,int arg){assert(!arg);set(p,(float)index);}
"""
    + bind
    + r"""
int main(void){
 options[0x410/sizeof(void*)]=(void*)get_index;options[0x468/sizeof(void*)]=(void*)set_index;
 table[0x480/sizeof(void*)]=(void*)get;table[0x4b8/sizeof(void*)]=(void*)set;
 values=saved=pack((Settings){150,100,1,2,1,1,2});
 DisplayEvent e={.registeredLayer=layers};
 bind_display();assert(!counts);
 visible=layers;sz=&size;
 bind_display();assert(counts==24 && !ready && !sets);
 acts[0](&e);assert(!ready && !sets);
 op=&opacity;bind_display();
 assert(!ready && !sets);
 pal=&color;bind_display();
 assert(style.v==1 && color.v==2);
 assert(counts==24 && sets==7 && ready && size.v==.5f && opacity.v==1);
 for(int i=0;i<3600;i++)bind_display();
 assert(counts==24 && sets==7);
 contrast=0;size.v=opacity.v=-1;acts[0](&e);
 assert(ready && size.v==.5f && opacity.v==1 && sets==14 && !changes);
 size.v=opacity.v=-1;acts[10](&e);
 assert(sets==21 && size.v==.5f && opacity.v==1);
 op=NULL;bind_display();assert(!ready);op=&opacity;acts[10](&e);assert(!ready && sets==21);
 acts[0](&e);acts[10](&e);assert(ready && sets==35);
 size.v=.75f;acts[1](&e);acts[11](&e);opacity.v=.75f;acts[2](&e);acts[6](&e);
 assert(changes==2 && saved==pack((Settings){200,75,1,2,1,1,2}));
 sz=&newSize;acts[1](&e);
 assert(newSize.v==.75f && changes==2 && sets==49);
 sz=&sub;bind_display();assert(!ready);acts[10](&e);assert(!ready && sets==49);
 sz=&size;size.type=wrong;bind_display();assert(!ready && sets==49);
 size.type=table;bind_display();assert(ready && sets==56);
 visible=NULL;bind_display();assert(!ready);visible=layers+1;bind_display();
 assert(counts==48 && ready && sets==63);acts[5](&e);assert(saved==values && changes==2);
 e.registeredLayer=visible;acts[5](&e);assert(changes==2 && phase==INACTIVE);
 acts[0](&e);acts[10](&e);acts[19](&e);acts[20](&e);acts[22](&e);acts[5](&e);
 assert(saved==pack(stock_settings()) && changes==3);
 assert(color.v==0 && style.v==0 && outline.v==1 && width.v==4);
 acts[14](&e);outline.v=0;acts[7](&e);assert(!current().outline);
 acts[15](&e);width.v=1;acts[8](&e);assert(width.v==4 && current().thickness==0);
 acts[12](&e);style.v=1;acts[3](&e);acts[15](&e);width.v=3;acts[8](&e);assert(current().thickness==2);
 assert(sub.v==.75f && brightness.v==.3f && size.v==.25f && opacity.v==1);
 // Walk the seven actual registered actions in display order, then reverse.
 // Model repeat events, blur+commit, reopen, reset mid-list, and Dot locking width.
 const int actions[]={3,4,1,2,7,8,9};
 const int focus[]={12,13,10,11,14,15,16};
 Bar *controls[]={&style,&color,&size,&opacity,&outline,&width,&gap};
 // Focus owner and callback disagree, including Color -> Gap and Style -> Thickness.
 // Dispatch via the real registration table, with the old rows still alive.
 for(int i=-1;i<7;i++)for(int j=0;j<7;j++)if(i!=j){
    int before=values,prior=saved;
    float old=controls[j]->v;
    if(i>=0)acts[focus[i]](&e);
    controls[j]->v=0;
    acts[actions[j]](&e);
    assert(focused==-1 && controls[j]->v==old && values==before && saved==prior);
 }
 acts[13](&e);acts[6](&e);assert(focused==-1);
 acts[13](&e);acts[0](&e);assert(focused==-1);
 // A reset prompt was issued before its controls were replaced.
 int oldValues=values,oldSaved=saved;
 acts[13](&e);acts[19](&e);acts[20](&e);
 sz=&newSize;acts[22](&e);acts[5](&e);assert(values==oldValues && saved==oldSaved && phase==INACTIVE);
 sz=&size;bind_display();
 puts("PASS 49 mismatched/missing focus routes, blur, re-show and stale reset rejection");
 for(int round=0;round<4;round++){
    acts[0](&e);
    Settings expected=current();
    for(int j=0;j<7;j++){
        int i=round%2 ? 6-j : j;
        acts[focus[i]](&e);
        for(int k=0;k<5;k++){
            float val=0;
            switch(i){
            case 0: val=expected.style=1-expected.style;break;
            case 1: expected.color=(expected.color+1)%5;val=expected.color;break;
            case 2: expected.size=expected.size==250?50:expected.size+10;val=(expected.size-50)/200.f;break;
            case 3: expected.opacity=expected.opacity?expected.opacity-5:100;val=expected.opacity/100.f;break;
            case 4: val=expected.outline=1-expected.outline;break;
            case 5: val=(expected.thickness+2)%4;
                    if(expected.style)expected.thickness=(expected.thickness+1)%4;
                    break;
            case 6: val=((expected.gap+1)%11)/10.f;
                    if(expected.style)expected.gap=(expected.gap+1)%11;
                    break;
            }
            controls[i]->v=val;acts[actions[i]](&e);
            assert(values==pack(expected) && gap.v==expected.gap/10.f);
            assert(width.v==(expected.style?(expected.thickness+1)%4:4));
        }
        acts[6](&e);
        assert(saved==pack(expected));
        if(round==2 && j==3){
            acts[focus[i]](&e);acts[19](&e);acts[20](&e);acts[22](&e);acts[5](&e);
            expected=stock_settings();assert(saved==pack(expected));
        }
        for(int q=0;q<7;q++)controls[q]->v=-1;
        values=saved;acts[0](&e);
        assert(style.v==expected.style && color.v==expected.color);
        assert(size.v==(expected.size-50)/200.f && opacity.v==expected.opacity/100.f);
        assert(outline.v==expected.outline && width.v==(expected.style?(expected.thickness+1)%4:4));
        assert(sub.v==.75f && brightness.v==.3f);
        for(int q=0;q<4;q++)assert(others[q].v==0);
    }
 }
 #include "../tests/session.inc"
 puts("PASS 140 single-setting changes, 28 reopen cycles, mid-list reset and stock isolation");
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
