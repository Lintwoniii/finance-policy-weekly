#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把 data/<周>.json 渲染成单文件 HTML（纯表格，无脚本、无统计条、无平台依赖）。

「品牌」大列含两个子列：左子列显示大品牌名（按该品牌全部物理行跨行合并），
右子列显示子品牌名（蔚来/乐道、问界/享界/尚界/智界/尊界、王朝海洋/腾势）；
没有子品牌的品牌，大品牌名跨两子列合并。其后为：
基础对客费率 / 合作机构 / 周度变化 / 是否有贴息 / 贴息政策 / 全款可享权益 / 与贴息是否互斥（共 9 个物理列）。
后两列为 12 月权益核实补充列，row 缺 fullpay/fullpay_exclusive 字段时显示「待核实」。
一个逻辑 row 若含多个费率/机构（如零跑按机构分档），拆成多个物理行，
变化/贴息/政策列在首行按物理行数跨行合并。
"""
import difflib
import re
from html import escape


def esc(t):
    return escape(str(t), quote=True)


# 首付短语标蓝：首付X万起 / X万首付 / X%首付 / 0首付(起)
DP_PATTERNS = [
    r"首付[\d.]+万起?",
    r"[\d.]+(?:-[\d.]+)?万首付",
    r"[\d.]+%(?:-[\d.]+%)?首付",
    r"0首付起?",
]


def key(t):
    out = esc(t)
    for pat in DP_PATTERNS:
        out = re.sub(pat, r'<span class="dp">\g<0></span>', out)
    return out


TEMPLATE = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>__WEEK__ 友商金融政策动态</title>
<style>
:root{
  --ink:#17222e; --sub:#5a6673; --faint:#8994a0;
  --line:#dcdfe4; --line-strong:#c3c9d1;
  --head:#e9eff8; --brand-bg:#f6f8fb;
  --green:#136c45; --amber:#8a5a12; --accent:#1e5a94;
}
*{box-sizing:border-box;margin:0;padding:0}
body{background:#fff;color:var(--ink);font-family:-apple-system,BlinkMacSystemFont,"PingFang SC","Noto Sans SC","Microsoft YaHei",sans-serif;font-size:13px;line-height:1.5;-webkit-font-smoothing:antialiased}
.wrap{padding:16px 14px 26px;max-width:1760px;margin:0 auto}
h1{text-align:center;font-size:19px;font-weight:700;letter-spacing:.2px;margin-bottom:6px}
.subtxt{text-align:center;font-size:12px;color:var(--faint);margin-bottom:12px}
.tablebox{overflow-x:auto;border:1px solid var(--line)}
table{width:100%;border-collapse:collapse;table-layout:fixed;min-width:1700px;font-size:12.5px}
col.c1{width:74px} col.c2{width:80px} col.c3{width:104px}
col.c4{width:184px} col.c5{width:162px} col.c6{width:86px} col.c7{width:auto}
col.c8{width:300px} col.c9{width:150px}
thead th{background:var(--head);color:#2c3a4a;font-weight:650;font-size:12.5px;padding:9px 10px;border-bottom:1px solid var(--line-strong);border-right:1px solid var(--line);text-align:center;white-space:nowrap}
tbody th{background:var(--brand-bg);font-weight:650;font-size:13px;text-align:center;border-bottom:1px solid var(--line);border-right:1px solid var(--line);padding:10px 6px;vertical-align:middle}
tbody td{border-bottom:1px solid var(--line);border-right:1px solid var(--line);padding:9px 10px;vertical-align:top}
tbody tr:last-child td,tbody tr:last-child th{border-bottom:0}
td:last-child,thead th:last-child{border-right:0}
.c-sub{color:var(--sub);text-align:center;font-size:12.5px;white-space:nowrap;background:var(--brand-bg);vertical-align:middle}
.c-rate{color:var(--ink);font-weight:600;font-variant-numeric:tabular-nums;text-align:right;white-space:nowrap}
.rate-line{display:block;line-height:1.7}
.c-org{color:var(--sub);line-height:1.65}
.org-line{display:block}
.c-change{text-align:center}
.chg{color:var(--faint);white-space:nowrap}
.chg-sub{display:block;font-size:11px;color:var(--faint);margin-top:3px}
.ctag{display:inline-block;font-size:11px;font-weight:650;padding:1px 6px;border-radius:3px;margin-bottom:4px;color:#5f6b78;background:#eceff3}
.ctag.new{color:var(--amber);background:#fbf2df}
.ctag.fail{color:#b23b3b;background:#fbeaea}
.ctext{display:block;font-size:11.5px;line-height:1.55;text-align:left}
.c-subsidy{text-align:center;vertical-align:middle}
.chip{display:inline-block;padding:2px 9px;border-radius:4px;font-size:12px;font-weight:650}
.chip.yes{color:var(--green);background:#e9f4ee}
.chip.no{color:#8a3b2f;background:#f6ece9}
.c-policy{line-height:1.62}
.p-line{display:block}
.c-fullpay{line-height:1.62}
.fp-line{display:block}
.fp-tbd{color:var(--faint)}
.c-exclusive{line-height:1.62}
.fx-line{display:block}
.dp{color:var(--accent)}
.new-car{font-weight:700;text-decoration:underline;text-underline-offset:2px}
.sheet-btn{display:inline-block;margin-left:10px;padding:3px 12px;border:1px solid var(--accent);border-radius:5px;color:var(--accent);font-size:12px;font-weight:600;text-decoration:none;white-space:nowrap}
.sheet-btn:hover{background:#eef4fb}
.foot{margin-top:10px;font-size:11.5px;color:var(--faint);line-height:1.75}
.m-head{display:none}
@media (max-width:820px){
  .wrap{padding:12px 10px 26px}
  h1{font-size:17px;line-height:1.4}
  h1 span{display:block;margin:5px 0 0!important;font-size:12.5px!important}
  .subtxt{display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:5px 8px;font-size:11.5px;line-height:1.7;margin-bottom:10px}
  .subtxt .sheet-btn{margin-left:0}
  .tablebox{overflow:visible;border:0}
  table{min-width:0!important;table-layout:auto!important;font-size:12.5px}
  colgroup,thead{display:none}
  tbody tr{display:block;background:#fff;border:1px solid var(--line);border-radius:10px;margin:0 0 12px;padding:0 12px 8px;box-shadow:0 1px 4px rgba(23,34,46,.07)}
  tbody td{display:block;width:auto!important;max-width:100%;border-right:0;border-bottom:1px dashed #edf0f3;padding:9px 0;text-align:left!important;white-space:normal!important;vertical-align:top}
  tbody td:last-child{border-bottom:0}
  .c-brand,.c-sub{display:none!important}
  .m-head{display:flex!important;align-items:center;gap:8px;flex-wrap:wrap;margin:0 -12px 5px;padding:10px 12px;background:var(--head);border-bottom:1px solid var(--line);border-radius:10px 10px 0 0}
  .m-brand{font-size:14px;font-weight:700;color:#2c3a4a}
  .m-sub{font-size:12px;font-weight:650;color:var(--accent);background:#fff;border:1px solid #cfdff2;border-radius:4px;padding:1px 8px;white-space:nowrap}
  tbody td[data-label]::before{content:attr(data-label);display:block;font-size:11px;font-weight:650;color:var(--faint);margin-bottom:4px}
  .c-change .ctext{font-size:12px}
  /* 多档费率续行：并入同一张卡片，不单独成卡 */
  tbody tr.rate-extra{border:0;border-radius:0;box-shadow:none;margin:0;padding:0 12px 2px;background:#fff}
  tbody tr.rate-extra .m-head{display:none}
  tbody tr.rate-extra td{padding:6px 0}
  tbody tr.rate-extra td:first-child{padding-top:0}
  .foot{font-size:11px}
}
@media print{body{background:#fff}.wrap{max-width:none;padding:0}.tablebox{overflow:visible;border:0}table{min-width:0;font-size:9pt}}
</style>
</head>
<body>
<div class="wrap">
  <h1>__WEEK__ 友商金融政策动态<span style="font-size:13px;font-weight:500;color:#8994a0;margin-left:8px">（__UPDATED__）</span></h1>
  <p class="subtxt">9 家官网实抓 · 最近一次抓取 __LAST_CRAWL__ __SHEET_BTN__</p>
  <div class="tablebox">
    <table>
      <colgroup>
        <col class="c1" /><col class="c2" /><col class="c3" /><col class="c4" />
        <col class="c5" /><col class="c6" /><col class="c7" />
        <col class="c8" /><col class="c9" />
      </colgroup>
      <thead>
        <tr>
          <th scope="col" colspan="2">品牌</th>
          <th scope="col">基础对客费率</th>
          <th scope="col">合作机构</th>
          <th scope="col">周度变化</th>
          <th scope="col">是否有贴息</th>
          <th scope="col">贴息政策</th>
          <th scope="col">全款可享权益</th>
          <th scope="col">与贴息是否互斥</th>
        </tr>
      </thead>
      <tbody>
__ROWS__
      </tbody>
    </table>
  </div>
  <p class="foot">数据来源：小鹏、特斯拉、理想、蔚来/乐道、极氪、小米、鸿蒙智行、比亚迪/腾势、零跑官网金融方案页，逐页实抓；抓不到即沿用上期值，不补数字。<br />
  变化口径：政策窗口起始日落在 __JUDGE_WINDOW__ 记「本周新增」；此前开启记「延续 起 M.D」。本页由本地/云端定时任务自行抓取生成，不依赖任何内容平台。<br />
  全款可享权益 / 互斥两列：按 12 月各家官网权益页、官方公告及官方微博核实；标注「未核实」的项未经确认，经销商口径以官方公告和门店为准。</p>
</div>
</body>
</html>
"""


