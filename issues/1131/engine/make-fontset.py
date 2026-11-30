#!/usr/bin/env python3
"""Generate the experimental fontset "yinshui" used to try out the Yinshui
fonts of CTeX-org/ctex-kit#1129 in every engine:

  Song = Yinshui Song, Hei = Yinshui Hei, Kai = Yinshui WenKai,
  Fangsong = Yinshui ZhuqueFang.

The definition mirrors ctex-fontset-fandol.def of ctex 2.6.5 and only swaps
the font files. All six fonts have TrueType outlines, so pdfLaTeX is supported
as well. For testing only; it is not the final ctex fontset.
"""
import subprocess

FONTSET = r'''%% Experimental fontset for CTeX-org/ctex-kit#1129: the Yinshui fonts. It
%% mirrors ctex-fontset-fandol.def of ctex 2.6.5 and only swaps the font files.
%% For testing only.
\ProvidesExplFile{ctex-fontset-yinshui.def}{2026/11/30}{0.0}
  {Experimental Yinshui fonts definition for issue 1129 (CTEX)}
\ctex_fontset_case:nnnn
  {
@PDFTEX@
  }
  {
@PDFTEX@
  }
  {
    \ctex_set_upmap:nnn { upserif }
      { YinshuiSong-Regular.ttf } { YinshuiSong-Bold.ttf }
    \ctex_set_upmap:nnn { upsans  }
      { YinshuiHei-Regular.ttf  } { YinshuiHei-Bold.ttf  }
    \ctex_set_upmap:nnn { upserifit } { YinshuiWenKai-Regular.ttf     } { }
    \ctex_set_upmap:nnn { upmono    } { YinshuiZhuqueFang-Regular.ttf } { }
    \ctex_set_upfamily:nnn { zhsong } { upzhserif   } { upzhserifb }
    \ctex_set_upfamily:nnn { zhhei  } { upzhsans    } { upzhsansb  }
    \ctex_set_upfamily:nnn { zhfs   } { upzhmono    } {}
    \ctex_set_upfamily:nnn { zhkai  } { upzhserifit } {}
  }
  {
    \setCJKmainfont { YinshuiSong-Regular.ttf }
      [
        BoldFont   = YinshuiSong-Bold.ttf,
        ItalicFont = YinshuiWenKai-Regular.ttf
      ]
    \setCJKsansfont { YinshuiHei-Regular.ttf }
      [ BoldFont = YinshuiHei-Bold.ttf ]
    \setCJKmonofont { YinshuiZhuqueFang-Regular.ttf }
    \setCJKfamilyfont { zhsong } { YinshuiSong-Regular.ttf }
      [ BoldFont = YinshuiSong-Bold.ttf ]
    \setCJKfamilyfont { zhhei  } { YinshuiHei-Regular.ttf  }
      [ BoldFont = YinshuiHei-Bold.ttf  ]
    \setCJKfamilyfont { zhfs   } { YinshuiZhuqueFang-Regular.ttf }
    \setCJKfamilyfont { zhkai  } { YinshuiWenKai-Regular.ttf     }
  }
\NewDocumentCommand \songti   { } { \CJKfamily { zhsong  } }
\NewDocumentCommand \heiti    { } { \CJKfamily { zhhei   } }
\NewDocumentCommand \fangsong { } { \CJKfamily { zhfs    } }
\NewDocumentCommand \kaishu   { } { \CJKfamily { zhkai   } }
'''

# The pdfTeX-engine branch, shared by pdf output and dvi output.
PDFTEX = r'''    \ctex_file_input:n { ctexspa-yinshui.def }
    \ctex_zhmap_case:nnn
      {
        \setCJKmainfont { YinshuiSong-Regular.ttf }
          [
            cmap       = UniGB-UTF16-H,
            BoldFont   = YinshuiSong-Bold.ttf,
            ItalicFont = YinshuiWenKai-Regular.ttf
          ]
        \setCJKsansfont { YinshuiHei-Regular.ttf }
          [ cmap = UniGB-UTF16-H, BoldFont = YinshuiHei-Bold.ttf ]
        \setCJKmonofont { YinshuiZhuqueFang-Regular.ttf }
          [ cmap = UniGB-UTF16-H ]
        \setCJKfamilyfont { zhsong } { YinshuiSong-Regular.ttf }
          [ cmap = UniGB-UTF16-H, BoldFont = YinshuiSong-Bold.ttf ]
        \setCJKfamilyfont { zhhei  } { YinshuiHei-Regular.ttf  }
          [ cmap = UniGB-UTF16-H, BoldFont = YinshuiHei-Bold.ttf  ]
        \setCJKfamilyfont { zhfs   } { YinshuiZhuqueFang-Regular.ttf }
          [ cmap = UniGB-UTF16-H ]
        \setCJKfamilyfont { zhkai  } { YinshuiWenKai-Regular.ttf     }
          [ cmap = UniGB-UTF16-H ]
        \ctex_punct_set:n { yinshui }
        \ctex_punct_map_family:nn   { \CJKrmdefault         } { zhsong  }
        \ctex_punct_map_family:nn   { \CJKsfdefault         } { zhhei   }
        \ctex_punct_map_family:nn   { \CJKttdefault         } { zhfs    }
        \ctex_punct_map_bfseries:nn { \CJKrmdefault, zhsong } { zhsongb }
        \ctex_punct_map_bfseries:nn { \CJKsfdefault, zhhei  } { zhheib  }
        \ctex_punct_map_itshape:nn  { \CJKrmdefault         } { zhkai   }
      }
      {
        \ctex_load_zhmap:nnnn { rm } { zhhei } { zhfs } { yinshui }
        \ctex_punct_set:n { yinshui }
        \ctex_punct_map_family:nn   { \CJKrmdefault } { zhsong }
        \ctex_punct_map_bfseries:nn { \CJKrmdefault } { zhhei  }
        \ctex_punct_map_itshape:nn  { \CJKrmdefault } { zhkai  }
      }
      { \ctex_fontset_error:n { yinshui } }'''

