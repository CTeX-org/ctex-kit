#!/usr/bin/env bash
set -euo pipefail

# In PR reviews PWD is the proposed revision, not the trusted checkout.
github_dir=$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)
cd "$github_dir"
tl_version=2026
tl_bin="$RUNNER_TEMP/setup-texlive-action/$tl_version/bin/x86_64-linux"
font_cache="$GITHUB_WORKSPACE/.font-cache"
xecjk_font_cache="$GITHUB_WORKSPACE/.xecjk-font-cache"

sudo apt-get update -q
sudo apt-get install -y --no-install-recommends \
  fonts-freefont-ttf \
  fontconfig \
  ghostscript \
  imagemagick \
  poppler-utils \
  python3-yaml \
  shellcheck \
  unzip

# A reusable workflow can restore caches but its setup hook cannot use an
# Actions step. Run the pinned Linux installer bundle only on a cold runner.
if [[ ! -x "$tl_bin/tlmgr" ]]; then
  installer=$(mktemp -d "$RUNNER_TEMP/texlive-installer.XXXXXXXX")/index.mjs
  revision=eb78d21f41941476d9121e3a0abcab73265c876f
  checksum=562fc2c3503c2028864a6707affa92d614c0f40d308280978bf2ac41b1cee442
  curl -fsSL --retry 3 -o "$installer" \
    "https://raw.githubusercontent.com/TeX-Live/setup-texlive-action/$revision/dist/index.mjs"
  printf '%s  %s\n' "$checksum" "$installer" | sha256sum --check --status
  # Leave time for the other tools within the 20-minute setup budget.
  install_tl() {
    env INPUT_VERSION="$tl_version" INPUT_CACHE=false INPUT_TLCONTRIB=false \
      INPUT_UPDATE-ALL-PACKAGES=true INPUT_PACKAGES="$(<tl_packages)" \
      INPUT_REPOSITORY="https://$1/systems/texlive/tlnet" \
      timeout --kill-after=10s "$2" node "$installer"
  }
  install_tl ctan.math.illinois.edu 4m ||
    install_tl ftp.fau.de/ctan 4m ||
    install_tl mirror.ctan.org 6m
fi
"$tl_bin/tlmgr" version
echo "$tl_bin" >> "$GITHUB_PATH"
export PATH="$tl_bin:$PATH"
command -v l3build
command -v xelatex

# 字体：缓存未命中时下载并解出 TTC/TTF，命中时直接使用。
mkdir -p "$font_cache"
if [[ ! -f "$font_cache/.done" ]] || ! compgen -G "$font_cache/NotoSansCJK-*.ttc" >/dev/null ||
    ! compgen -G "$font_cache/NotoSerifCJK-*.ttc" >/dev/null; then
  (
    cd "$font_cache"
    while IFS= read -r url || [[ -n "$url" ]]; do
      url=${url%$'\r'}
      case "$url" in '' | '#'*) continue ;; esac
      curl --fail --location --remote-name "$url"
    done < "$github_dir/font-urls.txt"
    for archive in *OTC.zip; do
      unzip -ojd . "$archive" '*.ttc'
    done
    rm -f -- *.zip
    touch .done
  )
fi

mkdir -p "$xecjk_font_cache"
if [[ ! -f "$xecjk_font_cache/.done" || ! -f "$xecjk_font_cache/HanaMinB.ttf" ||
      ! -f "$xecjk_font_cache/NotoSansSymbols2-Regular.ttf" ]]; then
  (
    cd "$xecjk_font_cache"
    curl --fail --location --output HanaMinB.ttf \
      'https://github.com/googlefonts/chinese/raw/gh-pages/fonts/HanaMin/HanaMinB.ttf'
    curl --fail --location --remote-name \
      'https://github.com/notofonts/symbols/releases/download/NotoSansSymbols2-v2.008/NotoSansSymbols2-v2.008.zip'
    for archive in NotoSansSymbols2-*.zip; do
      unzip -ojd . "$archive" '*.ttf'
    done
    rm -f -- *.zip
    touch .done
  )
fi

