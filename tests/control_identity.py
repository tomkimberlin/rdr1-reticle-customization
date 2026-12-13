"""Compile the actual bar identity check separately, including alias and type failures."""

import re
import subprocess
import tempfile
from pathlib import Path

base = Path(__file__).resolve().parents[1]
s = (base / "src/bridge.h").read_text()
bars = re.search(r"static const char \*const bars\[\] = \{[^;]+;", s).group()
guard = s[s.index("static int resolve_bars(") : s.index("static volatile LONG saved;")]
source = (
    r"""
#include <string.h>
#include <assert.h>
#include <stdio.h>
static char progressTable, choiceTable, badTable;
static struct {void *type; float value;} sub={&progressTable,1.25f}, brightness={&progressTable,.5f}, subtitles={&choiceTable,0},own[7];
static void *resolved[7];
static struct {void *type;} extra[4]={{&progressTable},{&progressTable},{&progressTable},{&progressTable}};
static int omit,lookups;
"""
    + bars
    + r"""
static void *widget(const char *id){lookups++;
    for(int i=0;i<7;i++)if(!strcmp(id,bars[i]))return resolved[i];
    if(!strcmp(id,"DisplayOption_Subtitles"))return &subtitles;
    if(!strcmp(id,"DisplayOption_Brightness"))return &brightness;
    if(!strcmp(id,"DisplayOption_SubtitleScale"))return &sub;
    if(!strcmp(id,"DisplayOption_Contrast"))return omit ? NULL : &extra[0];
    if(!strcmp(id,"DisplayOption_Saturation"))return &extra[1];
    if(!strcmp(id,"DisplayOption_ObjectiveScale"))return &extra[2];
    if(!strcmp(id,"DisplayOption_HelpScale"))return &extra[3];
    return NULL;
}
"""
    + guard
    + r"""
int main(void){
    void *rows[7];
    for(int which=0;which<7;++which){
        for(int i=0;i<7;++i){own[i].type=(i>=2 && i<=5)?&choiceTable:&progressTable;resolved[i]=&own[i];}
        lookups=0;
        assert(resolve_bars(rows) && rows[which]==&own[which]);
        assert(lookups==20);
        omit=1;assert(resolve_bars(rows) && rows[which]==&own[which]);omit=0;
        void *aliases[]={&sub,&brightness,&subtitles,NULL,&extra[0],&extra[1],&extra[2],&extra[3]};
    for(int i=0;i<7;++i)if(i!=which){
        resolved[which]=&own[i];assert(!resolve_bars(rows));
    }
    for(unsigned i=0;i<sizeof(aliases)/sizeof(*aliases);i++){
        resolved[which]=aliases[i];assert(!resolve_bars(rows));
        }
        resolved[which]=&own[which];own[which].type=&badTable;
        assert(!resolve_bars(rows));own[which].type=&progressTable;
    }
    assert(sub.value==1.25f && brightness.value==.5f);
    puts("PASS 20 lookups, stock aliases, duplicates, missing and invalid control types for all seven settings.");
}
"""
)
with tempfile.TemporaryDirectory() as tmp:
    c = Path(tmp) / "check.c"
    run = c.with_suffix("")
    c.write_text(source)
    subprocess.run(
        [
            "clang",
            "-std=c17",
            "-Wall",
            "-Wextra",
            "-Werror",
            "-fsanitize=address,undefined",
            str(c),
            "-o",
            str(run),
        ],
        check=True,
    )
    subprocess.run([run], check=True)
