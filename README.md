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
| `ghostty/themes/Xcode {Light,Dark} Default` | Ghostty themes (generated) |

`lua/xcode/init.lua` assigns the palette colors to Neovim highlight groups. You edit this file by hand.

## Neovim

Install it with [lazy.nvim](https://github.com/folke/lazy.nvim):

```lua
{
  "powersagitar/xcode-colors",
  main = "xcode",
  lazy = false,
  priority = 1000,
  opts = {
    transparent = false,
    italic_comments = false,
    terminal_colors = true,
  },
  config = function(_, opts)
    require("xcode").setup(opts)
    vim.cmd.colorscheme("xcode")
  end,
}
```

These keys are for lazy.nvim:

| Key | Meaning |
| --- | --- |
| `main` | The Lua module that lazy.nvim loads. It's `xcode`, which doesn't match the repo name `xcode-colors`. |
| `lazy = false` | Load the theme at startup instead of waiting for an event. |
| `priority = 1000` | Load it before other plugins, so their highlights build on the colorscheme. |
| `opts` | The table passed to `require("xcode").setup()`. |
| `config` | Runs after the plugin loads. It applies the options and then turns on the colorscheme. `setup()` only takes effect on the next `:colorscheme`, so it must come first. |

The options in `opts` are all optional:

| Option | Default | Effect |
| --- | --- | --- |
| `transparent` | `false` | Leaves the editor background unset, so the terminal background shows through. Floats and popups keep their background. |
| `italic_comments` | `false` | Shows comments in italics. Xcode doesn't use italics, so this is off by default. |
| `terminal_colors` | `true` | Sets the colors for Neovim's built-in terminal (`:terminal`), using the same 16 colors as the Ghostty theme. |

If you're fine with the defaults, you can leave out `opts` and replace `config` with a single line in your init: `vim.cmd.colorscheme("xcode")`.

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
theme = light:Xcode Light Default,dark:Xcode Dark Default
```

Xcode has no ANSI terminal colors, so the script builds the 16-color palette from Xcode's syntax colors. The mapping is in `ansi()` in `scripts/extract.py`. It follows the slot mapping of [lunacookies/vim-colors-xcode](https://github.com/lunacookies/vim-colors-xcode) (also used by Ghostty's bundled Xcode themes), filled with the current Xcode colors. For example, red is the string color, magenta is the keyword color, and green is the project-function color.
