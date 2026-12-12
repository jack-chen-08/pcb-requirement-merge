# -*- coding: utf-8 -*-
"""生成浏览器可直接打开的对照页：每条要求旁边带原文摘录与出处。"""
import html


def _e(s):
    return html.escape(str(s if s is not None else ""))


def render_html(result: dict, title="订单要求清单 · 出处对照") -> str:
    rows = []
    for r in result.get("requirements") or []:
        if r["conflict"]:
            val = "<br>".join("%s" % _e(v["value"]) for v in r["variants"]) or "—"
            badge = '<span class="badge conflict">冲突</span>'
        else:
            val = _e(r["value"] or "—")
            badge = ('<span class="badge review">需复核</span>' if r["status"] == "needs_review"
                     else '<span class="badge ok">确定</span>')
        srcs = []
        for s in r["sources"]:
            so = s["source"] or {}
            loc = " / ".join(str(x) for x in [so.get("file"), so.get("page"), so.get("layer")] if x)
            if so.get("coord"):
                loc += " @%s" % (so["coord"],)
            cls = "sup" if s.get("superseded") else ""
            srcs.append('<div class="src %s"><span class="loc">%s</span>「%s」</div>'
                        % (cls, _e(loc), _e(s["quote"])))
        basis = ('<div class="basis">依据：%s</div>' % _e(r["basis"])) if r.get("basis") else ""
        rows.append("<tr><td>%s</td><td>%s</td><td>%s</td><td>%s%s</td></tr>"
                    % (_e(r["item"]), val, badge, "".join(srcs), basis))

    unm = "".join("<li>%s</li>" % _e(x) for x in result.get("unmentioned") or [])
    st = result.get("stats") or {}
    return f"""<!doctype html><html lang="zh-CN"><head><meta charset="utf-8">
<title>{_e(title)}</title><style>
body{{font-family:-apple-system,"Segoe UI","Noto Sans SC",sans-serif;margin:24px;color:#1a1a1a}}
h1{{font-size:20px}} table{{border-collapse:collapse;width:100%;font-size:14px}}
th,td{{border:1px solid #ddd;padding:8px;vertical-align:top;text-align:left}}
th{{background:#f5f5f5}} .badge{{padding:1px 6px;border-radius:3px;font-size:12px;color:#fff}}
.ok{{background:#2e7d32}} .review{{background:#ef6c00}} .conflict{{background:#c62828}}
.src{{margin:2px 0;padding:4px 6px;background:#fafafa;border-left:3px solid #bbb}}
.src.sup{{opacity:.55;text-decoration:line-through}} .loc{{color:#555;font-size:12px;margin-right:4px}}
.basis{{margin-top:4px;color:#0d47a1;font-size:12px}}
.summary{{margin:12px 0;color:#444}}</style></head><body>
<h1>{_e(title)}</h1>
<div class="summary">订单 {_e(result.get("order_id"))}　要求项 {st.get("items",0)}　冲突 {st.get("conflicts",0)}　需复核 {st.get("needs_review",0)}　未提及 {st.get("unmentioned",0)}</div>
<table><thead><tr><th style="width:110px">要求项</th><th style="width:150px">取值</th><th style="width:80px">状态</th><th>出处与原文</th></tr></thead>
<tbody>{''.join(rows)}</tbody></table>
<h2 style="font-size:16px;margin-top:20px">未提及（需人工确认）</h2><ul>{unm or '<li>无</li>'}</ul>
</body></html>"""


def render_batch(results, title="订单要求清单总览") -> str:
    """把多单结果并成一页，便于抽查。"""
    body = []
    for r in results:
        body.append("<h2>%s</h2>%s" % (_e(r.get("order_id")),
                    render_html(r, title="").split("<body>")[1].split("</body>")[0]))
    head = '<!doctype html><html lang="zh-CN"><head><meta charset="utf-8"><title>%s</title></head><body>'
    return (head + "%s</body></html>") % (_e(title), "".join(body))
