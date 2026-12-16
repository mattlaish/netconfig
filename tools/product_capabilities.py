"""Validate the approved capability catalogue and render its reviewable roadmap."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
JSON_FILE = "PRODUCT_CAPABILITIES.json"
MD_FILE = "PRODUCT_CAPABILITIES.md"


def validate(catalog, root=ROOT):
    errors = []
    statuses = set(catalog["status_meanings"])
    groups, items, original = set(), set(), []
    for group in catalog["groups"]:
        key = group["id"]
        if key in groups:
            errors.append("duplicate group: " + key)
        groups.add(key)
        if not group["items"]:
            errors.append("empty capability group: " + key)
        if group["original_item"] is not None:
            original.append(group["original_item"])
        if group["priority"] not in {"P0", "P1", "P2"}:
            errors.append("unknown priority: " + key)
        for item in group["items"]:
            ident = item["id"]
            if ident in items or not re.fullmatch(re.escape(key) + r"-\d{2}", ident):
                errors.append("duplicate or invalid item: " + ident)
            items.add(ident)
            if item["status"] not in statuses or not item["acceptance"].strip():
                errors.append("missing status or acceptance: " + ident)
            if item["status"] != "planned" and not item["evidence"]:
                errors.append("source claim without evidence: " + ident)
            for source in item["evidence"]:
                target = (root / source).resolve()
                if (Path(source).is_absolute() or ".." in Path(source).parts or "\\" in source
                        or not target.is_relative_to(root.resolve()) or not target.is_file()):
                    errors.append("missing or unsafe source: " + ident + " " + source)
    if sorted(original) != list(range(1, 11)):
        errors.append("original items 1 through 10 are not covered exactly once")
    assigned, phase_ids = set(), set()
    for phase in catalog["delivery_phases"]:
        if phase["id"] in phase_ids:
            errors.append("duplicate delivery phase: " + phase["id"])
        phase_ids.add(phase["id"])
        if set(phase["groups"]) - groups or set(phase["focus"]) - items:
            errors.append("unknown phase reference: " + phase["id"])
        assigned.update(phase["groups"])
    if assigned != groups:
        errors.append("some capability groups have no delivery/acceptance phase")
    for source in catalog["sources"]:
        if not source["url"].startswith("https://"):
            errors.append("reference must use HTTPS")
    return errors


def cell(text):
    return str(text).replace("|", r"\|").replace("\n", " ")


def render(catalog):
    counts = Counter(item["status"] for group in catalog["groups"] for item in group["items"])
    labels = {"source_present": "已有來源功能", "partial": "部分實作",
              "planned": "待實作", "review_required": "待核對"}
    out = [
        "# NetConfig 完整功能覆蓋與開發清單", "",
        f'更新：{catalog["updated"]}。由 PRODUCT_CAPABILITIES.json 產生。', "",
        catalog["scope"], "",
        "**這是已批准的完整開發範圍與現況清單，不是宣稱 160 項都已完成。**", "",
        "對照目標是 PRTG 的監控流程，以及 SolarWinds NPM／NTA／NCM、相關 SAM／虛擬化／IPAM／UDT 能力。"
        "各產品與版本並非單一相同功能包；正式文件用來核對範圍，本表的驗收條件由 NetConfig 需求制定。", "",
        catalog["source_status_note"], "",
        catalog["activation_rule"], "",
        catalog["planned_switch_note"], "",
        "## 現況分布", "",
        "數量不是成熟度或追平百分比；一個來源功能也可能仍缺廠牌、規模或實機驗收。", "",
        "| 狀態 | 項目數 | 定義 |", "| --- | ---: | --- |",
    ]
    for key, meaning in catalog["status_meanings"].items():
        out.append(f"| {labels[key]} | {counts[key]} | {cell(meaning)} |")
    out += ["", "## 分段交付", "",
            catalog.get("current_progress","下一個執行段：PARITY-01，先完成共用 Sensor／Channel 與真正 ICMP Ping。") + " "
            "現有資料庫增長、介面噪音、路由過期和 UI 缺陷也在清單中，不能用新增功能取代修正。", "",
            "| 分段 | 可操作結果 | 範圍 | 進度 |", "| --- | --- | --- | --- |"]
    for phase in catalog["delivery_phases"]:
        out.append(f'| {phase["id"]} | {cell(phase["title"])} | {", ".join(phase["groups"])} | {cell(phase.get("progress",phase["status"]))} |')
    out += ["", "## 共通完成條件", ""]
    out += [f"{i}. {text}" for i, text in enumerate(catalog["completion_rules"], 1)]
    out += ["", "## 每項功能與驗收條件", ""]
    for group in catalog["groups"]:
        old = f'原始清單第 {group["original_item"]} 項' if group["original_item"] else "補充產品能力"
        out += [f'### {group["id"]} · {group["title"]}', "",
                f'{old} · {group["priority"]} · 啟用方式／規劃：{group["activation"]}', "",
                "| ID | 功能 | 現況 | 完整驗收要達到的結果 |",
                "| --- | --- | --- | --- |"]
        for item in group["items"]:
            suffix = f'（{item["activation"]}）' if item.get("activation") else ""
            out.append(f'| {item["id"]} | {cell(item["title"] + suffix)} | '
                       f'{labels[item["status"]]} | {cell(item["acceptance"])} |')
        evidence = sorted({source for item in group["items"] for source in item["evidence"]})
        if evidence:
            out += ["", "已核對的來源入口：" + "、".join(
                f'[{Path(source).name}]({source})' for source in evidence) + "。"]
        out.append("")
    out += ["## 官方對照來源", "",
            "核對日期：2026-12-04。這些連結不代表每一家都提供本表所有細項。", ""]
    out += [f'- [{source["title"]}]({source["url"]})' for source in catalog["sources"]]
    out += ["", "## 版本與驗證界線", "",
            catalog.get("source_delivery_note",
                        "清單本身不代表所有功能已實作或通過正式上線驗證。"), ""]
    return "\n".join(out)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--write", action="store_true", help="Regenerate the Markdown from the approved JSON")
    mode.add_argument("--check", action="store_true", help="Validate JSON and check Markdown drift (default)")
    args = parser.parse_args(argv)
    catalog = json.loads((ROOT / JSON_FILE).read_text(encoding="utf-8"))
    errors = validate(catalog)
    if errors:
        raise SystemExit("\n".join(errors))
    body = render(catalog)
    target = ROOT / MD_FILE
    if args.write:
        target.write_text(body, encoding="utf-8", newline="\n")
    elif not target.is_file() or target.read_text(encoding="utf-8") != body:
        raise SystemExit("Capability Markdown drift; review JSON and regenerate explicitly with --write")
    count = sum(len(group["items"]) for group in catalog["groups"])
    print(f"Capability catalogue PASS: {len(catalog['groups'])} groups / {count} items / original 1–10 covered")


if __name__ == "__main__":
    main()