def _expand_row(r):
    """把一个逻辑 row 展开为物理行：返回 (rates, org_lines, n)。

    多个费率/机构 -> 多个物理行；orgs 的 rspan 表示该机构占用的物理行数。
    """
    rates = list(r.get("rates") or [""])
    org_lines = []
    for item in (r.get("orgs") or [["", 1]]):
        if isinstance(item, list):
            org, rspan = item[0], max(1, int(item[1]))
        else:
            org, rspan = str(item), 1
        org_lines.extend([org] * rspan)
    n = max(len(rates), len(org_lines), 1)
    while len(rates) < n:
        rates.append(rates[-1] if rates else "")
    while len(org_lines) < n:
        org_lines.append(org_lines[-1] if org_lines else "")
    return rates, org_lines, n


def _change_html(r):
    chg = []
    for it in r["change"]["items"]:
        k, since, text = it["kind"], it.get("since", ""), it.get("text", "")
        if k in ("carry", "none"):
            chg.append('<span class="chg">延续</span>')
            continue
        if k == "new":
            chg.append('<span class="ctag new">本周新增</span>')
        elif k == "change":
            chg.append('<span class="ctag new">变化</span>')
        elif k == "backfill":
            chg.append('<span class="ctag new">上新</span>')
        elif k == "fail":
            chg.append('<span class="ctag fail">无法爬取</span>')
            continue
        else:
            chg.append('<span class="ctag">上周</span>')
        if text:
            # 变化栏只保留橙色“变化”标签，文案本身不加粗下划线；强调落在「贴息政策」列的更新片段
            chg.append(f'<span class="ctext">{key(text)}</span>')
        if since:
            chg.append(f'<span class="chg-sub">起 {esc(since)}</span>')
    return "".join(chg)


