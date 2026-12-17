module = "zhmetrics-uptex"
version = "1.1"

tagfiles = {"README.md", "makemetrics.lua", "build-legacy.lua"}

function update_tag(file, content, tagname, tagdate)
  local target = (tagname or version):gsub("^v", "")
  assert(target:match("^%d+%.%d+[a-z]?$") or target:match("^%d+%.%d+%.%d+[a-z]?$"),
    "Invalid zhmetrics-uptex version")
  local result, count
  if file == "README.md" then
    result, count = content:gsub("\n%*%*(%d%d%d%d/%d%d/%d%d) Ver ([%d%.]+[a-z]?)%*%*\n",
      function(date, old)
        if old ~= target then date = tagdate:gsub("-", "/") end
        return "\n**" .. date .. " Ver " .. target .. "**\n"
      end)
  else
    result, count = content:gsub("\n%-%- zhmetrics%-uptex v[%d%.]+[a-z]?\n",
      "\n-- zhmetrics-uptex v" .. target .. "\n")
  end
  assert(count == 1, file .. ": expected one version line")
  return result
end

packtdszip = false

-- l3build stages the full installation before calling copyctan().
-- CTAN uses the same files under shorter paths, plus a top-level README.
function copyctan()
  local root = ctandir .. "/" .. ctanpkg
  local layout = {
    doc    = "doc/fonts/",
    source = "source/fonts/",
    tex    = "tex/uptex/",
    tfm    = "fonts/tfm/public/",
    vf     = "fonts/vf/public/",
  }
  for dir, prefix in pairs(layout) do
    local src = tdsdir .. "/" .. prefix .. module
    local dst = root .. "/" .. dir
    assert(direxists(src), "Missing TDS directory: " .. src)
    assert(mkdir(dst) == 0 and cp("*", src, dst) == 0, "Cannot populate " .. dst)
  end
  assert(fileexists(root .. "/doc/README.md") and cp("README.md", root .. "/doc", root) == 0,
    "Cannot copy the CTAN README")
end

unpackexe    = "texlua"
unpackfiles  = {"makemetrics.lua"}
sourcefiles  = {"makemetrics.lua", "upzhm-h.pl", "upzhm-v.pl", "upzh*fonts.tex"}
installfiles = {"upzh*fonts.tex", "*.tfm", "*.vf"}
textfiles    = { }
docfiles     = {"README.md", "CHANGELOG.md", "upzhfandolfonts-test.tex"}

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
  "doc/fonts/zhmetrics-uptex/CHANGELOG.md",
  "doc/fonts/zhmetrics-uptex/upzhfandolfonts-test.tex",
  "doc/fonts/zhmetrics-uptex/upzhyinshuifonts-test.tex",
  "doc/fonts/zhmetrics-uptex/upzhyinshuifonts-test.pdf",
}

-- Keep ordinary builds independent of the repository's release helpers.
if options.target == "upload" then
  dofile("../support/ctan-upload.lua")
  uploadconfig = ctex_kit_uploadconfig {
    pkg         = module,
    version     = version,
    author      = "Leo Liu",
    summary     = "Chinese font metrics for upTeX",
    description = "Chinese font metrics and virtual fonts for upTeX, with dvipdfmx "
               .. "mappings for horizontal and vertical typesetting using Yinshui or Fandol.",
    license     = "lppl1.3",
    topic       = {"font-supp-misc", "font-cjk", "chinese"},
    ctanPath    = "/fonts/zhmetrics-uptex",
  }
end
