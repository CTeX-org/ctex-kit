import subprocess, re, sys
def comps(png):
    out = subprocess.run(['magick', png, '-threshold', '50%', '-define', 'connected-components:verbose=true',
                          '-connected-components', '8', 'null:'], capture_output=True, text=True).stdout
    res = []
    for line in out.splitlines():
        m = re.match(r'\s*\d+: (\d+)x(\d+)\+(\d+)\+(\d+) \S+ (\d+) (\S+)', line)
        if not m: continue
        w, h, x, y, area = map(int, m.groups()[:5]); color = m.group(6)
        if 'gray(0)' in color or color in ('black', 'srgb(0,0,0)', 'gray(0%)'):
            res.append((x, y, w, h))
    return sorted(res)
rows = []
for v, label in (('before', '修改前 LuaLaTeX'), ('after', '修改后 LuaLaTeX'), ('xe', 'XeLaTeX')):
    for page, face in ((1, '宋体'), (2, '黑体'), (3, '粗宋')):
        c = comps(f'{v}/m-{page}.png')
        rule = c[0]; dots = c[1:]
        em = rule[2]; base = rule[1] + rule[3]
        assert len(dots) == 6, (v, page, c)
        lo = min((base - (d[1] + d[3])) / em for d in dots)
        hi = max((base - d[1]) / em for d in dots)
        gaps = [(dots[i + 1][0] - (dots[i][0] + dots[i][2])) / em for i in range(5)]
        adv = (dots[3][0] - dots[0][0]) / em
        print(f'{label:16s} {face} 高度 {lo:.2f}–{hi:.2f}  间隔 ' + '、'.join(f'{g:.2f}' for g in gaps) + f'  第一与第四点左缘相距 {adv:.2f}')
