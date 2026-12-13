"""Edit the native Display controls in the owned PC options resource."""

import re
from xml.etree import ElementTree as ET

SIZE = "DisplayOption_ReticleSize"
OPACITY = "DisplayOption_ReticleOpacity"
STYLE = "DisplayOption_ReticleStyle"
COLOR = "DisplayOption_ReticleColor"
OUTLINE = "DisplayOption_ReticleOutline"
THICKNESS = "DisplayOption_ReticleThickness"
GAP = "DisplayOption_ReticleGap"
OPTIONS = {
    STYLE: ("Dot", "Classic"),
    COLOR: ("Default", "Gold", "Lime", "Cyan", "Pink"),
    OUTLINE: ("Off", "On"),
    THICKNESS: ("Thin", "Normal", "Bold", "Heavy", "Classic only"),
}
LABELS = {
    GAP: "Classic Gap",
    **{"RROpt" + title.replace(" ", ""): title for choices in OPTIONS.values() for title in choices},
    STYLE: "Reticle Style",
    COLOR: "Reticle Color",
    "ReticleSection": "Aiming Reticle",
    OUTLINE: "Reticle Outline",
    THICKNESS: "Thickness",
    SIZE: "Reticle Size",
    OPACITY: "Reticle Opacity",
    "ReticleConfirmText": "Restore all aiming reticle settings?",
}
# A hidden meter is not a painted native slider. Send the selected step
# as a read-only option, using the same text channel as the confirmed
# Style and Ready fields. These keys already exist in the mod's strings.
METER_KEYS = (
    "RROptDot", "RROptClassic", "RROptDefault", "RROptGold", "RROptLime",
    "RROptCyan", "RROptPink", "RROptOff", "RROptOn", "RROptThin",
    "RROptNormal", "RROptBold", "RROptHeavy", "RROptClassiconly",
    STYLE, COLOR, SIZE, OPACITY, OUTLINE, THICKNESS, GAP,
)
STRIP = "ReticleDisplay_Prompts"


def before(text, token, addition):
    if text.count(token) != 1:
        raise ValueError("Unsupported menu structure: " + token)
    return text.replace(token, addition + token)


