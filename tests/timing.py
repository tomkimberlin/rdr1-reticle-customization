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
    bridge.index("    int previous = hud_pack(stock_settings())") : bridge.rindex("}")
]
harness = (
    r"""
#include <assert.h>
#include <stdio.h>
#include <string.h>
#include "settings.h"
typedef unsigned long long ULONGLONG;
static unsigned clock_ms, ticks, commits, binds, loads, attempts, publishes;
static int test, published, failure, failure_at, confirmed;
static Settings current(void) {
    if(test==0)return stock_settings();
    if(test==1 || clock_ms<800)return (Settings){200,75,1,3,1,1,2};
    return stock_settings();
}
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
    assert(!strcmp(key,"Reticle.rrState") && v==hud_pack(current()));
    assert(v>0 && v<1<<24 && (int)(float)v==v);
    attempts++;
    if(test==2 && clock_ms>=800 && !failure){
        failure=1;failure_at=clock_ms;
        assert(published==hud_pack((Settings){200,75,1,3,1,1,2}));
        return 0;
    }
    if(v==hud_pack(stock_settings())){
        assert(clock_ms>=800);
        assert(test!=2 || clock_ms>=(unsigned)failure_at+250);
        assert(test!=3 || clock_ms>=2000);
        ++confirmed;
    }
    published=v;
    ++publishes;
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
    for(int size=50;size<=250;size+=10)for(int op=0;op<=100;op+=5)
        for(int style=0;style<=1;style++)for(int color=0;color<5;color++){
          for(int gap=0;gap<=10;gap++)for(int t=0;t<4;t++)for(int o=0;o<2;o++){
            Settings s={size,op,style,color,t,o,gap};
            int n=hud_pack(s);
            assert(n==size*65536+((style?2+t*2+8*gap:0)+1-o)*640+color*128+op);
            assert(n>0 && n<1<<24 && (int)(float)n==n);
            Settings r=unpack(pack(s));
            assert(s.size==r.size && s.opacity==r.opacity && s.style==r.style &&
                   s.color==r.color && s.thickness==r.thickness && s.outline==r.outline && s.gap==r.gap);
          }
        }
    for(test=0;test<4;++test) {
        published=hud_pack(stock_settings());
        ticks=clock_ms=binds=commits=loads=attempts=publishes=confirmed=failure=0;
        run();assert(ticks==750 && binds==commits && binds<=60);
        if(test==0)assert(!loads && !attempts && !publishes);
        if(test==1)assert(loads==publishes && publishes==40 && published==hud_pack((Settings){200,75,1,3,1,1,2}));
        if(test>=2)assert(publishes==2 && published==hud_pack(stock_settings()) && confirmed==1);
        if(test==2)assert(failure && attempts==3);
    }
    puts("PASS 4 simulated minutes, no cold stock HUD writes, 40 refreshes per active minute, single atomic snapshot, reset retry on failed write and unloaded movie");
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
