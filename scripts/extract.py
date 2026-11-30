#!/usr/bin/env python3
"""Extract Xcode's Default (Light/Dark) color themes and generate Neovim and
Ghostty themes from them.

Usage:
    python3 scripts/extract.py [--xcode /Applications/Xcode.app]

Outputs (relative to the repo root):
    palettes/xcode-{light,dark}.json       raw extracted palette (hex, sRGB)
    lua/xcode-colors/palettes/{light,dark}.lua    Neovim palette modules
    ghostty/themes/Xcode {Light,Dark} Default
"""

from __future__ import annotations

import argparse
import json
import plistlib
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VARIANTS = ("light", "dark")

# The SourceEditor copy is what the modern editor uses; the DVTUserInterfaceKit
# copy carries the same syntax colors but a different console prompt color
# (green), which we borrow for the terminal palette.
SOURCE_EDITOR = "Contents/SharedFrameworks/SourceEditor.framework/Versions/A/Resources"
DVT_KIT = "Contents/SharedFrameworks/DVTUserInterfaceKit.framework/Versions/A/Resources/FontAndColorThemes"


# --------------------------------------------------------------------------- #
# color helpers
# --------------------------------------------------------------------------- #
def parse(s: str) -> tuple[float, float, float, float]:
    r, g, b, a = (float(x) for x in s.split())
    return r, g, b, a


def to_hex(rgb) -> str:
    return "#" + "".join(f"{round(max(0.0, min(1.0, c)) * 255):02x}" for c in rgb[:3])


def flatten(color: str, bg: str) -> str:
    """Composite an 'r g b a' color over an opaque background, return hex."""
    r, g, b, a = parse(color)
    br, bgc, bb, _ = parse(bg)
    return to_hex((r * a + br * (1 - a), g * a + bgc * (1 - a), b * a + bb * (1 - a)))


# --------------------------------------------------------------------------- #
# extraction
# --------------------------------------------------------------------------- #
def load_theme(xcode: Path, variant: str) -> tuple[dict, dict]:
    name = f"Default ({variant.capitalize()}).xccolortheme"
    with open(xcode / SOURCE_EDITOR / name, "rb") as f:
        se = plistlib.load(f)
    with open(xcode / DVT_KIT / name, "rb") as f:
        dvt = plistlib.load(f)
    return se, dvt


# Xcode's bright yellow find indicator (Find, force-click, jump to definition)
# isn't in the theme plists; it's AppKit's NSColor.findHighlightColor, queried
# per appearance with the given Xcode's Swift toolchain.
FIND_HIGHLIGHT_SWIFT = """
import AppKit
let name: NSAppearance.Name = CommandLine.arguments[1] == "dark" ? .darkAqua : .aqua
NSAppearance(named: name)!.performAsCurrentDrawingAppearance {
    let c = NSColor.findHighlightColor.usingColorSpace(.sRGB)!
    print(c.redComponent, c.greenComponent, c.blueComponent, c.alphaComponent)
}
"""


def find_highlight(xcode: Path, variant: str) -> str:
    out = subprocess.run(
        ["xcrun", "swift", "-", variant], input=FIND_HIGHLIGHT_SWIFT,
        capture_output=True, text=True, check=True,
        env={"PATH": "/usr/bin:/bin", "DEVELOPER_DIR": str(xcode / "Contents/Developer")},
    )
    return out.stdout.strip()


def extract(xcode: Path, variant: str) -> dict:
    se, dvt = load_theme(xcode, variant)
    bg = se["DVTSourceTextBackground"]
    syn = se["DVTSourceTextSyntaxColors"]

    def c(key: str) -> str:
        return flatten(se[key], bg)

    def s(key: str) -> str:
        return flatten(syn[f"xcode.syntax.{key}"], bg)

    return {
        # editor chrome
        "bg": to_hex(parse(bg)),
        "fg": s("plain"),
        "cursor": c("DVTSourceTextInsertionPointColor"),
        "selection": c("DVTSourceTextSelectionColor"),
        "cursorline": c("DVTSourceTextCurrentLineHighlightColor"),
        "invisibles": c("DVTSourceTextInvisiblesColor"),
        "markup_bg": c("DVTMarkupTextBackgroundColor"),
        "markup_border": c("DVTMarkupTextBorderColor"),
        "link": c("DVTMarkupTextLinkColor"),
        "markup_inline_code": c("DVTMarkupTextInlineCodeColor"),
        "instruction_pointer": c("DVTDebuggerInstructionPointerColor"),
        "find_highlight": flatten(find_highlight(xcode, variant), bg),
        "console_prompt": c("DVTConsoleDebuggerPromptTextColor"),
        "console_prompt_alt": flatten(dvt["DVTConsoleDebuggerPromptTextColor"], bg),
        # scrollbar markers (diagnostics / diff)
        "error": c("DVTScrollbarMarkerErrorColor"),
        "warning": c("DVTScrollbarMarkerWarningColor"),
        "analyzer": c("DVTScrollbarMarkerAnalyzerColor"),
        "runtime_issue": c("DVTScrollbarMarkerRuntimeIssueColor"),
        "breakpoint": c("DVTScrollbarMarkerBreakpointColor"),
        "diff": c("DVTScrollbarMarkerDiffColor"),
        "diff_conflict": c("DVTScrollbarMarkerDiffConflictColor"),
        # syntax
        "attribute": s("attribute"),
        "character": s("character"),
        "comment": s("comment"),
        "comment_doc": s("comment.doc"),
        "comment_doc_keyword": s("comment.doc.keyword"),
        "declaration_other": s("declaration.other"),
        "declaration_type": s("declaration.type"),
        "class": s("identifier.class"),
        "class_system": s("identifier.class.system"),
        "constant": s("identifier.constant"),
        "constant_system": s("identifier.constant.system"),
        "function": s("identifier.function"),
        "function_system": s("identifier.function.system"),
        "macro": s("identifier.macro"),
        "macro_system": s("identifier.macro.system"),
        "type": s("identifier.type"),
        "type_system": s("identifier.type.system"),
        "variable": s("identifier.variable"),
        "variable_system": s("identifier.variable.system"),
        "keyword": s("keyword"),
        "mark": s("mark"),
        "markup_aside": s("markup.aside.kind"),
        "markup_code": s("markup.code"),
        "number": s("number"),
        "preprocessor": s("preprocessor"),
        "string": s("string"),
        "url": s("url"),
    }


