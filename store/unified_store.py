# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/store/unified_store.py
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
统一存储接口 - 支持跨平台数据的统一存储

该模块实现了将统一格式的跨平台数据保存为 JSON 和 Excel 文件的功能。
"""

import asyncio
import json
import os
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill
from openpyxl.utils.dataframe import dataframe_to_rows

from database.unified_models import (
    UnifiedContent,
    UnifiedComment,
    UnifiedCreator,
    AggregateStatistics,
)
from tools import utils


class UnifiedStore:
    """统一数据存储类"""

    def __init__(self, search_keyword: str = ""):
        """
        初始化统一存储

        Args:
            search_keyword: 搜索关键词
        """
        self.search_keyword = search_keyword
        self.contents: List[UnifiedContent] = []
        self.comments: List[UnifiedComment] = []
        self.creators: List[UnifiedCreator] = []

        # 输出目录
        self.output_dir = Path("data") / "aggregated"
        self.output_dir.mkdir(parents=True, exist_ok=True)

        # 当前日期
        self.current_date = utils.get_current_date()

    async def save_content(self, content: UnifiedContent) -> None:
        """保存单条内容数据"""
        self.contents.append(content)

    async def save_comment(self, comment: UnifiedComment) -> None:
        """保存单条评论数据"""
        self.comments.append(comment)

    async def save_creator(self, creator: UnifiedCreator) -> None:
        """保存单条创作者数据"""
        self.creators.append(creator)

    async def batch_save_contents(
        self, contents: List[UnifiedContent]
    ) -> None:
        """批量保存内容数据"""
        self.contents.extend(contents)

    async def batch_save_comments(
        self, comments: List[UnifiedComment]
    ) -> None:
        """批量保存评论数据"""
        self.comments.extend(comments)

    async def batch_save_creators(
        self, creators: List[UnifiedCreator]
    ) -> None:
        """批量保存创作者数据"""
        self.creators.extend(creators)

    async def save_json(self) -> Dict[str, str]:
        """
        保存为 JSON 格式

        Returns:
            保存的文件路径字典
        """
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        # 构建数据结构
        data = {
            "search_keyword": self.search_keyword,
            "crawl_time": timestamp,
            "total_contents": len(self.contents),
            "total_comments": len(self.comments),
            "total_creators": len(self.creators),
            "contents": [content.to_dict() for content in self.contents],
            "comments": [comment.to_dict() for comment in self.comments],
            "creators": [creator.to_dict() for creator in self.creators],
        }

        # 保存内容数据
        content_file = (
            self.output_dir
            / f"all_platforms_contents_{self.current_date}.json"
        )
        async with self._async_file_write(content_file) as f:
            await f.write(
                json.dumps(
                    {
                        **data,
                        "data_type": "contents",
                        "items": data["contents"],
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )

        # 保存评论数据
        comment_file = (
            self.output_dir
            / f"all_platforms_comments_{self.current_date}.json"
        )
        async with self._async_file_write(comment_file) as f:
            await f.write(
                json.dumps(
                    {
                        **data,
                        "data_type": "comments",
                        "items": data["comments"],
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )

        # 保存创作者数据
        creator_file = (
            self.output_dir
            / f"all_platforms_creators_{self.current_date}.json"
        )
        async with self._async_file_write(creator_file) as f:
            await f.write(
                json.dumps(
                    {
                        **data,
                        "data_type": "creators",
                        "items": data["creators"],
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )

        return {
            "contents": str(content_file),
            "comments": str(comment_file),
            "creators": str(creator_file),
        }

    async def save_excel(self) -> str:
        """
        保存为 Excel 格式

        Returns:
            Excel 文件路径
        """
        excel_file = (
            self.output_dir
            / f"all_platforms_aggregated_{self.current_date}.xlsx"
        )

        # 创建 Excel 工作簿
        wb = Workbook()

        # 删除默认的 Sheet
        if "Sheet" in wb.sheetnames:
            del wb["Sheet"]

        # 创建 Contents Sheet
        if self.contents:
            self._create_contents_sheet(wb)

        # 创建 Comments Sheet
        if self.comments:
            self._create_comments_sheet(wb)

        # 创建 Creators Sheet
        if self.creators:
            self._create_creators_sheet(wb)

        # 创建 Statistics Sheet
        self._create_statistics_sheet(wb)

        # 保存文件
        wb.save(excel_file)

        return str(excel_file)

    def _create_contents_sheet(self, wb: Workbook) -> None:
        """创建内容数据 Sheet"""
        ws = wb.create_sheet("Contents")

        # 准备数据
        data = [content.to_dict() for content in self.contents]

        # 展开平台特有数据
        for item in data:
            specific_data = item.pop("platform_specific_data", {})
            item.update({f"specific_{k}": v for k, v in specific_data.items()})

        # 转换为 DataFrame
        df = pd.DataFrame(data)

        # 调整列顺序（重要列在前）
        priority_columns = [
            "platform",
            "content_id",
            "content_type",
            "title",
            "description",
            "user_nickname",
            "like_count",
            "comment_count",
            "share_count",
            "view_count",
            "collect_count",
            "create_time",
            "url",
        ]

        # 只添加存在的列
        columns_order = [
            col for col in priority_columns if col in df.columns
        ] + [col for col in df.columns if col not in priority_columns]

        df = df[columns_order]

        # 写入 Excel
        self._write_dataframe_to_sheet(ws, df, "跨平台内容汇总")

    def _create_comments_sheet(self, wb: Workbook) -> None:
        """创建评论数据 Sheet"""
        ws = wb.create_sheet("Comments")

        # 准备数据
        data = [comment.to_dict() for comment in self.comments]

        # 展开平台特有数据
        for item in data:
            specific_data = item.pop("platform_specific_data", {})
            item.update({f"specific_{k}": v for k, v in specific_data.items()})

        # 转换为 DataFrame
        df = pd.DataFrame(data)

        # 调整列顺序
        priority_columns = [
            "platform",
            "comment_id",
            "content_id",
            "content",
            "user_nickname",
            "like_count",
            "sub_comment_count",
            "create_time",
        ]

        columns_order = [
            col for col in priority_columns if col in df.columns
        ] + [col for col in df.columns if col not in priority_columns]

        df = df[columns_order]

        # 写入 Excel
        self._write_dataframe_to_sheet(ws, df, "跨平台评论汇总")

    def _create_creators_sheet(self, wb: Workbook) -> None:
        """创建创作者数据 Sheet"""
        ws = wb.create_sheet("Creators")

        # 准备数据
        data = [creator.to_dict() for creator in self.creators]

        # 展开平台特有数据
        for item in data:
            specific_data = item.pop("platform_specific_data", {})
            item.update({f"specific_{k}": v for k, v in specific_data.items()})

        # 转换为 DataFrame
        df = pd.DataFrame(data)

        # 调整列顺序
        priority_columns = [
            "platform",
            "user_id",
            "nickname",
            "description",
            "fans_count",
            "follows_count",
            "interaction_count",
            "url",
        ]

        columns_order = [
            col for col in priority_columns if col in df.columns
        ] + [col for col in df.columns if col not in priority_columns]

        df = df[columns_order]

        # 写入 Excel
        self._write_dataframe_to_sheet(ws, df, "跨平台创作者汇总")

    def _create_statistics_sheet(self, wb: Workbook) -> None:
        """创建统计数据 Sheet"""
        ws = wb.create_sheet("Statistics")

        # 基础信息
        ws["A1"] = "跨平台数据统计报告"
        ws["A1"].font = Font(size=16, bold=True)
        ws.merge_cells("A1:B1")

        ws["A3"] = "搜索关键词"
        ws["B3"] = self.search_keyword
        ws["A4"] = "爬取时间"
        ws["B4"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ws["A5"] = "总内容数"
        ws["B5"] = len(self.contents)
        ws["A6"] = "总评论数"
        ws["B6"] = len(self.comments)
        ws["A7"] = "总创作者数"
        ws["B7"] = len(self.creators)

        # 各平台统计
        ws["A9"] = "各平台数据统计"
        ws["A9"].font = Font(size=14, bold=True)

        platform_stats = self._calculate_platform_stats()

        row = 10
        ws[f"A{row}"] = "平台"
        ws[f"B{row}"] = "内容数"
        ws[f"C{row}"] = "评论数"
        ws[f"D{row}"] = "创作者数"
        ws[f"E{row}"] = "平均点赞数"

        # 设置表头样式
        for col in ["A", "B", "C", "D", "E"]:
            cell = ws[f"{col}{row}"]
            cell.font = Font(bold=True)
            cell.fill = PatternFill(
                start_color="CCE5FF", end_color="CCE5FF", fill_type="solid"
            )

        row += 1
        for platform, stats in platform_stats.items():
            ws[f"A{row}"] = platform
            ws[f"B{row}"] = stats["content_count"]
            ws[f"C{row}"] = stats["comment_count"]
            ws[f"D{row}"] = stats["creator_count"]
            ws[f"E{row}"] = stats["avg_likes"]
            row += 1

        # 调整列宽
        ws.column_dimensions["A"].width = 15
        ws.column_dimensions["B"].width = 15
        ws.column_dimensions["C"].width = 15
        ws.column_dimensions["D"].width = 15
        ws.column_dimensions["E"].width = 15

    def _calculate_platform_stats(self) -> Dict[str, Dict[str, Any]]:
        """计算各平台统计数据"""
        stats = {}

        # 统计内容数据
        for content in self.contents:
            platform = content.platform
            if platform not in stats:
                stats[platform] = {
                    "content_count": 0,
                    "comment_count": 0,
                    "creator_count": 0,
                    "total_likes": 0,
                }
            stats[platform]["content_count"] += 1
            stats[platform]["total_likes"] += content.like_count

        # 统计评论数据
        for comment in self.comments:
            platform = comment.platform
            if platform in stats:
                stats[platform]["comment_count"] += 1

        # 统计创作者数据
        creator_set = {
            (creator.platform, creator.user_id) for creator in self.creators
        }
        for platform, _ in creator_set:
            if platform in stats:
                stats[platform]["creator_count"] += 1

        # 计算平均点赞数
        for platform in stats:
            if stats[platform]["content_count"] > 0:
                stats[platform]["avg_likes"] = (
                    stats[platform]["total_likes"]
                    / stats[platform]["content_count"]
                )
            else:
                stats[platform]["avg_likes"] = 0

        return stats

    def _write_dataframe_to_sheet(
        self, ws, df: pd.DataFrame, title: str
    ) -> None:
        """将 DataFrame 写入工作表"""
        # 写入标题
        ws["A1"] = title
        ws["A1"].font = Font(size=14, bold=True)

        # 写入数据
        for r_idx, row in enumerate(
            dataframe_to_rows(df, index=False, header=True), start=2
        ):
            for c_idx, value in enumerate(row, start=1):
                cell = ws.cell(row=r_idx, column=c_idx, value=value)

                # 设置表头样式
                if r_idx == 2:
                    cell.font = Font(bold=True)
                    cell.fill = PatternFill(
                        start_color="E6F2FF", end_color="E6F2FF", fill_type="solid"
                    )
                    cell.alignment = Alignment(horizontal="center", vertical="center")

        # 自动调整列宽
        for column in ws.columns:
            max_length = 0
            column_letter = column[0].column_letter
            for cell in column:
                try:
                    if len(str(cell.value)) > max_length:
                        max_length = len(str(cell.value))
                except:
                    pass
            adjusted_width = min(max_length + 2, 50)
            ws.column_dimensions[column_letter].width = adjusted_width

    def _async_file_write(self, filepath: Path):
        """异步文件写入上下文管理器"""
        import aiofiles
        import asyncio

        class AsyncFileContext:
            def __init__(self, filepath):
                self.filepath = filepath
                self.file = None

            async def __aenter__(self):
                self.file = await aiofiles.open(self.filepath, mode="w", encoding="utf-8")
                return self.file

            async def __aexit__(self, exc_type, exc_val, exc_tb):
                if self.file:
                    await self.file.close()

        return AsyncFileContext(filepath)

    def get_statistics(self) -> Dict[str, Any]:
        """获取统计信息"""
        return {
            "search_keyword": self.search_keyword,
            "total_contents": len(self.contents),
            "total_comments": len(self.comments),
            "total_creators": len(self.creators),
            "platform_stats": self._calculate_platform_stats(),
        }

    def clear(self) -> None:
        """清空缓存数据"""
        self.contents.clear()
        self.comments.clear()
        self.creators.clear()
