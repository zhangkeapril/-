#!/usr/bin/env python3
"""在现有 fx-daily 单页站点上加入 EUR/CNY 分析与月度大事件模块。

用法：python tools/update_site.py [index.html 路径]
默认原地修改 fx-daily/index.html。脚本幂等，重复运行不会重复插入。
"""
from __future__ import annotations

import copy
import json
import re
import sys
from pathlib import Path

from parity_history import PARITY_HISTORY

ROOT = Path(__file__).resolve().parent.parent
HTML = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "index.html"

DAILY_EURCNY = """现在的位置：按 EUR/USD 1.0837 乘 USD/CNY 6.6606 交叉计算，欧元兑人民币在 7.2181；按两腿日变动折算，较昨日约升 97 点，7 日约升 736 点。EUR/USD 压在四个月区间底边、USD/CNY 也贴着四个月低点，两条腿同时偏弱，交叉价处在近四个月偏低的一端，欧元相对人民币偏弱。
为什么这么走：欧元这一侧受美欧短端利差压制，美元 3.63%、欧元区 1.40%，但投机盘仍压着 12.3 万手欧元净空、上周减了近 2 万手，空头回补托住了反弹；人民币这一侧即期比中间价 6.7079 强约 470 点，一周升 146 点。远期 EUR/CNY 需按 EUR/USD 与 USD/CNY 两腿远期交叉，本页目前未接入 iFinD 直接报价，不列未经核实的远期点位。
企业怎么办：收欧元要结汇的，交叉价在四个月低位，不建议在地板上一次性结完，可按 EUR/USD 1.0950 以上、USD/CNY 6.65 附近分两笔挂；要付欧元货款购汇的，当前是四个月里相对便宜的窗口，当月刚需先锁三到五成，剩余等非农落地后补。具体锁汇比例请结合两腿远期报价与真实付款日，接入 iFinD 后本段将改为直接报价口径。
盯什么：EUR/USD 1.0800 与 USD/CNY 6.648 两条下沿若同时跌破，EUR/CNY 会再下台阶；反弹看 EUR/USD 1.0950–1.1000 与 USD/CNY 6.70 中间价一带。12 月 4 日非农和 12 月 9 日美联储决议是两腿共同的方向触发点，事件前后别把比例一次打满。"""

MONTHLY_EURCNY = """本月走势：按 EUR/USD 与 USD/CNY 交叉计算，EUR/CNY 从月初 7.1775 附近走到 7.2181，月内约升 406 点。两条腿都在各自四个月区间的低位：EUR/USD 月内只涨 44 点、离高点 1.1679 仍有距离；USD/CNY 月内涨 84 点，但即期仍强于中间价约 470 点。交叉价偏低，说明欧元相对人民币处在偏弱一端。
驱动因素：美欧短端利差两个多点是欧元反弹的天花板，美元隔夜 3.63%、欧元区 1.40%；投机盘 12.3 万手欧元净空、上周减近 2 万手，反弹主要靠空头回补而不是基本面转好。人民币一侧由利差和结汇盘共同压住，美元短端 3.64%、人民币回购 1.43%。EUR/CNY 远期由两腿远期交叉决定，本页暂不列未经 iFinD 核实的远期价。
企业怎么办：有欧元收汇的，交叉价在低位，下月到期先结三成保底，其余挂 EUR/USD 1.0950 上方分批出，别把一年期需求全压在当前价；有欧元付汇的，当前是四个月里较便宜的窗口，可先锁当月与次月刚需的三到五成，剩余等 12 月 9 日议息后补。锁汇成本必须按两腿实际远期报价交叉计算，不能用单边点数替代。
下月盯什么：第一盯 EUR/USD 1.0800 与 USD/CNY 6.648 是否同时失守；第二盯 12 月 4 日美国非农（预期新增 6.5 万、失业率 4.2%）、12 月 9 日 FOMC（北京时间 12 月 10 日凌晨公布）与 12 月 10 日美国 CPI。数据弱于预期，欧元反弹带动交叉价回升，结汇方分批加量；数据强于预期，交叉价再下台阶，购汇方加快锁当月用汇。"""

