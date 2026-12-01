# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

This repo holds Xcode's built-in **Default (Light)** and **Default (Dark)** color themes, ported to Neovim and Ghostty. Every color comes from the `.xccolortheme` plists inside the installed Xcode.app. Never hand-pick a color when Xcode defines one.

## Commands

```sh
python3 -I scripts/extract.py                    # regenerate from /Applications/Xcode.app
python3 -I scripts/extract.py --xcode /path/to/Xcode-beta.app

# Validate the Ghostty themes (exit 0 = valid)
/Applications/Ghostty.app/Contents/MacOS/ghostty +validate-config --config-file="$PWD/ghostty/themes/Xcode Dark Default"

# Smoke-test the Neovim colorscheme with the repo on the runtimepath
nvim --headless -u NONE --cmd "set rtp^=$PWD" -c "colorscheme xcode-dark" -c q
```

There's no build step or test suite. `extract.py` uses only the Python standard library.

## Architecture

Data flows one way: **Xcode plist → `scripts/extract.py` → generated palettes → hand-written highlight mapping**.

- **Generated files. Don't hand-edit them; change `extract.py` and re-run it instead:** `palettes/*.json`, `lua/xcode-colors/palettes/{light,dark}.lua`, and `ghostty/themes/Xcode {Light,Dark} Default`.
- **Hand-written files:**
  - `lua/xcode-colors/init.lua` maps palette keys to highlight groups. It derives UI shades with `blend()` and sets the terminal colors.
  - `colors/xcode*.lua` are the entry points.
- **Palette keys:** `extract()` in `extract.py` defines one set of semantic names (`keyword`, `type_system`, `declaration_other`, …) from `xcode.syntax.*` and `DVT*` keys. The JSON, the Lua palettes and Ghostty all use these names. When you add a color, add it there first.
- **Two plist sources per variant:**
  - The `SourceEditor.framework` copy is the primary source.
  - The `DVTUserInterfaceKit.framework` copy has the same syntax colors but a green console prompt (`console_prompt_alt`). Neovim uses that green for diff/"ok" colors.
- **Find highlight:** The bright yellow find indicator (Find, force-click, jump to definition) isn't in the plists. It's AppKit's `NSColor.findHighlightColor`. `find_highlight()` queries it per appearance by running a short Swift script with the given Xcode's toolchain (`xcrun swift`). It's used for `IncSearch`/`CurSearch` and Ghostty's `search-selected-background`.
- **Alpha:** Xcode colors are `"r g b a"` sRGB floats, and some are translucent (plain text is 85% opaque). `flatten()` composites each one onto the theme background, so every output color is an opaque hex value.
- **ANSI palette:** Xcode defines no terminal colors. `ansi()` in `extract.py` derives the 16 colors from syntax colors. The slot-to-role mapping copies the `Term colors` from [lunacookies/vim-colors-xcode](https://github.com/lunacookies/vim-colors-xcode), which Ghostty's bundled Xcode themes also use. Both Ghostty and Neovim's `terminal_color_*` use it, through the generated `ansi` list.
- **Highlight roles:** `init.lua` follows lunacookies' choice of role per group (e.g. `Identifier` = project variable, `Function`/`Type`/`Constant` = system colors), with values from the current Xcode palette. Where lunacookies uses a color Xcode doesn't define (its deep blue / yellow), use the closest Xcode field (`selection`, `warning`).
- **Xcode's own vs. system symbols:** Xcode colors project symbols differently from system/SDK symbols (`*_system` keys). In Neovim, this maps to the LSP semantic-token modifier `defaultLibrary` (`@lsp.typemod.*.defaultLibrary`).
- **Plugin groups:** Plugins ship `default = true` links to core groups, so get the core groups' roles right and let plugins inherit them. Override a plugin group only when its default link lands on the wrong role and fixing that core group would hurt its other users (e.g. `SnacksPickerDir` → `NonText`). Before changing a core group, check what else links to it.
- **Variant switching:** `colors/xcode.lua` follows `vim.o.background`, and Neovim re-sources it when `background` changes. `xcode-light` and `xcode-dark` force a variant.

## Gotchas

- Generated Lua palette keys that are Lua reserved words (such as `function`) must be emitted as `["function"]`; `lua_key()` handles this. In `init.lua`, access them as `p["function"]`.
- The Ghostty themes are named "Xcode {Light,Dark} Default" so they don't collide with Ghostty's own bundled Xcode themes.
