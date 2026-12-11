"""Compile the actual bar identity check separately, including alias and type failures."""

import re
import subprocess
import tempfile
from pathlib import Path

base = Path(__file__).resolve().parents[1]
s = (base / "src/bridge.h").read_text()
bars = re.search(r"static const char \*const bars\[\] = \{[^;]+;", s).group()
guard = s[s.index("static void *bar(int") : s.index("static volatile LONG saved;")]
source = (
    r"""
#include <string.h>
#include <assert.h>
#include <stdio.h>
static char progressTable, badTable;
static struct {void *type; float value;} sub={&progressTable,1.25f}, brightness={&progressTable,.5f}, own[2]={{&progressTable,.5f},{&progressTable,1.0f}};
static void *resolved[2];
static struct {void *type;} extra[4]={{&progressTable},{&progressTable},{&progressTable},{&progressTable}};
static int omit;
"""
    + bars
    + r"""
static void *widget(const char *id){
    if(!strcmp(id,bars[0]))return resolved[0];
    if(!strcmp(id,bars[1]))return resolved[1];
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
    for(int which=0;which<2;++which){
        resolved[0]=&own[0];resolved[1]=&own[1];
        assert(bar(which)==&own[which]);
        omit=1;assert(bar(which)==&own[which]);omit=0;
        void *aliases[]={&sub,&brightness,&own[1-which],NULL,&extra[0],&extra[1],&extra[2],&extra[3]};
        for(unsigned i=0;i<sizeof(aliases)/sizeof(*aliases);i++){
            resolved[which]=aliases[i];assert(bar(which)==NULL);
        }
        resolved[which]=&own[which];own[which].type=&badTable;
        assert(bar(which)==NULL);own[which].type=&progressTable;
    }
    assert(sub.value==1.25f && brightness.value==.5f);
    puts("PASS actual staged source bar resolver rejects all six vanilla sliders, other reticle bar, missing and non-slider controls for both axes.");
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
