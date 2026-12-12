"""Edit the native Display controls in the owned PC options resource."""

import re
from xml.etree import ElementTree as ET

SIZE = "DisplayOption_ReticleSize"
OPACITY = "DisplayOption_ReticleOpacity"
STYLE = "DisplayOption_ReticleStyle"
COLOR = "DisplayOption_ReticleColor"
LABELS = {
    STYLE: "Reticle Style",
    COLOR: "Reticle Color",
    "ReticleSection": "Aiming Reticle",
    "ReticleHudSection": "HUD",
    SIZE: "Reticle Size",
    OPACITY: "Reticle Opacity",
    "ReticleConfirmText": "Restore all aiming reticle settings?",
}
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
    for identifier, action, increment in (
        (STYLE, "ReticleStyleChanged", "1.0"),
        (COLOR, "ReticleColorChanged", "0.25"),
        (SIZE, "ReticleSizeChanged", "0.05"),
        (OPACITY, "ReticleOpacityChanged", "0.05"),
    ):
        rows.append(f'''<UIList horizontal="true" scrollable="false" allowInput="false">

<onfocused expr="Exit(Options_Prompts)"></onfocused>
<onfocused expr="Enter({STRIP})"></onfocused>
<onfocused expr="focus({identifier})"></onfocused>
<onunfocused expr="OptionsLayer.ReticleCommit()"></onunfocused>
<onunfocused expr="Exit({STRIP})"></onunfocused>
<onunfocused expr="Enter(Options_Prompts)"></onunfocused>
<UILabel id="{identifier}Label" text="{identifier}"></UILabel>
<UIProgressBar id="{identifier}" maximum="1.0" minimum="0.0" increment="{increment}" sendValue="true">
<onfocused expr="OptionsLayer.ReticleFocus()"></onfocused>
<onunfocused expr="OptionsLayer.ReticleBlur()"></onunfocused>
<onchanged expr="OptionsLayer.{action}()"></onchanged>
</UIProgressBar></UIList>
''')
    term = re.search(
        r'<UIScrollableList id\s*=\s*"OptionsList_Display"[^>]*>', text
    ).group()
    # Use the 12 rows of the sectioned Graphics menu. Scrolling a 14-row
    # sectioned menu crashes on PC. Keep the controls inside the
    # intersection of the first and last viewport, even before PC filtering.
    # Kill Effect sits immediately above it. Give the following HUD options
    # their own header so they cannot look like reticle controls.
    rows.append(rows[0].replace("ReticleSection", "ReticleHudSection"))
    subtitles = text.index('<UILabel text="DisplayOption_Subtitles">', text.index(term))
    end = text.rindex("<UIList ", text.index(term), subtitles)
    text = text[:end] + "".join(rows) + text[end:]
    text = text.replace(
        term,
        term[:-1]
        + ' SubHeaders="true" MaxHeight="12">'
        + '<onshow expr="OptionsLayer.ReticleDisplayOpened()"></onshow>'
        + '<onhide expr="OptionsLayer.ReticleCommit()"></onhide>'
        + f'<onhide expr="Exit({STRIP})"></onhide>',
    )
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
    prompts = ET.SubElement(box, "UIPromptStrip")
    for action, key in [("ACCEPT", "Common_Yes"), ("CANCEL", "Common_No")]:
        button = ET.SubElement(
            prompts, "UIButton", icon="{@UI." + action + "}", text=key
        )
        tr = ET.SubElement(
            button, "transition", event="@UI." + action + "*RELEASED", consume="true"
        )
        if action == "ACCEPT":
            ET.SubElement(tr, "action", expr="OptionsLayer.ReticleRestoreDefaults()")
        ET.SubElement(tr, "action", expr="Exit(ReticleConfirmDefaults)")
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
