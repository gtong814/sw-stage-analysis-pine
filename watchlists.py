from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable


@dataclass(frozen=True)
class WatchlistItem:
    code_5: str
    name: str
    sector: str
    group: str

    @property
    def code_4(self) -> str:
        return self.code_5[-4:]

    @property
    def yf_ticker(self) -> str:
        return f"{self.code_4}.HK"

    @property
    def tv_ticker(self) -> str:
        return f"HKEX:{self.code_4}"


ROBOTICS_WATCHLIST: list[tuple[str, str, str]] = [
    ("03952", "來福諧波", "核心零部件"),
    ("02590", "極智嘉-W", "機械人本體"),
    ("02432", "越疆", "機械人本體"),
    ("09880", "優必選", "機械人本體"),
    ("00179", "德昌電機控股", "核心零部件"),
    ("01651", "津上機床中國", "工業自動化"),
    ("02050", "三花智控", "核心零部件"),
    ("02692", "兆威機電", "核心零部件"),
    ("00558", "力勁科技", "核心零部件"),
    ("01286", "鷹普精密", "核心零部件"),
    ("02525", "禾賽-W", "感測器與視覺"),
    ("00992", "聯想集團", "跨界生態與巨頭"),
    ("00068", "群核科技", "AI晶片與算法"),
    ("02018", "瑞聲科技", "感測器與視覺"),
    ("06600", "臥安機械人", "機械人本體"),
    ("01478", "丘鈦科技", "感測器與視覺"),
    ("06810", "商米科技-W", "AI晶片與算法"),
    ("01316", "耐世特", "核心零部件"),
    ("01415", "高偉電子", "感測器與視覺"),
    ("00425", "敏實集團", "核心零部件"),
    ("02382", "舜宇光學科技", "感測器與視覺"),
    ("06088", "鴻騰精密", "感測器與視覺"),
    ("09660", "地平線機器人-W", "AI晶片與算法"),
    ("01810", "小米集團-W", "跨界生態與巨頭"),
    ("02533", "黑芝麻智能", "AI晶片與算法"),
    ("02498", "速騰聚創", "感測器與視覺"),
    ("00285", "比亞迪電子", "工業自動化"),
    ("06682", "第四範式", "AI晶片與算法"),
    ("00175", "吉利汽車", "跨界生態與巨頭"),
    ("02015", "理想汽車-W", "跨界生態與巨頭"),
    ("00697", "首程控股", "跨界生態與巨頭"),
    ("01211", "比亞迪股份", "跨界生態與巨頭"),
    ("01157", "中聯重科", "工業自動化"),
    ("00020", "商湯-W", "AI晶片與算法"),
    ("01882", "海天國際", "工業自動化"),
    ("09868", "小鵬汽車-W", "跨界生態與巨頭"),
    ("02252", "微創機器人-B", "機械人本體"),
    ("02121", "創新奇智", "AI晶片與算法"),
    ("02675", "精鋒醫療-B", "機械人本體"),
    ("03275", "微億智造", "機械人本體"),
    ("00631", "三一國際", "工業自動化"),
    ("01392", "海清智元", "AI晶片與算法"),
]

INSURANCE_WATCHLIST: list[tuple[str, str, str]] = [
    ("00376", "雲鋒金融", "保險"),
    ("06060", "眾安在綫", "保險"),
    ("02672", "白鴿在線", "保險"),
    ("06963", "陽光保險", "保險"),
    ("01828", "富衛集團", "保險"),
    ("01339", "中國人民保險集團", "保險"),
    ("00966", "中國太平", "保險"),
    ("02328", "中國財險", "保險"),
    ("02378", "保誠", "保險"),
    ("02318", "中國平安", "保險"),
    ("02628", "中國人壽", "保險"),
    ("00662", "亞洲金融", "保險"),
    ("01471", "眾淼控股", "保險"),
    ("02601", "中國太保", "保險"),
    ("01299", "友邦保險", "保險"),
    ("81299", "友邦保險-R", "保險"),
    ("82318", "中國平安-R", "保險"),
    ("02621", "手回集團", "保險"),
    ("01336", "新華保險", "保險"),
    ("01508", "中國再保險", "保險"),
    ("00945", "宏利金融-S", "保險"),
    ("00222", "閩信集團", "保險"),
]

HSBIO_EXTRA_WATCHLIST: list[tuple[str, str, str]] = [
    ("02563", "華昊中天醫藥-B", "醫療保健業"),
]


def load_hsbio_items(json_path: str | Path = "hsbio_constituents.json") -> list[WatchlistItem]:
    data = json.loads(Path(json_path).read_text(encoding="utf-8"))
    return [
        WatchlistItem(
            code_5=row["code_5"],
            name=row["name"],
            sector=row.get("sector", "醫療保健業"),
            group="hsbio",
        )
        for row in data.get("constituents", [])
    ]


def build_watchlists(json_path: str | Path = "hsbio_constituents.json") -> dict[str, list[WatchlistItem]]:
    robotics = [WatchlistItem(c, n, s, "robotics") for c, n, s in ROBOTICS_WATCHLIST]
    insurance = [WatchlistItem(c, n, s, "insurance") for c, n, s in INSURANCE_WATCHLIST]
    hsbio = load_hsbio_items(json_path)
    return {
        "robotics": robotics,
        "insurance": insurance,
        "hsbio": hsbio,
    }


def dedupe_by_code(items: Iterable[WatchlistItem]) -> list[WatchlistItem]:
    seen: set[str] = set()
    result: list[WatchlistItem] = []
    for item in items:
        if item.code_5 not in seen:
            seen.add(item.code_5)
            result.append(item)
    return result
