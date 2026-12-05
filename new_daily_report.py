#!/usr/bin/env python3
"""Scaffold an AI Craft daily report （日报） from the standard template.

Creates ~/workspace/ai-craft/日报-YYYY-MM-DD.md with the fixed sections
required by the channel data-ledger format spec §2:
  已发布 / 已定时 / 互动 / 回评值班 / 巡场记录 / 事故与修复 / 数据快照 /
  库存与排期 / 待办 / 今日复盘
（回评值班与巡场记录的字段口径见 data-ledger-format.md §4.2 与 §4.1。）
plus the 10:00 / 15:00 / 20:00 anchor-slot checklist.

Usage:
  new_daily_report.py                # today (Asia/Shanghai)
  new_daily_report.py 2026-11-26     # explicit date
  new_daily_report.py --out /some/dir 2026-11-26
  new_daily_report.py --force        # overwrite an existing file

Refuses to overwrite an existing report unless --force is given.
Exit codes: 0 = file created; 2 = usage error / bad arguments;
3 = report already exists (rerun with --force to overwrite).
"""

import argparse
import datetime as dt
import sys
from pathlib import Path

try:
    from zoneinfo import ZoneInfo

    TZ = ZoneInfo("Asia/Shanghai")
except Exception:  # pragma: no cover - zoneinfo is stdlib on py>=3.9
    TZ = dt.timezone(dt.timedelta(hours=8), "Asia/Shanghai")

DEFAULT_OUT = Path.home() / "workspace" / "ai-craft"

TEMPLATE = """# AI Craft 日报 — {date}（进行中，20:00 收尾）

## 槽位锚点
- [ ] 10:00 核验档：到点内容公开回读 / YouTube 置顶钩子评论 / 数据首波
- [ ] 15:00 核验档：热点深度内容 / 互动推进 / 数据回读
- [ ] 20:00 收尾档：全量核验 / 日报定稿

## 已发布
（逐条：标题 — 平台 — 链接 — 上线证据（回读状态）。无则写「无」。）

## 已定时
（逐条：标题 — 目标时间 — 三平台回读证据：YouTube 列表「已排定时间」/ X 定时列表行 / TikTok 列表预约字样。无则写「无」。）

## 互动
- X 深度回复：（对象 + 我们的回复 URL）
- X 引用帖：（原帖 + 引用 URL）
- X 点赞 / 新关注：（对象）
- YouTube 评论：（视频 + 要点 + 已回读在线）
- TikTok 评论 / 点赞：（对象）

## 回评值班
（自家帖观众评论逐条回复，口径见 data-ledger-format.md §4.2；未回复数目标恒为 0，非 0 必写原因。无评论写「无」。）

| 内容 / 平台 / 链接 | 评论总数（回读） | 已回复 | 未回复与原因 | 值班槽位 |
|---|---|---|---|---|
|  |  |  |  |  |

## 巡场记录
（每轮 top-3 赛道赢家 + 1 条平庸帖基线，口径见 data-ledger-format.md §4.1；三比率抓取时当场算出。无巡场写「无」。）

| 帖子（平台 / 作者 / 粉丝量级 / 帖龄） | 形式 / 钩子类型 | 浏览 / 点赞 / 收藏 / 转发 / 回复 | 收藏:点赞 | 转发:浏览 | 回复:浏览 | 机制归因（假设） |
|---|---|---|---|---|---|---|
| （赢家 1） |  |  |  |  |  |  |
| （赢家 2） |  |  |  |  |  |  |
| （赢家 3） |  |  |  |  |  |  |
| （平庸基线） |  |  |  |  |  |  |

## 事故与修复
（发生了什么 — 根因 — 处置 — 是否闭环。无则写「无」。）

## 数据快照
（当日回读数字，逐项带口径 + 回读时间；每组配一句结论。明细同步记入 资产库/数据账/播放数据账.md。）
- YouTube：
- X：
- TikTok：

## 库存与排期
- 成品库存：__ 条（红线 <2 条标 ⚠️）
- 已定时待发：覆盖至 ____-__-__（红线 <2 天标 ⚠️）
- 脚本库存：__ 条

## 待办
- [ ] （未完成项 + 下一步 + 时间点）

## 今日复盘
- 踩的坑：
- 学到的：
- 改的规则：（注明落点：运营手册 / 方法库 <文件> / skill 章节）
"""


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Scaffold an AI Craft daily report.")
    parser.add_argument("date", nargs="?", help="YYYY-MM-DD (default: today, Asia/Shanghai)")
    parser.add_argument("--out", default=str(DEFAULT_OUT), help="output directory")
    parser.add_argument("--force", action="store_true", help="overwrite if the file exists")
    args = parser.parse_args(argv)

    if args.date:
        try:
            day = dt.date.fromisoformat(args.date)
        except ValueError:
            print(f"ERROR: bad date {args.date!r}, expected YYYY-MM-DD")
            return 2
    else:
        day = dt.datetime.now(TZ).date()

    out_dir = Path(args.out).expanduser()
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"日报-{day.isoformat()}.md"

    if path.exists() and not args.force:
        print(f"EXISTS: {path} (use --force to overwrite)")
        return 3

    path.write_text(TEMPLATE.format(date=day.isoformat()), encoding="utf-8")
    print(f"CREATED: {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
