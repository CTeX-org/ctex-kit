module = "zhmetrics-uptex"

packtdszip = true

unpackexe    = "texlua"
unpackfiles  = {"makemetrics.lua"}
sourcefiles  = {"makemetrics.lua", "upzhm-h.pl", "upzhm-v.pl", "upzh*fonts.tex"}
installfiles = {"upzh*fonts.tex", "*.tfm", "*.vf"}
textfiles    = { }
docfiles     = {"README.md", "upzhfandolfonts-test.tex"}

typesetfiles = {"upzhyinshuifonts-test.tex"}
typesetexe   = "uplatex"
typesetopts  = "-interaction=nonstopmode -halt-on-error"

-- doc can continue after a failed unpack. Never use installed metrics in their place.
function docinit_hook()
  for _, direction in ipairs({"h", "v"}) do
    for _, family in ipairs({"serif", "serifit", "serifb", "sans", "sansb", "mono"}) do
      local name = family .. "-" .. direction
      for _, file in ipairs({"upzh" .. name .. ".tfm", "upzh" .. name .. ".vf", "up" .. name .. ".tfm"}) do
        if not fileexists(unpackdir .. "/" .. file) then
          print(" ! Missing generated metric: " .. file)
          return 1
        end
      end
    end
  end
  -- TeX and dvipdfmx search for metrics separately from TEXINPUTS.
  for _, glob in ipairs({"*.tfm", "*.vf"}) do
    local status = cp(glob, unpackdir, typesetdir)
    if status ~= 0 then return status end
  end
  return 0
end

function typeset(file, dir, cmd)
  local status = tex(file, dir, cmd)
  if status ~= 0 then return status end
  return run(dir, "dvipdfmx " .. jobname(file))
end

tdslocations = {
  "fonts/tfm/public/zhmetrics-uptex/*.tfm",
  "fonts/vf/public/zhmetrics-uptex/*.vf",
  "tex/uptex/zhmetrics-uptex/upzhfandolfonts.tex",
  "tex/uptex/zhmetrics-uptex/upzhyinshuifonts.tex",
  "source/fonts/zhmetrics-uptex/makemetrics.lua",
  "source/fonts/zhmetrics-uptex/upzhm-h.pl",
  "source/fonts/zhmetrics-uptex/upzhm-v.pl",
  "doc/fonts/zhmetrics-uptex/README.md",
  "doc/fonts/zhmetrics-uptex/upzhfandolfonts-test.tex",
  "doc/fonts/zhmetrics-uptex/upzhyinshuifonts-test.tex",
  "doc/fonts/zhmetrics-uptex/upzhyinshuifonts-test.pdf",
}