MARKET_LINE = "EUR/CNY 7.2181，按 EUR/USD × USD/CNY 交叉计算（预览口径，待 iFinD 直连替换）"

EVENTS = {
    "title": "本月大事件提醒",
    "note": "2026 年 12 月 · 北京时间；来源为公开财经日历汇总（非一手），正式上线前请用 iFinD 财经日历复核。",
    "head": ["时间（北京）", "事件", "市场预期 / 状态", "主要影响币种", "为什么重要"],
    "rows": [
        ["12-04 21:30", "美国 11 月非农就业报告", "新增约 6.5 万、失业率 4.2%（站内口径）", "美元 / 人民币 / 日元", "12 月议息前最后一份重磅就业数据；明显低于预期，美元回落、结汇方补锁窗口"],
        ["12-08～09", "美联储 FOMC 议息会议", "市场定价加息 25bp 概率约 91.5%", "全币种", "12-10 03:00 公布决议、经济预测与点阵图，决定短端利差方向"],
        ["12-10 21:30", "美国 11 月 CPI", "待公布", "美元 / 欧元", "非农之后下一核心通胀变量，直接影响加息路径定价"],
        ["12-15 10:00", "中国 11 月工业增加值、社零、固投", "待公布", "人民币", "国内经济温度，影响人民币中间价与结售汇节奏"],
        ["12-15 21:30", "美国 11 月 PPI", "待公布", "美元", "通胀链条的补充验证"],
        ["12-16 21:30", "美国 11 月零售销售", "待公布", "美元", "消费韧性检验"],
        ["12-23 21:30", "美国 11 月核心 PCE、三季度 GDP", "待公布", "美元", "美联储偏好的通胀口径，影响 2027 年利率路径"],
        ["12-31 03:00（预计）", "美联储 12 月会议纪要", "日期为估算，以官方发布为准", "美元", "确认政策路径分歧，跨年波动窗口"],
    ],
    "foot": "国内政策窗口：中央经济工作会议市场预计在 12 月 10 日前后召开，具体日期以官方公告为准。以上日期来自公开日历汇总，不是 iFinD 一手数据。",
}

EVENTS_RENDER = """      if(d.events){
        const ev=d.events;
        inner+=`<div class="sec"><h3>${esc(ev.title||'本月大事件提醒')}</h3>
          ${ev.note?`<div class="note">${esc(ev.note)}</div>`:''}
          ${table(ev)}
          ${ev.foot?`<div class="note" style="margin-top:12px">${esc(ev.foot)}</div>`:''}</div>`;
      }
"""

SOURCE_CSS = """
/* 数据口径标注 */
.source-note{margin:0 0 26px;padding:14px 18px;border-left:3px solid var(--amber);
  background:rgba(240,184,102,.06);border-radius:4px 10px 10px 4px;
  color:var(--txt2);font-size:12px;line-height:1.8}
"""

SOURCE_NOTE_JS = """  const srcNote = '<div class="source-note">数据口径：EUR/CNY 分析值为 EUR/USD × USD/CNY 交叉计算的预览值；远期与实际成交价以 iFinD 直连报价为准。月度大事件为公开日历汇总，上线前需以 iFinD 财经日历复核。币种分析框架参考《浙商外汇市场培训笔记》。</div>';\n"""

PARITY_SERIES_ALL = [
    ["11-27", 6.7075, 7.3319, 1.0931, "", ""],
    ["11-30", 6.7080, 7.3060, 1.0891, "+5", "-259"],
    ["12-01", 6.7069, 7.2760, 1.0849, "-11", "-300"],
    ["12-02", 6.7079, 7.2631, 1.0828, "+10", "-129"],
    ["12-03", 6.7052, 7.2447, 1.0805, "-27", "-184"],
]

