#!/usr/bin/env python3
"""Generate the draft fontset files used to try out the tentative plan of
CTeX-org/ctex-kit#1129 in every engine:

  Song/Hei = Source Han Serif/Sans CN, Kai = LXGW WenKai GB Lite,
  Fangsong = Zhuque Fangsong.

Two variants are written: "draftotf" uses Adobe's official subset OTFs (CFF
outlines; no pdfLaTeX), "draftttf" uses TrueType conversions (pdfLaTeX works).
The definitions mirror ctex-fontset-fandol.def of ctex 2.6.5 and only swap the
font files. For testing only.
"""
import subprocess

FONTSET = r'''%% Draft fontset for CTeX-org/ctex-kit#1129: Source Han Serif/Sans CN (@EXT@)
%% + LXGW WenKai GB Lite + Zhuque Fangsong. It mirrors ctex-fontset-fandol.def
%% of ctex 2.6.5 and only swaps the font files. For testing only.
\ProvidesExplFile{ctex-fontset-@NAME@.def}{2026/11/29}{0.0}
  {Draft fonts definition for issue 1129 (CTEX)}
\ctex_fontset_case:nnnn
  {@PDFBRANCH@}
  {
@DVIBRANCH@
  }
  {
    @UPMAP@ { upserif }
      { SourceHanSerifCN-Regular.@EXT@ } { SourceHanSerifCN-Bold.@EXT@ }
    @UPMAP@ { upsans  }
      { SourceHanSansCN-Regular.@EXT@  } { SourceHanSansCN-Bold.@EXT@  }
    \ctex_set_upmap:nnn { upserifit } { LXGWWenKaiGBLite-Regular.ttf   } { }
    \ctex_set_upmap:nnn { upmono    } { LXGWZhuqueFangsong-Regular.ttf } { }
    \ctex_set_upfamily:nnn { zhsong } { upzhserif   } { upzhserifb }
    \ctex_set_upfamily:nnn { zhhei  } { upzhsans    } { upzhsansb  }
    \ctex_set_upfamily:nnn { zhfs   } { upzhmono    } {}
    \ctex_set_upfamily:nnn { zhkai  } { upzhserifit } {}
  }
  {
    \setCJKmainfont { SourceHanSerifCN-Regular.@EXT@ }
      [
        BoldFont   = SourceHanSerifCN-Bold.@EXT@,
        ItalicFont = LXGWWenKaiGBLite-Regular.ttf
      ]
    \setCJKsansfont { SourceHanSansCN-Regular.@EXT@ }
      [ BoldFont = SourceHanSansCN-Bold.@EXT@ ]
    \setCJKmonofont { LXGWZhuqueFangsong-Regular.ttf }
    \setCJKfamilyfont { zhsong } { SourceHanSerifCN-Regular.@EXT@ }
      [ BoldFont = SourceHanSerifCN-Bold.@EXT@ ]
    \setCJKfamilyfont { zhhei  } { SourceHanSansCN-Regular.@EXT@  }
      [ BoldFont = SourceHanSansCN-Bold.@EXT@  ]
    \setCJKfamilyfont { zhfs   } { LXGWZhuqueFangsong-Regular.ttf }
    \setCJKfamilyfont { zhkai  } { LXGWWenKaiGBLite-Regular.ttf   }
  }
\NewDocumentCommand \songti   { } { \CJKfamily { zhsong  } }
\NewDocumentCommand \heiti    { } { \CJKfamily { zhhei   } }
\NewDocumentCommand \fangsong { } { \CJKfamily { zhfs    } }
\NewDocumentCommand \kaishu   { } { \CJKfamily { zhkai   } }
'''