shopt -s nullglob
sans_fonts=("$font_cache"/NotoSansCJK-*.ttc)
serif_fonts=("$font_cache"/NotoSerifCJK-*.ttc)
if (( ${#sans_fonts[@]} == 0 || ${#serif_fonts[@]} == 0 )); then
  echo '::error::CJK 字体缓存不完整。'
  exit 1
fi
for required in HanaMinB.ttf NotoSansSymbols2-Regular.ttf; do
  if [[ ! -f "$xecjk_font_cache/$required" ]]; then
    echo "::error::xeCJK 字体缓存缺少文件：$required"
    exit 1
  fi
done

sudo mkdir -p /usr/share/fonts/truetype
sudo cp -- "${sans_fonts[@]}" "${serif_fonts[@]}" /usr/share/fonts/truetype/
sudo cp -- "$xecjk_font_cache"/*.ttf /usr/share/fonts/truetype/

# 让 fontconfig 也能找到 TeX Live 自带的 OpenType 字体，供 MWE 直接按名调用。
# awk 读完全部输出再取值：本脚本带 pipefail，提前 exit 会让 tlmgr 收到 SIGPIPE。
tl_root=$(tlmgr conf \
  | awk -F= '/TEXMFDIST/ && !found {gsub(/^[ \t]+|[ \t]+$/,"",$2);value=$2;found=1} END{print value}')
if [[ -n "$tl_root" && -d "$tl_root/fonts/opentype" ]]; then
  sudo mkdir -p /etc/fonts/conf.d
  sudo tee /etc/fonts/conf.d/09-texlive-opentype.conf > /dev/null <<FONTCONFIG_EOF
<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <dir>${tl_root}/fonts/opentype</dir>
  <dir>${tl_root}/fonts/truetype</dir>
</fontconfig>
FONTCONFIG_EOF
else
  echo "::warning::TeX Live 字体目录不存在：$tl_root/fonts/opentype"
fi
fc-cache -f

# ImageMagick 7 的 magick 入口在 runner 上可能缺失，用 v6 子命令补一个等价入口。
compat_dir="$RUNNER_TEMP/ctex-kit-agent-tools/compat-bin"
mkdir -p "$compat_dir"
if ! command -v magick > /dev/null 2>&1; then
  cat > "$compat_dir/magick" <<'MAGICK_EOF'
#!/usr/bin/env bash
set -euo pipefail
case "${1:-}" in
  compare|composite|identify|mogrify|montage)
    command=$1
    shift
    exec "$command" "$@"
    ;;
  *)
    exec convert "$@"
    ;;
esac
MAGICK_EOF
  chmod +x "$compat_dir/magick"
fi
echo "$compat_dir" >> "$GITHUB_PATH"
export PATH="$compat_dir:$PATH"

# Agent 审查改动 workflow 的 PR 时需要 actionlint。
actionlint_dir="$RUNNER_TEMP/ctex-kit-agent-tools/actionlint-1.7.7"
mkdir -p "$actionlint_dir"
GOBIN="$actionlint_dir" go install github.com/rhysd/actionlint/cmd/actionlint@v1.7.7
echo "$actionlint_dir" >> "$GITHUB_PATH"
export PATH="$actionlint_dir:$PATH"

# ctex 手册的索引由 zhmakeindex 生成，缺它时 l3build doc 会在生成 PDF 之后失败。
# 安装方式与 _check-doc-package.yml、release.yml 保持一致。
zhmk_version=$(curl -fsSL \
  'https://api.github.com/repos/Liam0205/zhmakeindex/releases/latest' \
  | sed -n 's/.*"tag_name": *"\([^"]*\)".*/\1/p' | head -n 1)
if [[ -z "$zhmk_version" ]]; then
  echo '::error::无法取得 zhmakeindex 的最新版本号。'
  exit 1
fi
zhmk_url="https://github.com/Liam0205/zhmakeindex/releases/download/${zhmk_version}/zhmakeindex_${zhmk_version#v}_linux_amd64.tar.gz"
curl -fsSL "$zhmk_url" | sudo tar xz -C /usr/local/bin zhmakeindex

for tool in \
  actionlint fc-match gs kpsewhich l3build magick pdfcrop \
  pdffonts pdfimages pdfinfo pdftoppm pdftotext sha256sum \
  shellcheck texlua xdvipdfmx xelatex zhmakeindex; do
  command -v "$tool"
done
xelatex --version | head -n 1
l3build --version
magick -version | head -n 1
actionlint -version
# zhmakeindex 无参数运行时以非零码退出并打印用法，这里只确认它可执行。
zhmakeindex 2>&1 | head -n 1 || true