PARITY_TAB = {
    "note": "央行授权中国外汇交易中心公布的每日人民币汇率中间价；美元/人民币、欧元/人民币为官方中间价，欧元/美元一栏为市场即期参考与中间价隐含交叉两个口径。",
    "cards": [
        {
            "label": "USD/CNY 中间价",
            "value": "6.7052",
            "chg": "较前日 -27 点",
            "asof": "2026-12-03 · 中国外汇交易中心",
            "series": [6.7075, 6.7080, 6.7069, 6.7079, 6.7052],
            "color": "green",
        },
        {
            "label": "EUR/CNY 中间价",
            "value": "7.2447",
            "chg": "较前日 -184 点",
            "asof": "2026-12-03 · 中国外汇交易中心",
            "series": [7.3319, 7.3060, 7.2760, 7.2631, 7.2447],
            "color": "green",
        },
        {
            "label": "EUR/USD 市场即期",
            "value": "1.0837",
            "chg": "7 日 +134 点",
            "asof": "2026-12-02 · 站内市场快照",
            "series": [1.0931, 1.0891, 1.0849, 1.0828, 1.0805],
            "color": "amber",
            "seriesLabel": "中间价隐含交叉（EUR/CNY ÷ USD/CNY，非市场即期）",
        },
    ],
    "table": {
        "head": ["日期", "USD/CNY 中间价", "日变动(点)", "EUR/CNY 中间价", "日变动(点)", "隐含 EUR/USD"],
        "rows": PARITY_SERIES_ALL,
    },
    "foot": "来源：中国人民银行授权中国外汇交易中心公告（中国金融新闻网 / 中国经济网 / 中国货币网，2026-11-27 至 2026-12-03），非 iFinD 一手数据；隐含 EUR/USD = 欧元中间价 ÷ 美元中间价，仅作交叉校验，不代表市场成交价。市场即期 1.0837 来自站内 2026-12-02 快照。",
}

PARITY_CSS = """
/* 央行中间价走势 */
.parity-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:14px;margin:18px 0}
.parity-card{background:linear-gradient(160deg,var(--card2),var(--card));border:1px solid var(--line);border-radius:14px;padding:18px 20px;overflow:hidden;cursor:pointer;transition:.2s}
.parity-card:hover{border-color:var(--green2);transform:translateY(-2px)}
.parity-card .hint{float:right;font-size:10px;color:var(--green);font-family:var(--mono)}
.parity-card .lb{font-size:12px;color:var(--txt3);letter-spacing:.04em;margin-bottom:6px}
.parity-card .vl{font-family:var(--mono);font-size:27px;font-weight:700;color:var(--txt);letter-spacing:-.02em}
.parity-card .ch{font-size:12px;font-family:var(--mono);color:var(--txt2);margin-top:5px}
.parity-card .as{font-size:11px;color:var(--txt3);margin-top:6px}
.parity-card svg{display:block;width:100%;height:66px;margin-top:14px}
.parity-card .sl{font-size:10px;color:var(--txt3);margin-top:2px}
/* 中间价详情弹层 */
.pmodal{position:fixed;inset:0;background:rgba(3,7,10,.82);backdrop-filter:blur(4px);
  z-index:99;display:none;align-items:center;justify-content:center;padding:24px}
.pmodal.open{display:flex}
.pmodal-box{background:var(--card);border:1px solid var(--line2);border-radius:18px;
  width:min(960px,100%);max-height:90vh;overflow:auto;padding:26px 30px 30px;
  box-shadow:0 30px 90px rgba(0,0,0,.55)}
.pmodal-head{display:flex;align-items:flex-start;justify-content:space-between;gap:16px;margin-bottom:14px}
.pmodal-head h3{font-size:20px;color:var(--txt)}
.pmodal-head .sub{font-size:12px;color:var(--txt3);margin-top:4px}
.pmodal-close{background:transparent;border:1px solid var(--line2);color:var(--txt2);
  border-radius:8px;width:32px;height:32px;cursor:pointer;font-size:16px;flex:none}
.pmodal-close:hover{color:var(--txt);border-color:var(--green2)}
.pmodal-ranges{display:flex;gap:8px;margin:12px 0 16px}
.pmodal-ranges button{background:var(--card2);border:1px solid var(--line);color:var(--txt2);
  padding:6px 14px;border-radius:8px;font-size:12px;cursor:pointer;font-family:var(--mono)}
.pmodal-ranges button.active{background:var(--greenbg);border-color:var(--green2);color:var(--green)}
.pmodal-chart{width:100%;height:auto;background:var(--bg1);border:1px solid var(--line);border-radius:12px}
.pmodal-stat{display:flex;gap:24px;flex-wrap:wrap;margin:14px 0 6px;font-size:12px;color:var(--txt3)}
.pmodal-stat b{color:var(--txt);font-family:var(--mono)}
.pmodal-table{max-height:300px;overflow:auto;border:1px solid var(--line);border-radius:12px;margin-top:16px}
.pmodal-table table{margin:0}
.pmodal-table th{position:sticky;top:0;background:var(--card2);z-index:1}
@media(max-width:640px){.pmodal{padding:10px}.pmodal-box{padding:18px 16px}}
"""

