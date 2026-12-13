"""Replay the measured PC list's two independent positions.

The model retains a list selection across movie lifetimes. On failure the
replacement movie displayed a blank prefix, then the unshifted model.
This is a model of that observation. Only a native run can establish how
the engine handles SetSelection while activating and hiding this list.
"""

import re
from pathlib import Path


def replay(root, prior=False):
    src = Path(__file__).resolve().parents[1] / "src"
    commands = dict(re.findall(r'add\(layer, "(\w+)", (\w+), layer\)', (src/"bridge.h").read_text()))
    callbacks = (src/"display_callbacks.h").read_text()
    focus = dict(re.findall(r"void (focus_\w+)\([^{}]+\) \{ focus_row\(e, (\d)\);", callbacks))
    change = dict(re.findall(r"void (\w+_action)\([^{}]+\) \{[^{}]*on_change\(event->registeredLayer, (\d)\)", callbacks))
    tab = root.find('.//*[@id="OptionsTab_Display"]')
    display = root.find('.//*[@id="OptionsList_Display"]')
    height = int(display.get("MaxHeight"))
    assert height == 12
    home = "SetSelection(OptionsList_Display,0)"
    opening = [e.get("expr") for e in tab.findall("onfocused")]
    leaving = [e.get("expr") for e in display.find("transition").findall("action")]
    assert "focus(OptionsList_Display)" in [e.get("expr") for e in tab.iter("action")]
    enter = opening[:opening.index("show(OptionsList_Display)")]
    leave = leaving[leaving.index("unfocus(OptionsList_Display)")+1:leaving.index("Focus(OptionsCatagoriesTabs)")]
    assert (home in enter, home in leave) == (not prior, not prior)

    def command(expr):
        return commands[expr.removeprefix("OptionsLayer.").removesuffix("()")]

    rows = []
    for row in display.findall("UIList"):
        if row.find("UIHeader") is not None:
            rows.append(None)
            continue
        name = row.find("UILabel").get("text").removeprefix("DisplayOption_")
        if name in ("FPS","AntiAliasing","MPBlips"):
            continue
        events = [e.get("expr") for e in row.findall("onfocused")]
        assert events[-1] == f"focus(DisplayOption_{name})"
        target = row.find(f'./*[@id="DisplayOption_{name}"]')
        if name.startswith("Reticle") and not prior:
            begin = command(events[-2])
            edited = command(target.find("onchanged").get("expr"))
            assert focus[begin] == change[edited] and begin == "focus_"+name.removeprefix("Reticle").lower()
            assert "OptionsLayer.ReticleCommit()" in [e.get("expr") for e in row.findall("onunfocused")]
        rows.append(name)

    def route(old_top, index, normal_back, actions):
        # The list scrolls to include selection 0. Back is optional, e.g.
        # closing the pause layer directly. A new movie starts at slot 0.
        top = old_top
        for expr in (leave if normal_back else []) + enter:
            if actions and expr == home:
                top = 0
                index = 0
        slot = index - top
        fresh = [None]*top + rows[top:height]
        return fresh[slot], rows[index], top

    # Keep the two recorded counterexamples for the former layout.
    # At the tail, the same five-row dislocation would turn the last
    # visible choice into a different control after a replacement.
    stock = ["Brightness", "Contrast", "Saturation", "MPKillEffect", "Subtitles",
             "SubtitleScale", "ObjectiveScale", "HelpScale", "Show_Radar", "Show_Route"]
    section = [None, "ReticleStyle", "ReticleColor", "ReticleSize",
               "ReticleOpacity", "ReticleOutline", "ReticleThickness", "ReticleGap"]
    if prior:
        assert rows == stock[:4] + section + stock[4:]
        assert route(5, 11, True, True) == ("ReticleColor", "ReticleGap", 5)
        assert route(5, 10, True, True) == ("ReticleStyle", "ReticleThickness", 5)
        return
    assert rows == stock + section
    assert route(5, 16, True, False) == ("ReticleStyle", "ReticleThickness", 5)
    assert route(5, 15, True, False) == (None, "ReticleOutline", 5)
    assert [k for k in rows if k] == stock + section[1:]
    cases = 0
    for offset in range(len(rows)-height+1):
        for normal_back in (True,False):
            for index in range(offset,offset+height):
                if rows[index] is None:
                    continue
                painted, logical, top = route(offset,index,normal_back,True)
                assert top == 0 and painted == logical == "Brightness"
                viewport = list(rows[:height])
                # Walk both directions after re-entry. On the first scroll
                # the stock renderer repaints and tracks the same offset.
                for j in [*range(len(rows)), *reversed(range(len(rows)))]:
                    if rows[j] is None:
                        continue
                    if j < top:
                        viewport.insert(0, rows[j])
                        viewport.pop()
                    elif j >= top + height:
                        viewport.pop(0)
                        viewport.append(rows[j])
                    top = max(j-height+1,min(top,j))
                    assert viewport[j-top] == rows[j]
                cases += 1
    print("Tail list reproduced dislocation without anchors,",
          cases, "title-to-pause cases aligned with anchors, including direct exit")