# Map file for pdfTeX (\pdfmapline) and dvipdfmx (pdf:mapline), with the same
# TFM names and layout as the zhmap files that ship with ctex.
STYLES = (("song", "YinshuiSong-Regular.ttf"), ("kai", "YinshuiWenKai-Regular.ttf"),
          ("hei", "YinshuiHei-Regular.ttf"), ("fs", "YinshuiZhuqueFang-Regular.ttf"))


def map_lines():
    entries = [("gbk", STYLES[0][1], False)]
    entries += [(f"gbk{style}", font, False) for style, font in STYLES]
    entries += [("cyberb", STYLES[0][1], False)]
    entries += [(f"uni{style}", font, False) for style, font in STYLES]
    entries += [(f"gbk{style}sl", font, True) for style, font in STYLES]
    entries += [(f"uni{style}sl", font, True) for style, font in STYLES]
    pdftex, dvipdfmx = [], []
    for tfm, font, slanted in entries:
        encoding = "@Unicode@" if tfm.startswith(("uni", "cyberb")) else "@UGBK@"
        pdftex.append(f"  \\pdfmapline{{={tfm}{encoding} <{font}}}")
        dvipdfmx.append(f"\\special{{pdf:mapline {tfm}{encoding} UniGB-UTF16-H {font}{' -s .167' if slanted else ''}}}")
    return "\n".join(pdftex), "\n".join(dvipdfmx)


def zhmap():
    """Return the map file: the preamble of ctex's own Fandol map file, which
    sets the category codes and defines \\ifzhmappdf, followed by our map lines."""
    path = subprocess.run(["kpsewhich", "ctex-zhmap-fandol.tex"], capture_output=True, text=True, check=True).stdout.strip()
    with open(path) as f:
        lines = f.read().split("\n")
    start = next(i for i, line in enumerate(lines) if line.startswith("\\begingroup\\catcode61"))
    provides = next(i for i, line in enumerate(lines) if line.startswith("\\ProvidesFile{ctex-zhmap-fandol.tex}"))
    end = next(i for i, line in enumerate(lines) if "ctex@zhmap@endinput" in line and i > provides)
    pdftex, dvipdfmx = map_lines()
    return "\n".join(
        ["%% Experimental font map loader for CTeX-org/ctex-kit#1129: the Yinshui fonts.",
         "%% The preamble is taken from ctex-zhmap-fandol.tex of ctex. For testing only."]
        + lines[start:provides]
        + ["\\ProvidesFile{ctex-zhmap-yinshui.tex}%",
           "  [2026/11/30 v0.0 experimental Yinshui font map loader (CTEX)]",
           "\\ifzhmappdf", pdftex, "\\else", dvipdfmx, "\\fi"]
        + lines[end:end + 1]
        + ["\\endinput", ""]
    )


# ctex-spa-macro takes font names without extension.
MAKESPA = r'''\input ctex-spa-macro %
\MAKESPA {ctexspa-yinshui.def}
  {
    {yinshuizhsong}  {YinshuiSong-Regular} ,
    {yinshuizhsongb} {YinshuiSong-Bold} ,
    {yinshuizhhei}   {YinshuiHei-Regular} ,
    {yinshuizhheib}  {YinshuiHei-Bold} ,
    {yinshuizhfs}    {YinshuiZhuqueFang-Regular} ,
    {yinshuizhkai}   {YinshuiWenKai-Regular} ,
  }
\primitive\end
'''

with open("ctex-fontset-yinshui.def", "w") as f:
    f.write(FONTSET.replace("@PDFTEX@", PDFTEX))
with open("ctex-zhmap-yinshui.tex", "w") as f:
    f.write(zhmap())
with open("make-spa-yinshui.tex", "w") as f:
    f.write(MAKESPA)
print("wrote ctex-fontset-yinshui.def, ctex-zhmap-yinshui.tex and make-spa-yinshui.tex")