PARITY_RENDER = """function parityHTML(d){
  if(!d) return '<div class="empty">暂无内容</div>';
  const spark=(vals,color)=>{
    if(!vals||vals.length<2) return '';
    const col=color==='amber'?'240,184,102':'47,212,160';
    const lo=Math.min(...vals), hi=Math.max(...vals), span=(hi-lo)||1;
    const pts=vals.map((v,i)=>`${10+i*(620/(vals.length-1))},${58-(v-lo)/span*46}`).join(' ');
    const line=pts.split(' ').map(p=>p).join(' L ');
    return `<svg viewBox="0 0 640 66" preserveAspectRatio="none">
      <path d="M ${line} L 630,58 L 10,58 Z" fill="rgba(${col},.10)"/>
      <polyline points="${pts}" fill="none" stroke="rgb(${col})" stroke-width="2" vector-effect="non-scaling-stroke"/>
    </svg>`;
  };
  let s='';
  if(d.note) s+=`<div class="note">${esc(d.note)}</div>`;
  s+=`<div class="parity-grid">${(d.cards||[]).map((c,i)=>`
    <div class="parity-card" data-card="${i}" title="点击放大并查看历史">
      <div class="lb">${esc(c.label)} <span class="hint">点击放大 ↗</span></div>
      <div class="vl">${esc(c.value)}</div><div class="ch">${esc(c.chg)}</div>
      <div class="as">${esc(c.asof)}</div>${spark(c.series,c.color)}
      ${c.seriesLabel?`<div class="sl">${esc(c.seriesLabel)}</div>`:''}
    </div>`).join('')}</div>`;
  if(d.table) s+=`<div class="sec"><h3>中间价明细</h3>${table(d.table)}</div>`;
  if(d.foot) s+=`<div class="note" style="margin-top:12px">${esc(d.foot)}</div>`;
  return s;
}
"""