# 政策列“本周更新片段”高亮：只高亮含方案信号的新增/替换文本，过滤标点碎片
_HL_SIGNAL = re.compile(r"[\d]|息|免|费率|首付|尾款|贴息|月供|年本")


def _hl_segments(old_body, new_body):
    """对同一车型组的上周/本周政策正文做字符级 diff，返回 [(text, highlight)]。"""
    sm = difflib.SequenceMatcher(None, old_body or "", new_body or "", autojunk=False)
    segs = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        txt = new_body[j1:j2]
        if not txt:
            continue
        if tag == "equal":
            segs.append((txt, False))
        else:
            stripped = txt.strip()
            hl = len(stripped) >= 2 and bool(_HL_SIGNAL.search(stripped))
            segs.append((txt, hl))
    return segs


_HL_RATIO = 0.6


def _best_old_line(line, old_policy):
    """在上周同 row 政策行中选相似度最高的一行，返回 (old_line, ratio)。"""
    if not old_policy:
        return None, 0.0
    best, best_ratio = None, 0.0
    for ol in old_policy:
        ratio = difflib.SequenceMatcher(None, line, ol, autojunk=False).ratio()
        if ratio > best_ratio:
            best, best_ratio = ol, ratio
    return best, best_ratio


def render_html(data, prev_data=None):
    rows_html = []
    sections = data["sections"]
    has_prev = prev_data is not None

    sheet_url = (data.get("sheet_url") or "").strip()
    sheet_btn = ('<a class="sheet-btn" href="%s" target="_blank" rel="noopener">在飞书表格中打开</a>' % esc(sheet_url)) if sheet_url else ""

    for sec in sections:
        prev_sec = next((s for s in (prev_data or {}).get("sections", [])
                         if s["brand"] == sec["brand"]), None)
        prev_rows = {}
        if prev_sec:
            for pr in prev_sec.get("rows", []):
                prev_rows[(pr.get("sub") or "")] = pr
        blocks = []
        total_span = 0
        for r in sec["rows"]:
            rates, org_lines, n = _expand_row(r)
            blocks.append((r, rates, org_lines, n))
            total_span += n
        has_sub = any(r.get("sub") for r in sec["rows"])

        first_phys = True
        for r, rates, org_lines, n in blocks:
            new_models = r.get("new_models") or []
            row_has_change = any(it.get("kind") in ("new", "change", "backfill")
                                 for it in (r.get("change") or {}).get("items", []))
            pr = prev_rows.get((r.get("sub") or "")) if has_prev else None
            old_policy = (pr or {}).get("policy") if pr else None
            _ms = (r.get("sub") or "").strip()
            m_sub = f'<span class="m-sub">{esc(_ms)}</span>' if (_ms and _ms != sec["brand"]) else ""
            for k in range(n):
                tds = []
                # 移动端卡片头（桌面端隐藏）
                tds.append(
                    f'<td class="m-head"><span class="m-brand">{esc(sec["brand"])}</span>{m_sub}</td>')
                if first_phys:
                    if has_sub:
                        tds.append(
                            f'<th class="c-brand" rowspan="{total_span}" scope="rowgroup">{esc(sec["brand"])}</th>')
                    else:
                        tds.append(
                            f'<th class="c-brand" rowspan="{total_span}" colspan="2" scope="rowgroup">{esc(sec["brand"])}</th>')
                    first_phys = False
                if has_sub:
                    tds.append(f'<td class="c-sub">{esc(_ms)}</td>')

                tds.append(
                    '<td class="c-rate" data-label="基础对客费率">'
                    f'<span class="rate-line">{esc(rates[k])}</span></td>')
                tds.append(
                    '<td class="c-org" data-label="合作机构">'
                    f'<span class="org-line">{esc(org_lines[k])}</span></td>')

                if k == 0:
                    rs = f' rowspan="{n}"' if n > 1 else ""
                    tds.append(
                        f'<td class="c-change"{rs} data-label="周度变化">{_change_html(r)}</td>')
                    chip = "yes" if r["subsidy"] == "有" else "no"
                    tds.append(
                        f'<td class="c-subsidy"{rs} data-label="是否有贴息">'
                        f'<span class="chip {chip}">{esc(r["subsidy"])}</span></td>')

                    def render_p(line):
                        head0 = line.partition("：")[0].strip()
                        hit = any(m and (m == head0 or m in head0.split("/")) for m in new_models)
                        # 政策列周对周高亮只用于本周真实变化（new/change）；延续行即使做了排版合并也不高亮
                        allow_diff = has_prev and row_has_change
                        old_line, ratio = (_best_old_line(line, old_policy) if allow_diff else (None, 0.0))
                        # 上周该 row 无政策（新出现）或相似度低（整行替换/贴息下架为“无贴息政策”）→ 整行强调
                        whole_new = allow_diff and not old_policy
                        replaced = allow_diff and bool(old_policy) and ratio < _HL_RATIO
                        cls = "p-line new-car" if (hit or whole_new or replaced) else "p-line"
                        if "：" in line:
                            head, sep, cmp_new = line.partition("：")
                            head_html = esc(head) + sep
                        else:
                            head, sep, cmp_new = "", "", line
                            head_html = ""
                        if not allow_diff or whole_new or replaced or old_line is None:
                            return f'<span class="{cls}">{head_html}{key(cmp_new)}</span>'
                        # 同行演进（追加/局部修改）：字符级 diff，仅高亮新增/替换的方案片段
                        old_cmp = old_line.partition("：")[2] if "：" in old_line else old_line
                        old_head = old_line.partition("：")[0] if "：" in old_line else ""
                        # 头部车型名单也参与 diff：新增适用车型（如 007 并入 9X 的 5免3 组）在政策列高亮
                        head_html = ""
                        for txt, hl in _hl_segments(old_head, head):
                            head_html += (f'<span class="new-car">{esc(txt)}</span>' if hl else esc(txt))
                        head_html += sep
                        body_html = ""
                        for txt, hl in _hl_segments(old_cmp, cmp_new):
                            piece = key(txt)
                            body_html += f'<span class="new-car">{piece}</span>' if hl else piece
                        return f'<span class="{cls}">{head_html}{body_html}</span>'

                    tds.append(
                        f'<td class="c-policy"{rs} data-label="贴息政策">'
                        + "".join(render_p(x) for x in r["policy"]) + "</td>")

                    fp = (r.get("fullpay") or "").strip()
                    fp_html = ("".join(f'<span class="fp-line">{esc(x)}</span>'
                                       for x in fp.split("\n") if x.strip())
                               if fp else '<span class="fp-line fp-tbd">待核实</span>')
                    tds.append(
                        f'<td class="c-fullpay"{rs} data-label="全款可享权益">{fp_html}</td>')
                    fx = (r.get("fullpay_exclusive") or "").strip()
                    fx_html = ("".join(f'<span class="fx-line">{esc(x)}</span>'
                                       for x in fx.split("\n") if x.strip())
                               if fx else '<span class="fx-line fp-tbd">待核实</span>')
                    tds.append(
                        f'<td class="c-exclusive"{rs} data-label="与贴息是否互斥">{fx_html}</td>')

                tr_cls = ' class="rate-extra"' if k > 0 else ""
                rows_html.append(f"<tr{tr_cls}>" + "".join(tds) + "</tr>")

    html = (TEMPLATE
            .replace("__WEEK__", data["week"])
            .replace("__UPDATED__", str(data["updated"]))
            .replace("__LAST_CRAWL__", (data.get("checked_at_all") or "").replace(" 抓取", ""))
            .replace("__JUDGE_WINDOW__", data.get("judge_window", ""))
            .replace("__SHEET_BTN__", sheet_btn)
            .replace("__ROWS__", "\n".join(rows_html)))
    return html
