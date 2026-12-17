-- env 读取小工具: GH Actions `env: X: ${{ inputs.x }}` 在 input 留空时
-- 会注入空串 "", 而 `os.getenv("X") or fallback` 把空串当 truthy, 不会
-- 走 fallback. 这里把 nil 和 "" 一并视为未设置, 让 uploadconfig 的
-- `opts.note or ctex_kit_env_or_nil("CTAN_NOTE")` 在空 input 时跳过.
function ctex_kit_env_or_nil(name)
  local v = os.getenv(name)
  if v == nil or v == "" then return nil end
  return v
end

-- 构造 l3build uploadconfig 表. 仓库公共字段固定写在这里, 各包传 opts 覆写
-- pkg / version / author / summary / description / ctanPath 等差异字段.
--
-- 注意: uploader / email / note 留空 (从环境变量读), 由 release-ctan-upload.yml
-- workflow 用 `CTAN_UPLOADER=... CTAN_EMAIL=... CTAN_NOTE=... l3build upload`
-- 注入, 避免把任何个人 email / 临时备注落到 git 里. l3build CLI 只支持
-- --email 覆盖, 不支持 --uploader / --note, 所以走 env 是最通用的办法
-- (本地 / CI 同一套).
function ctex_kit_uploadconfig(opts)
  return {
    pkg               = opts.pkg,
    version           = opts.version,
    author            = opts.author,
    uploader          = opts.uploader     or os.getenv("CTAN_UPLOADER"),
    email             = opts.email        or os.getenv("CTAN_EMAIL"),
    -- CTAN reviewer 内部备注 (≤4096 字符). l3build CLI 不暴露 note 参数,
    -- 仅认 uploadconfig.note / note_file. 走 env 与 uploader/email 一致,
    -- 避免把临时备注写进 build.lua. release-ctan-upload.yml 用 workflow
    -- input 注入 CTAN_NOTE; 本地跑 l3build upload 也是同一套.
    -- CTAN_NOTE 留空 (workflow input 默认值) 时 GH Actions 会注入空串,
    -- 需显式过滤为 nil — 否则 l3build 会把空 note 字段提交给 CTAN.
    note              = opts.note         or ctex_kit_env_or_nil("CTAN_NOTE"),
    license           = opts.license       or "lppl1.3c",
    summary           = opts.summary,
    description       = opts.description,
    topic             = opts.topic         or { "chinese" },
    ctanPath          = opts.ctanPath,
    -- home 字段刻意不设默认值: 默认 home 会与 repository 同为
    -- https://github.com/CTeX-org/ctex-kit, CTAN 对同一包内重复 URL 会
    -- 自动去重并在每次上传回执里提示 "I omitted the identical URL for
    -- 'Home'. (Mind that we wish to use each URL only once.)". 留空 ⟹
    -- l3build ctan_field 跳过 home, CTAN 上 source repository 链接已涵盖
    -- 同一 URL 的导航需求 (见 #914).
    home              = opts.home,
    bugtracker        = opts.bugtracker
                      or "https://github.com/CTeX-org/ctex-kit/issues",
    support           = opts.support
                      or "https://github.com/CTeX-org/ctex-kit/issues",
    repository        = opts.repository
                      or "https://github.com/CTeX-org/ctex-kit",
    development       = opts.development
                      or "https://github.com/CTeX-org",
    announcement_file = opts.announcement_file or "announcement.md",
    update            = (opts.update ~= nil) and opts.update or true,
  }
end
