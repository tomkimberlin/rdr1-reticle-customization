"""Exercise the actual HUD publisher and scheduler with host time and movie adapters."""

import subprocess
import tempfile
from pathlib import Path

source = Path(__file__).resolve().parents[1] / "src"
plugin = (source / "plugin.c").read_text()
bridge = (source / "bridge.h").read_text()
body = plugin[
    plugin.index("static int publish_hud") : plugin.index('#include "bridge.h"')
]
loop = bridge[
    bridge.index("    int previous = pack(stock_settings())") : bridge.rindex("}")
]
harness = (
    r"""
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "settings.h"
typedef unsigned long long ULONGLONG;
static unsigned clock_ms, ticks, commits, binds, loads, attempts, publishes;
static int test, published[4], lastmode, failure, failure_at, confirmed;
static Settings current(void) {
    if(test==0)return stock_settings();
    if(test==1 || clock_ms<800)return (Settings){200,75};
    return stock_settings();
}
static int pack(Settings s){return (s.size<<16)|s.opacity;}
static unsigned GetTickCount64(void){return clock_ms;}
static int loaded(const char *id){
    assert(!strcmp(id,"mp_HUD"));++loads;
    return test!=3 || clock_ms<800 || clock_ms>=2000;
}
static void note(const char *id,int a,int b){(void)id;(void)a;(void)b;}
static void bind_display(void){binds++;}
static void flush_choice(void){commits++;}
static int setint(const char *movie,const char *key,int v) {
    assert(!strcmp(movie,"mp_HUD"));
    if(!strcmp(key,"Reticle.rrSize")){
        attempts++;
        if(test==2 && clock_ms>=800 && !failure){failure=1;failure_at=clock_ms;return 0;}
        published[0]=v;
    }else if(!strcmp(key,"Reticle.rrOpacity"))published[1]=v;
    else{
        assert(!strcmp(key,"Reticle.rrMode"));
        assert(published[0]==current().size && published[1]==current().opacity);
        if(v==17392) {
            assert(clock_ms>=800);
            assert(test!=2 || clock_ms>=(unsigned)failure_at+250);
            assert(test!=3 || clock_ms>=2000);
            ++confirmed;
        }else assert(v==17391);
        lastmode=v;publishes++;
    }
    return 1;
}
#define WaitScript(ms) do {assert(ms==80);++ticks;clock_ms+=ms;if(clock_ms>=60000)return;} while(0)
"""
    + body
    + "\nstatic void run(void) {\n"
    + loop
    + r"""
}
int main(void){
    for(test=0;test<4;++test) {
        ticks=clock_ms=binds=commits=loads=attempts=publishes=confirmed=failure=0;
        run();assert(ticks==750 && binds==commits && binds<=60);
        if(test==0)assert(!loads && !attempts && !publishes);
        if(test==1)assert(loads==publishes && publishes==40 && lastmode==17391);
        if(test>=2)assert(publishes==2 && lastmode==17392 && confirmed==1);
        if(test==2)assert(failure && attempts==3);
    }
    puts("PASS 4 simulated minutes, no cold stock HUD writes, 40 refreshes per active minute, reset retry on failed write and unloaded movie");
}
"""
)
with tempfile.TemporaryDirectory() as temp:
    c = Path(temp) / "schedule.c"
    c.write_text(harness)
    exe = c.with_suffix("")
    subprocess.run(
        [
            "clang",
            "-std=c17",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-fsanitize=address,undefined",
            "-I",
            str(source),
            str(c),
            "-o",
            str(exe),
        ],
        check=True,
    )
    subprocess.run([exe], check=True)
