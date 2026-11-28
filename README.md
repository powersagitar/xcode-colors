# xcode-colors

Xcode's **Default (Light)** and **Default (Dark)** color themes, extracted straight from Xcode and turned into themes for Neovim and Ghostty.

The current files come from **Xcode 27.2**.

## Regenerate

```sh
python3 scripts/extract.py                       # uses /Applications/Xcode.app
python3 scripts/extract.py --xcode /path/to/Xcode-beta.app
```

The script reads the `.xccolortheme` plists from `SourceEditor.framework`. Colors with transparency (for example, plain text at 85% opacity) are blended onto the background, so every output color is a solid sRGB hex value. It writes these files:

| Output | Purpose |
| --- | --- |
| `palettes/xcode-{light,dark}.json` | Raw extracted palette |
| `lua/xcode/palettes/{light,dark}.lua` | Neovim palettes (generated) |
| `ghostty/themes/Xcode Default {Light,Dark}` | Ghostty themes (generated) |

`lua/xcode/init.lua` assigns the palette colors to Neovim highlight groups. You edit this file by hand.

## Neovim

Install it like any plugin (lazy.nvim example):

```lua
{ "powersagitar/xcode-colors", priority = 1000, config = function()
  require("xcode").setup({ transparent = false, italic_comments = false, terminal_colors = true })
  vim.cmd.colorscheme("xcode")
end }
```

- `colorscheme xcode` uses the `background` setting, and `:set background=light|dark` switches between the variants.
- `colorscheme xcode-light` or `colorscheme xcode-dark` always loads that variant.

It covers the built-in UI, legacy syntax, Tree-sitter, LSP semantic tokens (Xcode's distinction between your own and system symbols is mapped to `defaultLibrary`), diagnostics, diffs, and a few common plugins.

## Ghostty

Copy the themes into Ghostty's themes directory:

```sh
mkdir -p ~/.config/ghostty/themes
cp ghostty/themes/* ~/.config/ghostty/themes/
```

Then put this in `~/.config/ghostty/config` so the theme follows the macOS appearance:

```
theme = light:Xcode Default Light,dark:Xcode Default Dark
```

Xcode has no ANSI terminal colors, so the script builds the 16-color palette from Xcode's syntax colors. The mapping is in `ansi()` in `scripts/extract.py`. For example, red is the string color, magenta is the keyword color, and green is Xcode's console prompt color.
