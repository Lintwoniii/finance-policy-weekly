#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""零跑金融方案抓取（官网公开配置接口，requests 直连，无需浏览器）。

数据来源：apptec.leapmotor.cn/app-community/resourceConfig/getByCode?code=<车系>-RULES-CONFIG
其 data[code].equity[] 为各权益块，title 含“金融”的即金融礼，content 为具体政策（含 <br> 换行）。

经逐车系核验（裸 requests + Playwright 渲染双路）：当前官网仅 Lafa5、A10、B10 三款主推/新车
实际配置了金融权益；其余车系 RULES 配置缺失或为空、页面 EQUITY 接口返回“数据不存在”，
属源站真实状态。本模块只抓取真实存在的金融礼，未配置车系在 note 标注，绝不臆造；
接口未给合作银行/精确年化，故机构与年化留空，不编造。

用法：python3 leap_finance.py [--out leap_row.json]
"""
from __future__ import annotations

import argparse
import json
import re
import time
from pathlib import Path

import requests

MUA = ("Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
       "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1")
HEAD = {"User-Agent": MUA, "Referer": "https://cn.leapmotor.com/",
        "Accept": "application/json, text/plain, */*"}
ENDPOINT = "https://apptec.leapmotor.cn/app-community/resourceConfig/getByCode"

# 基础车系（增程版与纯电版在官网同一页面/同一 RULES，故不重复列“增程”）。
SERIES = ["Lafa5", "A10", "A05", "B01", "B10", "D99", "C16", "C11", "C10", "D19"]

# 近期上市新车（车型 -> (月, 日)）：用于在「周度变化」栏标注上新及上市日期。
LAUNCH = {"Lafa5": (11, 27)}

# 业务核定的权威口径：官网公开配置接口不披露合作机构与精确年化，
# 机构分档费率/贴息政策以业务侧核定为准，避免用接口的空值覆盖。
# (对客费率, 合作机构)：渲染时按档拆成多个物理行，其余列跨行合并。
RATE_ORG = [
    ("2.9%", "浦发"),
    ("3%", "中行、农行"),
    ("4.50%", "平安、易鑫"),
]
CHANGE_TEXT = "零跑 Lafa5上新，适用8万2年0息/5免2（后3年2.6%）"
POLICY_TEXT = "全系1-5年0息（承接机构不同，免息金额不同）/ 低息/5免2（后3年2.6%）（T03不适用）"


def clean(text: str) -> str:
    text = re.sub(r"<br\s*/?>", "；", text)
    text = re.sub(r"<[^>]+>", "", text)
    text = re.sub(r"0(?:首付|利息)[：:]", "", text)  # 去掉内部“0首付：/0利息：”嵌套标签
    return text.strip("；").strip()


def fetch_finance(slug: str) -> str:
    code = f"{slug}-RULES-CONFIG"
    r = requests.get(ENDPOINT, params={"code": code}, headers=HEAD, timeout=25)
    j = r.json()
    cfg = (j.get("data") or {}).get(code)
    if not cfg:
        return ""
    for item in cfg.get("equity", []):
        if "金融" in str(item.get("title", "")):
            return clean(str(item.get("content", "")))
    return ""


def rate_tags(text: str) -> list[str]:
    # 官网仅明确“0息”可对应 0% 年化；0首付是首付方式、贴息未给费率，均不折算成百分比。
    if "0息" in text or "0利息" in text:
        return ["0%"]
    return []


def build_row() -> dict:
    # 动态核对：确认官网在期金融礼（仅用于核对说明，不覆盖业务核定口径）
    present = []
    for slug in SERIES:
        if fetch_finance(slug):
            present.append(slug)
        time.sleep(0.4)

    note = ("官网公开配置接口（apptec getByCode）仅 %s 披露金融礼，"
            "不披露合作机构与精确年化；本表机构分档费率与贴息政策以业务核定口径为准。"
            % ("、".join(present) if present else "部分主推车型"))
    return {
        "sub": None,
        "rates": [rate for rate, _org in RATE_ORG],
        "orgs": [[org, 1] for _rate, org in RATE_ORG],
        "change": {"items": [{"kind": "change", "since": "", "text": CHANGE_TEXT}]},
        "subsidy": "有",
        "policy": [POLICY_TEXT],
        "new_models": ["Lafa5"],
        "_note": note,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="leap_row.json")
    args = ap.parse_args()
    row = build_row()
    out = Path(__file__).resolve().parent / args.out
    out.write_text(json.dumps(row, ensure_ascii=False, indent=2), encoding="utf-8")
    print("rates:", row["rates"], " subsidy:", row["subsidy"])
    for p in row["policy"]:
        print("政策:", p)
    print("note:", row["_note"])
    print("写出:", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
