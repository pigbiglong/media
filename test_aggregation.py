# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/test_aggregation.py
# GitHub: https://github.com/NanmiCoder
# Licensed under NON-COMMERCIAL LEARNING LICENSE 1.1
#

# 声明：本代码仅供学习和研究目的使用。使用者应遵守以下原则：
# 1. 不得用于任何商业用途。
# 2. 使用时应遵守目标平台的使用条款和robots.txt规则。
# 3. 不得进行大规模爬取或对平台造成运营干扰。
# 4. 应合理控制请求频率，避免给目标平台带来不必要的负担。
# 5. 不得用于任何非法或不当的用途。
#
# 详细许可条款请参阅项目根目录下的LICENSE文件。
# 使用本代码即表示您同意遵守上述原则和LICENSE中的所有条款。

"""
测试数据汇总功能

使用已有数据测试统一数据存储和汇总功能
"""

import asyncio
import json
from pathlib import Path

from tools.data_aggregator import DataAggregator
from tools.data_transformer import DataTransformer
from database.unified_models import PlatformEnum


async def test_aggregate_existing_data():
    """测试汇总已有数据"""

    print("=" * 60)
    print("测试跨平台数据汇总功能")
    print("=" * 60)

    # 创建数据汇总器
    aggregator = DataAggregator(search_keyword="英国留学")

    print("\n1. 正在扫描数据目录...")
    base_dir = Path("data")
    platforms = [
        p for p in base_dir.iterdir()
        if p.is_dir() and PlatformEnum.is_valid(p.name)
    ]

    print(f"   找到平台数据目录: {[p.name for p in platforms]}")

    print("\n2. 开始汇总数据...")
    statistics = await aggregator.aggregate_from_files()

    print(f"   ✓ 汇总完成!")
    print(f"   - 总内容数: {statistics.total_contents}")
    print(f"   - 总评论数: {statistics.total_comments}")
    print(f"   - 涉及平台: {', '.join(statistics.platforms)}")

    print("\n3. 各平台统计:")
    for platform, stats in statistics.platform_stats.items():
        platform_name = PlatformEnum.get_platform_name(platform)
        print(f"   {platform_name}:")
        print(f"     - 内容数: {stats['contents']}")
        print(f"     - 评论数: {stats['comments']}")
        print(f"     - 总点赞数: {stats['total_likes']}")

    print("\n4. 热门内容 TOP 5:")
    for i, content in enumerate(statistics.top_contents[:5], 1):
        platform_name = PlatformEnum.get_platform_name(content['platform'])
        print(f"   {i}. [{platform_name}] {content['title'][:50]}...")
        print(f"      点赞: {content['like_count']}, 评论: {content['comment_count']}")

    if statistics.trending_topics:
        print("\n5. 热门话题 TOP 10:")
        for i, topic in enumerate(statistics.trending_topics[:10], 1):
            print(f"   {i}. #{topic}#")

    print("\n6. 保存汇总数据...")
    files = await aggregator.aggregate_and_save()

    print("   ✓ 数据已保存:")
    if "json" in files:
        for data_type, filepath in files["json"].items():
            print(f"     - JSON ({data_type}): {filepath}")
    if "excel" in files:
        print(f"     - Excel: {files['excel']}")

    # 保存统计报告
    stats_file = Path("data/aggregated/statistics.json")
    stats_file.parent.mkdir(parents=True, exist_ok=True)
    with open(stats_file, "w", encoding="utf-8") as f:
        json.dump(statistics.to_dict(), f, ensure_ascii=False, indent=2)
    print(f"     - 统计报告: {stats_file}")

    print("\n" + "=" * 60)
    print("测试完成! 🎉")
    print("=" * 60)

    return statistics


async def test_transform_xhs_data():
    """测试转换小红书数据"""
    print("\n\n" + "=" * 60)
    print("测试小红书数据转换")
    print("=" * 60)

    # 读取小红书数据
    xhs_content_file = Path("data/xhs/json/search_contents_2026-01-15.json")

    if not xhs_content_file.exists():
        print(f"   ✗ 文件不存在: {xhs_content_file}")
        return

    with open(xhs_content_file, "r", encoding="utf-8") as f:
        raw_data = json.load(f)

    print(f"\n1. 读取到 {len(raw_data)} 条原始数据")

    # 转换第一条数据
    if raw_data:
        sample = raw_data[0]
        print("\n2. 原始数据示例:")
        print(f"   - note_id: {sample.get('note_id')}")
        print(f"   - title: {sample.get('title')[:50]}...")
        print(f"   - liked_count: {sample.get('liked_count')}")

        # 转换为统一格式
        unified = DataTransformer.transform_content("xhs", sample)

        print("\n3. 转换后的统一格式:")
        print(f"   - platform: {unified.platform}")
        print(f"   - content_id: {unified.content_id}")
        print(f"   - title: {unified.title[:50]}...")
        print(f"   - like_count: {unified.like_count} (类型: {type(unified.like_count)})")
        print(f"   - comment_count: {unified.comment_count} (类型: {type(unified.comment_count)})")

        print("\n   ✓ 转换成功!")


if __name__ == "__main__":
    # 运行测试
    asyncio.run(test_transform_xhs_data())
    asyncio.run(test_aggregate_existing_data())
