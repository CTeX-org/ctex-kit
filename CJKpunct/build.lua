
module = "cjkpunct"
version = "4.8.5"
date = "2026/12/17"
tagfiles = {"CJKpunct.dtx"}

packtdszip = true

gitverfiles  = { }
sourcefiles  = {"CJKpunct.dtx", "CJKpunct.spa"}
unpackfiles  = {"CJKpunct.dtx"}
installfiles = {"CJKpunct.sty", "CJKpunct.spa"}
typesetfiles = {"CJKpunct.dtx"}
typesetsuppfiles = {"ctxdoc.cls"}
unpackexe    = "pdftex"
typesetexe   = "xelatex"

stdengine    = "pdftex"
checkengines = {"pdftex"}
checkruns    = 1


function doc_posthook()
  for _, i in pairs(typesetfiles) do
    local name = jobname(i)
    cp(name .. ".pdf", typesetdir, currentdir)
  end
end

function copyctan_posthook()
  local ctandir = ctandir .. "/" .. ctanpkg
  local docdir = tdsdir .. "/doc/" .. moduledir
  cp("examples", currentdir, ctandir)
  cp("examples", currentdir, docdir)
  cp("setpunct", currentdir, ctandir)
  cp("setpunct", currentdir, docdir)
end


dofile("../support/build-config.lua")

-- Keep the historical LaTeX version format and the release date in sync.
function update_tag(file, content)
  local function replace_line(name, value)
    local prefix = "\n\\def\\" .. name .. "{"
    local updated, count = content:gsub(prefix .. "[^{}\n]+}", prefix .. value .. "}")
    assert(count == 1, file .. ": expected one definition of " .. name)
    content = updated
  end
  replace_line("fileversion", version)
  replace_line("filedate", date)
  return content
end

uploadconfig = ctex_kit_uploadconfig {
  pkg         = module,
  version     = version,
  author      = "Linbo Zhang; Wenchang Sun; Qing Lee",
  summary     = "Adjust locations and kerning of CJK punctuation marks",
  description = "CJKpunct provides punctuation styles and font-specific spacing "
             .. "for documents using the CJK package.",
  topic       = {"japanese", "korean", "chinese"},
  license     = "lppl1.3",
  ctanPath    = "/language/chinese/cjkpunct",
}