PARITY_MODAL_JS = """let parityState={idx:0,range:22};
function openParity(i){
  const r=REPORTS.find(x=>x.id===state.date)||REPORTS[0];
  if(!r||!r.tabs||!r.tabs.parity) return;
  parityState.idx=i;
  document.getElementById('pmodal').classList.add('open');
  renderParityModal();
}
function closeParity(){document.getElementById('pmodal').classList.remove('open');}
function setParityRange(n){parityState.range=n;renderParityModal();}
function renderParityModal(){
  const r=REPORTS.find(x=>x.id===state.date)||REPORTS[0];
  const d=r.tabs.parity, c=d.cards[parityState.idx], hist=d.history||[];
  const rows=hist.slice(-parityState.range);
  const vals=rows.map(x=>x[parityState.idx+1]);
  const col=parityState.idx===2?'240,184,102':'47,212,160';
  const lo=Math.min(...vals), hi=Math.max(...vals), span=(hi-lo)||1;
  const W=900,H=360,L=62,R=20,T=18,B=42;
  const pts=vals.map((v,i)=>[L+i*((W-L-R)/((vals.length-1)||1)),T+(1-(v-lo)/span)*(H-T-B)]);
  const line=pts.map(p=>p.join(',')).join(' L ');
  const grid=[0,1,2,3].map(k=>{
    const y=T+k*(H-T-B)/3, val=hi-k*span/3;
    return `<line x1="${L}" y1="${y}" x2="${W-R}" y2="${y}" stroke="rgba(255,255,255,.07)"/><text x="${L-8}" y="${y+4}" fill="#6d8194" font-size="11" text-anchor="end" font-family="monospace">${val.toFixed(4)}</text>`;
  }).join('');
  const xl=[0,Math.floor((rows.length-1)/2),rows.length-1].map(i=>
    `<text x="${pts[i][0]}" y="${H-12}" fill="#6d8194" font-size="11" text-anchor="middle" font-family="monospace">${rows[i][0].slice(5)}</text>`).join('');
  const svg=`<svg class="pmodal-chart" viewBox="0 0 ${W} ${H}" preserveAspectRatio="xMidYMid meet">
    ${grid}${xl}
    <path d="M ${line} L ${pts[pts.length-1][0]},${H-B} L ${L},${H-B} Z" fill="rgba(${col},.10)"/>
    <polyline points="${line}" fill="none" stroke="rgb(${col})" stroke-width="2.2" vector-effect="non-scaling-stroke"/>
    <circle cx="${pts[pts.length-1][0]}" cy="${pts[pts.length-1][1]}" r="4" fill="rgb(${col})"/>
  </svg>`;
  const trs=rows.slice().reverse().map((row,i,arr)=>{
    const v=row[parityState.idx+1];
    const prev=arr[i+1]?arr[i+1][parityState.idx+1]:null;
    const chg=prev==null?'—':`${((v-prev)*10000>=0?'+':'')}${((v-prev)*10000).toFixed(0)}`;
    return `<tr><td>${row[0]}</td><td>${v.toFixed(4)}</td><td>${chg}</td></tr>`;
  }).join('');
  document.getElementById('pmodalTitle').textContent=c.label;
  document.getElementById('pmodalSub').textContent=c.seriesLabel||c.asof;
  document.getElementById('pmodalBody').innerHTML=`
    <div class="pmodal-ranges">
      ${[[22,'近 1 月'],[66,'近 3 月'],[999,'全部历史']].map(([n,lb])=>
        `<button class="${parityState.range===n?'active':''}" onclick="setParityRange(${n})">${lb}</button>`).join('')}
    </div>
    ${svg}
    <div class="pmodal-stat"><span>区间最高 <b>${hi.toFixed(4)}</b></span><span>区间最低 <b>${lo.toFixed(4)}</b></span><span>最新 <b>${vals[vals.length-1].toFixed(4)}</b></span><span>样本 <b>${rows.length} 个交易日</b></span></div>
    <div class="pmodal-table"><table><thead><tr><th>日期</th><th>数值</th><th>日变动(点)</th></tr></thead><tbody>${trs}</tbody></table></div>
    <div class="note" style="margin-top:12px">来源：中国外汇交易中心（CFETS）人民币汇率中间价，经公开网关取数；EUR/USD 列为欧元中间价 ÷ 美元中间价的隐含交叉，非市场即期。</div>`;
}
"""

PARITY_MODAL_HTML = """<div class="pmodal" id="pmodal" onclick="if(event.target===this)closeParity()">
  <div class="pmodal-box">
    <div class="pmodal-head"><div><h3 id="pmodalTitle"></h3><div class="sub" id="pmodalSub"></div></div>
      <button class="pmodal-close" onclick="closeParity()" aria-label="关闭">×</button></div>
    <div id="pmodalBody"></div>
  </div>
</div>
"""


def upsert_currency(currencies: list, name: str, code: str, text: str) -> None:
    currencies[:] = [item for item in currencies if item.get("name") != name]
    new_item = {"name": name, "code": code, "text": text}
    for idx, item in enumerate(currencies):
        if item.get("name") == "欧元":
            currencies.insert(idx + 1, new_item)
            return
    currencies.append(new_item)


