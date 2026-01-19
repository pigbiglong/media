# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/tools/data_aggregator.py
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
数据汇总工具 - 汇总各平台数据并生成统计报告
"""

import json
from pathlib import Path
from typing import Dict, List, Any, Optional
from collections import Counter

from database.unified_models import AggregateStatistics, PlatformEnum
from tools.data_transformer import DataTransformer
from store.unified_store import UnifiedStore


class DataAggregator:
    """数据汇总器 - 聚合多平台数据并生成统计"""

    def __init__(self, search_keyword: str = ""):
        """
        初始化数据汇总器

        Args:
            search_keyword: 搜索关键词
        """
        self.search_keyword = search_keyword
        self.store = UnifiedStore(search_keyword)

    async def aggregate_from_files(
        self, data_dirs: List[str] = None
    ) -> AggregateStatistics:
        """
        从已有数据文件中聚合数据

        Args:
            data_dirs: 数据目录列表，默认为 ./data/ 下的所有平台目录

        Returns:
            AggregateStatistics: 聚合统计数据
        """
        if data_dirs is None:
            # 默认扫描 data 目录下的所有平台数据
            base_dir = Path("data")
            data_dirs = [
                str(base_dir / platform)
                for platform in PlatformEnum.all_platforms()
                if (base_dir / platform).exists()
            ]

        all_contents = []
        all_comments = []
        all_creators = []

        # 遍历各平台数据目录
        for data_dir in data_dirs:
            platform = Path(data_dir).name
            if not PlatformEnum.is_valid(platform):
                continue

            # 读取 JSON 数据
            json_dir = Path(data_dir) / "json"
            if not json_dir.exists():
                continue

            # 读取内容数据
            content_files = list(json_dir.glob("*contents*.json"))
            for file in content_files:
                try:
                    with open(file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        if isinstance(data, list):
                            # 转换并添加到汇总
                            unified_contents = [
                                DataTransformer.transform_content(platform, item)
                                for item in data
                            ]
                            all_contents.extend(unified_contents)
                except Exception as e:
                    print(f"Error reading {file}: {e}")

            # 读取评论数据
            comment_files = list(json_dir.glob("*comments*.json"))
            for file in comment_files:
                try:
                    with open(file, "r", encoding="utf-8") as f:
                        data = json.load(f)
                        if isinstance(data, list):
                            unified_comments = [
                                DataTransformer.transform_comment(platform, item)
                                for item in data
                            ]
                            all_comments.extend(unified_comments)
                except Exception as e:
                    print(f"Error reading {file}: {e}")

        # 保存到统一存储
        await self.store.batch_save_contents(all_contents)
        await self.store.batch_save_comments(all_comments)

        # 生成统计信息
        statistics = self._generate_statistics(all_contents, all_comments)

        return statistics

    async def aggregate_and_save(self) -> Dict[str, str]:
        """
        汇总数据并保存为 JSON 和 Excel

        Returns:
            保存的文件路径字典
        """
        # 保存 JSON
        json_files = await self.store.save_json()

        # 保存 Excel
        excel_file = await self.store.save_excel()

        return {
            "json": json_files,
            "excel": excel_file,
        }

    def _generate_statistics(
        self, contents: List, comments: List
    ) -> AggregateStatistics:
        """
        生成统计信息

        Args:
            contents: 统一格式的内容列表
            comments: 统一格式的评论列表

        Returns:
            AggregateStatistics: 统计数据
        """
        from datetime import datetime

        # 基础统计
        platform_stats = {}
        top_contents = []
        trending_topics = []

        # 按平台统计
        for content in contents:
            platform = content.platform
            if platform not in platform_stats:
                platform_stats[platform] = {
                    "contents": 0,
                    "comments": 0,
                    "total_likes": 0,
                }
            platform_stats[platform]["contents"] += 1
            platform_stats[platform]["total_likes"] += content.like_count

        # 按平台统计评论数
        for comment in comments:
            platform = comment.platform
            if platform in platform_stats:
                platform_stats[platform]["comments"] += 1

        # 找出热度最高的内容
        sorted_contents = sorted(
            contents, key=lambda x: x.like_count, reverse=True
        )
        top_contents = [
            {
                "platform": c.platform,
                "content_id": c.content_id,
                "title": c.title,
                "like_count": c.like_count,
                "comment_count": c.comment_count,
                "url": c.url,
            }
            for c in sorted_contents[:10]
        ]

        # 提取热门话题（从标签中）
        all_tags = []
        for content in contents:
            # 从描述中提取话题标签
            import re
            tags = re.findall(r'#(\S+)#', content.description)
            all_tags.extend(tags)

        # 统计热门话题
        tag_counter = Counter(all_tags)
        trending_topics = [tag for tag, count in tag_counter.most_common(20)]

        # 构建统计对象
        statistics = AggregateStatistics(
            search_keyword=self.search_keyword,
            crawl_time=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            platforms=list(platform_stats.keys()),
            total_contents=len(contents),
            total_comments=len(comments),
            total_creators=0,  # 暂不统计创作者
            platform_stats=platform_stats,
            top_contents=top_contents,
            trending_topics=trending_topics,
        )

        return statistics

    def get_store(self) -> UnifiedStore:
        """获取统一存储对象"""
        return self.store