def patch(source):
    text = source.decode("utf-8")
    rows = [
        '<UIList horizontal="true" scrollable="false" allowInput="false">'
        '<UIHeader text="ReticleSection"></UIHeader><UIOption></UIOption></UIList>'
    ]
    for identifier in (STYLE, COLOR, SIZE, OPACITY, OUTLINE, THICKNESS, GAP):
        setting = identifier.removeprefix("DisplayOption_")
        if identifier in OPTIONS:
            tag = "UIOption"
            attrs = 'allowWrap="true"'
            items = "".join(f'<UILabel text="RROpt{title.replace(" ", "")}"></UILabel>'
                            for title in OPTIONS[identifier])
        else:
            tag = "UIProgressBar"
            step = "0.1" if identifier == GAP else "0.05"
            attrs = f'maximum="1.0" minimum="0.0" increment="{step}" sendValue="true"'
            items = ""
        rows.append(f'''<UIList horizontal="true" scrollable="false" allowInput="false">

<onfocused expr="Exit(Options_Prompts)"></onfocused>
<onfocused expr="Enter({STRIP})"></onfocused>
<onfocused expr="OptionsLayer.{setting}Focused()"></onfocused>
<onfocused expr="focus({identifier})"></onfocused>
<onunfocused expr="OptionsLayer.ReticleCommit()"></onunfocused>
<onunfocused expr="Exit({STRIP})"></onunfocused>
<onunfocused expr="Enter(Options_Prompts)"></onunfocused>
<UILabel id="{identifier}Label" text="{identifier}"></UILabel>
<{tag} id="{identifier}" {attrs}>
<onchanged expr="OptionsLayer.{setting}Changed()"></onchanged>
{items}</{tag}></UIList>
''')
    # The non-selectable heading and the first choice stay on screen in
    # every native viewport in this layout. Their two visible cells remain
    # first. The extra four child fields have no input or change callbacks.
    columns = []
    for index, row in enumerate(rows[1:]):
        control = ET.fromstring(row)[-1]
        if control.tag == "UIProgressBar":
            control = ET.Element("UIOption")
            for key in METER_KEYS[::2 if index == 6 else 1]:
                ET.SubElement(control, "UILabel", text=key)
        else:
            control.remove(control.find("onchanged"))
        control.set("id", f"RRPreview{index}")
        control.set("allowInput", "false")
        columns.append(control)
    ready = ET.Element("UIOption", id="RRPreviewReady", allowInput="false")
    for value in ("Off", "On"):
        ET.SubElement(ready, "UILabel", text="RROpt" + value)
    columns.append(ready)
    for index, extras in ((0, columns[4:]), (1, columns[:4])):
        row = ET.fromstring(rows[index])
        row.extend(extras)
        rows[index] = ET.tostring(row, encoding="unicode", short_empty_elements=False)
    term = re.search(
        r'<UIScrollableList id\s*=\s*"OptionsList_Display"[^>]*>', text
    ).group()
    # Graphics uses a non-interactive UIHeader and 12 visible slots.
    # Append the whole section after the last stock row. Do not split or
    # re-create the subtitle controls, even when console rows are hidden.
    end = text.index("</UIScrollableList>", text.index(term))
    text = text[:end] + "".join(rows) + text[end:]
    text = text.replace(
        term,
        term[:-1]
        + ' SubHeaders="true" MaxHeight="12">'
        + '<onshow expr="OptionsLayer.ReticleDisplayShown()"></onshow>'
        + '<onfocused expr="OptionsLayer.ReticleDisplayOpened()"></onfocused>'
        + '<onhide expr="OptionsLayer.ReticleDisplayClosed()"></onhide>'
        + f'<onhide expr="Exit({STRIP})"></onhide>',
    )
    # A fresh list movie starts at zero. Do not carry the prior movie's
    # scrolled selection into its replacement. Use the same SetSelection
    # action as the game's MP_TitleGroupXp UIScrollableList. Do this
    # outside active editing and never during a defaults confirmation.
    home = "SetSelection(OptionsList_Display,0)"
    text = before(text, '<onfocused expr="show(OptionsList_Display)">',
                  f'<onfocused expr="{home}"></onfocused>')
    leave = re.search(r'<action\s+expr="unfocus\(OptionsList_Display\)"></action>', text).group()
    close = "OptionsLayer.ReticleDisplayClosed()"
    text = before(text, leave, f'<action expr="{close}"></action>')
    text = text.replace(leave, leave + f'<action expr="{home}"></action>')
    text = before(text, '<ondeactivate expr="Exit(Options_Header)">',
                  f'<ondeactivate expr="{close}"></ondeactivate>')
    strip = ET.fromstring(
        re.search(
            r'<UIPromptStrip id="Options_Prompts".*?</UIPromptStrip>', text, re.S
        ).group()
    )
    strip.set("id", STRIP)
    for child in strip:
        child.attrib.pop("id", None)
    reset = ET.SubElement(
        strip, "UIButton", icon="{@KEYBINDINGS.RESTORE}", text="RESTORE_DEFAULTS"
    )
    transition = ET.SubElement(
        reset, "transition", event="@KEYBINDINGS.RESTORE*RELEASED", consume="true"
    )
    ET.SubElement(transition, "action", expr="OptionsLayer.ReticleResetRequest()")
    ET.SubElement(transition, "action", expr="Enter(ReticleConfirmDefaults)")
    box = ET.Element(
        "UIMessageBox", id="ReticleConfirmDefaults", **{"class": "UIMessageBox"}
    )
    for param, value in [
        ("title", "Common_Confirm"),
        ("description", "ReticleConfirmText"),
        ("priority", "1"),
    ]:
        ET.SubElement(box, "data", name=param, expr=value)
    ET.SubElement(box, "onactivate", expr="OptionsLayer.ReticleResetDialog()")
    ET.SubElement(box, "ondeactivate", expr="OptionsLayer.ReticleResetCancel()")
    ET.SubElement(box, "onhide", expr="OptionsLayer.ReticleResetCancel()")
    prompts = ET.SubElement(box, "UIPromptStrip")
    for action, key in [("ACCEPT", "Common_Yes"), ("CANCEL", "Common_No")]:
        button = ET.SubElement(
            prompts, "UIButton", icon="{@UI." + action + "}", text=key
        )
        tr = ET.SubElement(
            button, "transition", event="@UI." + action + "*RELEASED", consume="true"
        )
        if action == "ACCEPT":
            ET.SubElement(tr, "action", expr="OptionsLayer.ReticleResetYes()")
            ET.SubElement(tr, "action", expr="OptionsLayer.ReticleRestoreDefaults()")
        else:
            ET.SubElement(tr, "action", expr="OptionsLayer.ReticleResetCancel()")
        ET.SubElement(tr, "action", expr="Exit(ReticleConfirmDefaults)")
        ET.SubElement(tr, "action", expr="OptionsLayer.ReticleResetReturn()")
    text = before(
        text,
        '<UIMessageBox id="GraphicsOptions_ConfirmChanges"',
        ET.tostring(box, encoding="unicode", short_empty_elements=False),
    )
    text = before(
        text,
        '<UIPromptStrip id="Options_Main_Prompts"',
        ET.tostring(strip, encoding="unicode", short_empty_elements=False),
    )
    # Whitespace and XML comments have no effect on the menu. Recover their
    # compressed space and pad after the root to keep both retail lengths.
    before_trim = ET.fromstring(text)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"(?m)^[ \t]+(?=<)", "", text)
    text = re.sub(r">\s+<", "><", text)
    result = text.encode("utf-8")
    if len(result) > len(source):
        raise ValueError("Menu does not fit the original asset")
    result += b" " * (len(source) - len(result))

    def shape(e):
        return (
            e.tag,
            e.attrib,
            (e.text or "").strip(),
            (e.tail or "").strip(),
            [shape(x) for x in e],
        )

    if shape(before_trim) != shape(ET.fromstring(result)):
        raise ValueError("Unexpected XML text changes")
    return result