def main() -> None:
    src = HTML.read_text(encoding="utf-8")
    match = re.search(r"const REPORTS = (\[.*?\]);\n", src, re.S)
    if not match:
        raise SystemExit("未找到 REPORTS 数据块")
    reports = json.loads(match.group(1))

    for report in reports:
        if report["id"] not in ("2026-12-03", "2026-12-02"):
            continue
        for tab_key, text in (("daily", DAILY_EURCNY), ("monthly", MONTHLY_EURCNY)):
            tab = report["tabs"].get(tab_key)
            if not tab:
                continue
            extra = tab.setdefault("extra", {})
            upsert_currency(extra.setdefault("currencies", []), "欧元/人民币", "EURCNY", text)
            lines = extra.setdefault("marketLines", [])
            if not any(line.startswith("EUR/CNY ") for line in lines):
                lines.append(MARKET_LINE)
            if tab_key == "monthly":
                tab["events"] = EVENTS

        if report["id"] in ("2026-12-03", "2026-12-02"):
            parity = copy.deepcopy(PARITY_TAB)
            history = [row for row in PARITY_HISTORY if row[0] <= report["id"]]
            parity["history"] = history
            parity["cards"][0]["series"] = [row[1] for row in history]
            parity["cards"][1]["series"] = [row[2] for row in history]
            parity["cards"][2]["series"] = [row[3] for row in history]
            if report["id"] == "2026-12-02":
                parity["table"]["rows"] = [row for row in parity["table"]["rows"] if row[0] <= "12-02"]
                last = parity["table"]["rows"][-1]
                parity["cards"][0].update({"value": f"{last[1]:.4f}", "chg": f"较前日 {last[4]} 点", "asof": "2026-12-02 · 中国外汇交易中心"})
                parity["cards"][1].update({"value": f"{last[2]:.4f}", "chg": f"较前日 {last[5]} 点", "asof": "2026-12-02 · 中国外汇交易中心"})
                parity["cards"][2].update({"value": "1.0837", "chg": "7 日 +134 点", "asof": "2026-12-02 · 站内市场快照"})
            report["tabs"]["parity"] = parity

    new_reports = json.dumps(reports, ensure_ascii=False, separators=(",", ":"))
    src = src[: match.start(1)] + new_reports + src[match.end(1) :]

    if "if(d.events){" not in src:
        anchor = "      inner+=extraHTML(d.extra);\n"
        if anchor not in src:
            raise SystemExit("未找到渲染锚点 extraHTML(d.extra)")
        src = src.replace(anchor, anchor + EVENTS_RENDER, 1)

    if ".source-note{" not in src:
        src = src.replace("</style>", SOURCE_CSS + "</style>", 1)

    if ".parity-grid{" not in src:
        src = src.replace("</style>", PARITY_CSS + "</style>", 1)

    if "function parityHTML(" not in src:
        anchor = "function render(){"
        if anchor not in src:
            raise SystemExit("未找到 render 函数锚点")
        src = src.replace(anchor, PARITY_RENDER + anchor, 1)

    if "function openParity(" not in src:
        anchor = "function render(){"
        if anchor not in src:
            raise SystemExit("未找到 render 函数锚点（弹层）")
        src = src.replace(anchor, PARITY_MODAL_JS + anchor, 1)

    if 'id="pmodal"' not in src:
        src = src.replace("</body>", PARITY_MODAL_HTML + "</body>", 1)

    if ".parity-card').forEach" not in src:
        anchor = "  }));\n}\nfunction renderRail(){"
        if anchor not in src:
            raise SystemExit("未找到 render 结束锚点")
        src = src.replace(anchor,
            "  }));\n  content.querySelectorAll('.parity-card').forEach(el=>el.addEventListener('click',()=>openParity(+el.dataset.card)));\n}\nfunction renderRail(){",
            1)

    if "{key:'parity', label:'央行中间价走势'}" not in src:
        anchor = "  {key:'index', label:'货币指数'},\n"
        if anchor not in src:
            raise SystemExit("未找到 TABS 锚点")
        src = src.replace(anchor, anchor + "  {key:'parity', label:'央行中间价走势'},\n", 1)

    if "t.key==='parity'" not in src:
        anchor = "    else if(t.key==='index'){ inner=indexHTML(d); }\n"
        if anchor not in src:
            raise SystemExit("未找到 index 渲染分支锚点")
        src = src.replace(anchor, anchor + "    else if(t.key==='parity'){ inner=parityHTML(d); }\n", 1)

    if "const srcNote =" not in src:
        anchor = "  const tabs = `<div class=\"tabs\">"
        if anchor not in src:
            raise SystemExit("未找到 tabs 渲染锚点")
        src = src.replace(anchor, SOURCE_NOTE_JS + anchor, 1)
        src = src.replace("content.innerHTML=meta+tabs+panels;", "content.innerHTML=meta+tabs+srcNote+panels;", 1)

    HTML.write_text(src, encoding="utf-8")
    print(f"已更新 {HTML}")


if __name__ == "__main__":
    main()