def xcode_version(xcode: Path) -> str:
    try:
        out = subprocess.run(
            ["defaults", "read", str(xcode / "Contents/Info.plist"), "CFBundleShortVersionString"],
            capture_output=True, text=True, check=True,
        )
        return out.stdout.strip()
    except Exception:
        return "unknown"


# --------------------------------------------------------------------------- #
# ANSI palette for terminals (Xcode has no ANSI colors; derive from syntax)
# --------------------------------------------------------------------------- #
def ansi(p: dict, variant: str) -> list[str]:
    """Slot -> role mapping follows lunacookies/vim-colors-xcode's `Term colors`
    (which Ghostty's bundled "Xcode Dark/Light" themes also use); the values
    are this Xcode's colors for those roles."""
    return [
        # 0-7 normal
        p["markup_border"] if variant == "dark" else p["selection"],  # black
        p["string"],                # red
        p["function"],              # green: project functions (teal)
        p["number"] if variant == "dark" else p["preprocessor"],  # yellow (light: brown)
        p["declaration_other"],     # blue
        p["keyword"],               # magenta
        p["function_system"],       # cyan: system functions (purple)
        p["fg"],                    # white
        # 8-15 bright
        p["comment"],               # bright black
        p["string"],                # bright red
        p["type"],                  # bright green: project types (light teal)
        p["preprocessor"],          # bright yellow (orange / brown)
        p["declaration_type"],      # bright blue
        p["keyword"],               # bright magenta
        p["type_system"],           # bright cyan: system types (light purple)
        p["fg"],                    # bright white
    ]


# --------------------------------------------------------------------------- #
# writers
# --------------------------------------------------------------------------- #
HEADER = "Generated by scripts/extract.py from Xcode {ver} 'Default ({V})'. Do not edit."


def write_json(p: dict, variant: str, ver: str) -> None:
    out = ROOT / "palettes" / f"xcode-{variant}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({"xcode_version": ver, "variant": variant, "colors": p}, indent=2) + "\n")


LUA_KEYWORDS = {
    "and", "break", "do", "else", "elseif", "end", "false", "for", "function", "goto", "if",
    "in", "local", "nil", "not", "or", "repeat", "return", "then", "true", "until", "while",
}


def lua_key(k: str) -> str:
    return f'["{k}"]' if k in LUA_KEYWORDS else k


def write_lua(p: dict, variant: str, ver: str) -> None:
    out = ROOT / "lua" / "xcode-colors" / "palettes" / f"{variant}.lua"
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"-- {HEADER.format(ver=ver, V=variant.capitalize())}", "return {"]
    lines += [f'  {lua_key(k)} = "{v}",' for k, v in p.items()]
    lines.append("  ansi = {")
    lines += [f'    "{v}",' for v in ansi(p, variant)]
    lines.append("  },")
    lines.append("}")
    out.write_text("\n".join(lines) + "\n")


def write_ghostty(p: dict, variant: str, ver: str) -> None:
    out = ROOT / "ghostty" / "themes" / f"Xcode {variant.capitalize()} Default"
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = [f"# {HEADER.format(ver=ver, V=variant.capitalize())}"]
    lines += [f"palette = {i}={c}" for i, c in enumerate(ansi(p, variant))]
    lines += [
        f"background = {p['bg']}",
        f"foreground = {p['fg']}",
        f"cursor-color = {p['cursor']}",
        f"cursor-text = {p['bg']}",
        f"selection-background = {p['selection']}",
        f"selection-foreground = {p['fg']}",
        f"search-background = {p['markup_border']}",
        f"search-foreground = {p['fg']}",
        f"search-selected-background = {p['find_highlight']}",
        f"search-selected-foreground = {p['bg'] if variant == 'dark' else p['fg']}",
    ]
    out.write_text("\n".join(lines) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--xcode", type=Path, default=Path("/Applications/Xcode.app"))
    args = ap.parse_args()

    ver = xcode_version(args.xcode)
    for v in VARIANTS:
        p = extract(args.xcode, v)
        write_json(p, v, ver)
        write_lua(p, v, ver)
        write_ghostty(p, v, ver)
        print(f"Xcode {ver} Default ({v.capitalize()}): {len(p)} colors extracted")


if __name__ == "__main__":
    main()