# The pdfTeX-engine branch (pdf mode and dvi mode share it in the lxgw fontset).
DVI = r'''    \ctex_file_input:n { ctexspa-@NAME@.def }
    \ctex_zhmap_case:nnn
      {
        \setCJKmainfont { SourceHanSerifCN-Regular.@EXT@ }
          [
            cmap       = UniGB-UTF16-H,
            BoldFont   = SourceHanSerifCN-Bold.@EXT@,
            ItalicFont = LXGWWenKaiGBLite-Regular.ttf
          ]
        \setCJKsansfont { SourceHanSansCN-Regular.@EXT@ }
          [ cmap = UniGB-UTF16-H, BoldFont = SourceHanSansCN-Bold.@EXT@ ]
        \setCJKmonofont { LXGWZhuqueFangsong-Regular.ttf }
          [ cmap = UniGB-UTF16-H ]
        \setCJKfamilyfont { zhsong } { SourceHanSerifCN-Regular.@EXT@ }
          [ cmap = UniGB-UTF16-H, BoldFont = SourceHanSerifCN-Bold.@EXT@ ]
        \setCJKfamilyfont { zhhei  } { SourceHanSansCN-Regular.@EXT@  }
          [ cmap = UniGB-UTF16-H, BoldFont = SourceHanSansCN-Bold.@EXT@  ]
        \setCJKfamilyfont { zhfs   } { LXGWZhuqueFangsong-Regular.ttf }
          [ cmap = UniGB-UTF16-H ]
        \setCJKfamilyfont { zhkai  } { LXGWWenKaiGBLite-Regular.ttf  }
          [ cmap = UniGB-UTF16-H ]
        \ctex_punct_set:n { @NAME@ }
        \ctex_punct_map_family:nn   { \CJKrmdefault         } { zhsong  }
        \ctex_punct_map_family:nn   { \CJKsfdefault         } { zhhei   }
        \ctex_punct_map_family:nn   { \CJKttdefault         } { zhfs    }
        \ctex_punct_map_bfseries:nn { \CJKrmdefault, zhsong } { zhsongb }
        \ctex_punct_map_bfseries:nn { \CJKsfdefault, zhhei  } { zhheib  }
        \ctex_punct_map_itshape:nn  { \CJKrmdefault         } { zhkai   }
      }
      {
        \ctex_load_zhmap:nnnn { rm } { zhhei } { zhfs } { @NAME@ }
        \ctex_punct_set:n { @NAME@ }
        \ctex_punct_map_family:nn   { \CJKrmdefault } { zhsong }
        \ctex_punct_map_bfseries:nn { \CJKrmdefault } { zhhei  }
        \ctex_punct_map_itshape:nn  { \CJKrmdefault } { zhkai  }
      }
      { \ctex_fontset_error:n { @NAME@ } }'''

# ctex-spa-macro takes a font name without extension and looks for <name>.otf
# before <name>.ttf, so the two variants must be measured in separate
# directories (see README.md).
MAKESPA = r'''\input ctex-spa-macro %
\MAKESPA {ctexspa-@NAME@.def}
  {
    {@NAME@zhsong}  {SourceHanSerifCN-Regular} ,
    {@NAME@zhsongb} {SourceHanSerifCN-Bold} ,
    {@NAME@zhhei}   {SourceHanSansCN-Regular} ,
    {@NAME@zhheib}  {SourceHanSansCN-Bold} ,
    {@NAME@zhfs}    {LXGWZhuqueFangsong-Regular} ,
    {@NAME@zhkai}   {LXGWWenKaiGBLite-Regular} ,
  }
\primitive\end
'''


def fill(text, name, ext):
    # Adobe's subset OTFs are CID-keyed with the Adobe-Identity collection, so
    # dvipdfmx rejects the UniGB-UTF16 CMaps; use the "unicode" map as the
    # ubuntu fontset does for Noto CJK. The TrueType conversions take UniGB.
    upmap = r"\ctex_set_upmap_unicode:nnn" if ext == "otf" else r"\ctex_set_upmap:nnn"
    return text.replace("@UPMAP@", upmap).replace("@NAME@", name).replace("@EXT@", ext)


lxgw_map = open(subprocess.run(["kpsewhich", "ctex-zhmap-lxgw.tex"], capture_output=True,
                               text=True, check=True).stdout.strip()).read()

for name, ext in (("draftotf", "otf"), ("draftttf", "ttf")):
    # pdfLaTeX (pdf output): CFF OpenType cannot be embedded by pdfTeX.
    pdf = r" \ctex_fontset_error:n { @NAME@ } " if ext == "otf" else "\n" + DVI + "\n  "
    text = FONTSET.replace("@PDFBRANCH@", pdf).replace("@DVIBRANCH@", DVI)
    with open(f"ctex-fontset-{name}.def", "w") as f:
        f.write(fill(text, name, ext))
    # Map file for pdfTeX and dvipdfmx, derived from the one in lxgw-fonts.
    cmap = "unicode" if ext == "otf" else "UniGB-UTF16-H"
    zhmap = (lxgw_map.replace("UniGB-UTF16-H LXGWNeoZhiSong.ttf", f"{cmap} SourceHanSerifCN-Regular.{ext}")
                     .replace("UniGB-UTF16-H LXGWNeoXiHei.ttf", f"{cmap} SourceHanSansCN-Regular.{ext}")
                     .replace("LXGWNeoZhiSong.ttf", f"SourceHanSerifCN-Regular.{ext}")
                     .replace("LXGWNeoXiHei.ttf", f"SourceHanSansCN-Regular.{ext}")
                     .replace("ctex-zhmap-lxgw", f"ctex-zhmap-{name}")
                     .replace(r"\LXGWFileDate\space \LXGWFileVersion\space lxgw font map loader",
                              "2026/11/29 v0.0 draft font map loader"))
    assert "LXGWFile" not in zhmap
    with open(f"ctex-zhmap-{name}.tex", "w") as f:
        f.write(zhmap)
    with open(f"make-spa-{name}.tex", "w") as f:
        f.write(fill(MAKESPA, name, ext))
    print("wrote", name)
