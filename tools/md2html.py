# -*- coding: utf-8 -*-
"""将知识库 Markdown 文档转换为独立 HTML（带侧边目录、表格、代码块样式）。

用法:
    python tools/md2html.py <输入.md> [输出.html]
    不指定输出时，与输入同目录同名的 .html。
"""
import datetime
import html
import re
import sys
from pathlib import Path

import markdown

CN_SLUG_RE_STRIP = re.compile(r'[^\w\s-]', re.UNICODE)
CN_SLUG_RE_SEP = re.compile(r'\s+'


)


def cn_slugify(value, separator):
    """保留中文的 slug（markdown 默认 slugify 会把中文全部丢掉）。"""
    value = CN_SLUG_RE_STRIP.sub('', value).strip().lower()
    return CN_SLUG_RE_SEP.sub(separator, value) or 'section'


TEMPLATE = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>__TITLE__</title>
<style>
:root {
  --text: #1f2328; --muted: #57606a; --border: #d0d7de; --bg-soft: #f6f8fa;
  --link: #0969da; --code-bg: rgba(175,184,193,.25);
}
* { box-sizing: border-box; }
html { scroll-behavior: smooth; }
body {
  margin: 0; color: var(--text); background: #fff;
  font-family: -apple-system, "Segoe UI", "Microsoft YaHei", "PingFang SC", "Noto Sans CJK SC", sans-serif;
  font-size: 15px; line-height: 1.7;
}
.layout { display: flex; max-width: 1280px; margin: 0 auto; }
/* ---------- 侧边目录 ---------- */
.sidebar {
  width: 300px; flex: 0 0 300px; padding: 24px 8px 48px 20px;
  position: sticky; top: 0; max-height: 100vh; overflow-y: auto;
  border-right: 1px solid var(--border);
}
.sidebar-title { font-weight: 700; font-size: 14px; color: var(--muted); margin: 0 0 8px 10px; letter-spacing: 1px; }
.sidebar nav ul { list-style: none; margin: 0; padding: 0; }
.sidebar nav ul ul { padding-left: 14px; font-size: 12.5px; }
.sidebar nav li { margin: 1px 0; }
.sidebar nav a {
  display: block; padding: 3px 10px; border-radius: 6px;
  color: var(--muted); text-decoration: none; border-left: 2px solid transparent;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.sidebar nav a:hover { color: var(--link); background: var(--bg-soft); }
.sidebar nav a.active { color: var(--link); background: #eaf2ff; border-left-color: var(--link); font-weight: 600; }
/* ---------- 正文 ---------- */
.content { flex: 1; min-width: 0; padding: 32px 48px 80px; }
.doc-meta { color: var(--muted); font-size: 12.5px; margin-bottom: 20px; padding: 8px 14px; background: var(--bg-soft); border-radius: 6px; }
h1, h2, h3, h4 { scroll-margin-top: 16px; line-height: 1.4; }
h1 { font-size: 28px; padding-bottom: 10px; border-bottom: 2px solid var(--border); }
h2 { font-size: 22px; margin-top: 44px; padding-bottom: 8px; border-bottom: 1px solid var(--border); }
h3 { font-size: 18px; margin-top: 32px; }
h4 { font-size: 15.5px; margin-top: 24px; color: #24292f; }
a { color: var(--link); }
hr { border: 0; border-top: 1px solid var(--border); margin: 32px 0; }
code {
  font-family: Consolas, "Cascadia Code", "JetBrains Mono", Menlo, monospace;
  font-size: 86%; background: var(--code-bg); padding: .18em .4em; border-radius: 5px;
  word-break: break-all;
}
pre {
  background: var(--bg-soft); border: 1px solid var(--border); border-radius: 8px;
  padding: 14px 16px; overflow-x: auto; line-height: 1.55;
}
pre code { background: none; padding: 0; font-size: 13px; word-break: normal; }
table { border-collapse: collapse; width: 100%; margin: 14px 0; font-size: 14px; }
th, td { border: 1px solid var(--border); padding: 7px 12px; text-align: left; vertical-align: top; }
th { background: var(--bg-soft); font-weight: 600; white-space: nowrap; }
tbody tr:nth-child(2n) { background: #fbfcfd; }
blockquote {
  margin: 14px 0; padding: 10px 16px; color: var(--muted);
  background: #eef4fc; border-left: 4px solid #4a8fd4; border-radius: 0 6px 6px 0;
}
blockquote p { margin: 4px 0; }
ul, ol { padding-left: 26px; }
li { margin: 3px 0; }
strong { font-weight: 650; }
/* GET/POST 徽标 */
.method { display: inline-block; min-width: 44px; text-align: center; font-weight: 700;
  font-size: 12px; padding: 1px 8px; border-radius: 5px; font-family: Consolas, monospace; }
.method-get  { color: #116329; background: #dafbe1; border: 1px solid #aceebb; }
.method-post { color: #9a5700; background: #fff8c5; border: 1px solid #eed888; }
footer { margin-top: 56px; padding-top: 16px; border-top: 1px solid var(--border); color: var(--muted); font-size: 12.5px; }
@media (max-width: 960px) { .sidebar { display: none; } .content { padding: 24px 18px 60px; } }
@media print { .sidebar { display: none; } .content { padding: 0; } }
</style>
</head>
<body>
<div class="layout">
<aside class="sidebar">
  <div class="sidebar-title">目 录</div>
  <nav>__TOC__</nav>
</aside>
<main class="content">
  <div class="doc-meta">来源：__SRC__ ｜ 生成时间：__TS__ ｜ 由 Markdown 自动转换，内容以 .md 源文件为准</div>
__BODY__
  <footer>__SRC__ · 生成于 __TS__</footer>
</main>
</div>
<script>
(function () {
  var links = {}, current = null;
  document.querySelectorAll('.sidebar nav a').forEach(function (a) {
    links[a.getAttribute('href').slice(1)] = a;
  });
  function setActive(id) {
    var a = links[id];
    if (!a) return;
    if (current) current.classList.remove('active');
    a.classList.add('active');
    current = a;
  }
  var obs = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) { if (e.isIntersecting) setActive(e.target.id); });
  }, { rootMargin: '0px 0px -70% 0px' });
  document.querySelectorAll('.content h1[id], .content h2[id], .content h3[id]').forEach(function (h) {
    obs.observe(h);
  });
})();
</script>
</body>
</html>
"""


def render_tokens(tokens, max_depth, depth=1):
    if depth > max_depth or not tokens:
        return ''
    parts = ['<ul>']
    for t in tokens:
        parts.append(
            '<li><a href="#{}">{}</a>{}</li>'.format(
                t['id'], html.escape(t['name']),
                render_tokens(t['children'], max_depth, depth + 1)))
    parts.append('</ul>')
    return '\n'.join(parts)


def convert(src: Path, dst: Path):
    text = src.read_text(encoding='utf-8')

    md = markdown.Markdown(
        extensions=['tables', 'fenced_code', 'toc'],
        extension_configs={'toc': {'slugify': cn_slugify, 'permalink': False}})
    body = md.convert(text)

    # GET/POST 方法徽标（接口总览表的方法列）
    body = re.sub(
        r'<td>(GET|POST)</td>',
        lambda m: '<td><span class="method method-{}">{}</span></td>'.format(
            m.group(1).lower(), m.group(1)),
        body)

    # 标题取第一个 h1 的文本
    m = re.search(r'<h1[^>]*>(.*?)</h1>', body)
    title = re.sub(r'<[^>]+>', '', m.group(1)) if m else src.stem

    toc = render_tokens(getattr(md, 'toc_tokens', []), max_depth=3)
    ts = datetime.datetime.now().strftime('%Y-%m-%d %H:%M')

    out = (TEMPLATE
           .replace('__TITLE__', html.escape(title))
           .replace('__SRC__', html.escape(src.name))
           .replace('__TS__', ts)
           .replace('__TOC__', toc)
           .replace('__BODY__', body))
    dst.write_text(out, encoding='utf-8')

    # ---------- 校验 ----------
    n_tbl_src = len(re.findall(r'^\| *---', text, re.M))
    n_tbl_out = body.count('<table>')
    fences = text.count('```')
    assert fences % 2 == 0, '源文件 ``` 数量为奇数，代码块可能未闭合'
    n_pre_out = body.count('<pre>')
    h_src = {lv: len(re.findall(r'^#{{{}}} '.format(lv), text, re.M)) for lv in (1, 2, 3, 4)}
    h_out = {lv: body.count('<h{} '.format(lv)) for lv in (1, 2, 3, 4)}
    n_nav = toc.count('<a href=')
    residual = len(re.findall(r'^#{1,4} ', body, re.M)) + len(re.findall(r'^\|', body, re.M))

    checks = [
        ('表格数量一致', n_tbl_src == n_tbl_out, f'源 {n_tbl_src} / HTML {n_tbl_out}'),
        ('代码块数量一致', fences // 2 == n_pre_out, f'源 {fences // 2} / HTML {n_pre_out}'),
        ('标题数量一致(各级)', h_src == h_out, f'源 {h_src} / HTML {h_out}'),
        ('无未转换的 Markdown 残留', residual == 0, f'残留 {residual} 处'),
        ('目录锚点数 = 1~3级标题数', n_nav == h_src[1] + h_src[2] + h_src[3], f'nav {n_nav} / 标题 {h_src[1] + h_src[2] + h_src[3]}'),
        ('正文含 h1 锚点 id', '<h1 id=' in body, ''),
    ]
    ok = True
    print(f'输出: {dst}  ({dst.stat().st_size} bytes)')
    for name, passed, detail in checks:
        print(f'  [{"PASS" if passed else "FAIL"}] {name}  {detail}')
        ok = ok and passed
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    src_path = Path(sys.argv[1])
    dst_path = Path(sys.argv[2]) if len(sys.argv) > 2 else src_path.with_suffix('.html')
    convert(src_path, dst_path)
