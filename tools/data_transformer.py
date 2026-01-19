# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/tools/data_transformer.py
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
数据转换器 - 将各平台原始数据转换为统一格式

该模块实现了从不同平台的数据结构到统一数据模型的转换，
包括字段映射、数据类型标准化、时间格式统一等功能。
"""

import re
from typing import Dict, Any, List, Optional
from datetime import datetime

from database.unified_models import (
    UnifiedContent,
    UnifiedComment,
    UnifiedCreator,
    PlatformEnum,
)


class DataTransformer:
    """跨平台数据转换器"""

    # 平台字段映射配置
    PLATFORM_FIELD_MAPS = {
        "xhs": {
            "content_id": "note_id",
            "content_type": "type",
            "create_time": "time",
            "update_time": "last_update_time",
        },
        "dy": {
            "content_id": "aweme_id",
            "content_type": "video_type",
            "create_time": "create_time",
            "update_time": "last_update_time",
        },
        "ks": {
            "content_id": "photo_id",
            "content_type": "type",
            "create_time": "timestamp",
            "update_time": "last_update_time",
        },
        "bili": {
            "content_id": "video_id",
            "content_type": "video_type",
            "create_time": "pubtime",
            "update_time": "last_update_time",
        },
        "wb": {
            "content_id": "note_id",
            "content_type": "type",
            "create_time": "created_at",
            "update_time": "last_update_time",
        },
        "tieba": {
            "content_id": "thread_id",
            "content_type": "type",
            "create_time": "create_time",
            "update_time": "last_update_time",
        },
        "zhihu": {
            "content_id": "content_id",
            "content_type": "type",
            "create_time": "created_time",
            "update_time": "updated_time",
        },
    }

    # 平台特有字段列表（将存储到 platform_specific_data）
    PLATFORM_SPECIFIC_FIELDS = {
        "xhs": ["image_list", "tag_list", "xsec_token", "note_url"],
        "dy": [
            "music_download_url",
            "video_download_url",
            "ip_location",
            "sec_uid",
        ],
        "ks": ["play_url", "cover_url", "ip_location"],
        "bili": ["video_play_count", "video_coin_count", "video_danmaku", "bvid"],
        "wb": ["pic_urls", "video_url", "is_long_text"],
        "tieba": ["fid", "tid", "author_id"],
        "zhihu": ["question_id", "content_url", "user_url_token", "voteup_count"],
    }

    @staticmethod
    def transform_content(platform: str, raw_data: Dict[str, Any]) -> UnifiedContent:
        """
        转换内容数据到统一格式

        Args:
            platform: 平台标识 (xhs, dy, ks, bili, wb, tieba, zhihu)
            raw_data: 原始平台数据

        Returns:
            UnifiedContent: 统一格式的内容数据
        """
        # 获取字段映射
        field_map = DataTransformer.PLATFORM_FIELD_MAPS.get(platform, {})

        # 提取 content_id（处理不同平台的ID字段）
        content_id = DataTransformer._extract_content_id(platform, raw_data)

        # 推断内容类型
        content_type = DataTransformer._infer_content_type(platform, raw_data)

        # 提取时间信息
        create_time = DataTransformer._extract_field(
            raw_data, field_map.get("create_time", "create_time")
        )
        create_time = DataTransformer._normalize_timestamp(create_time)

        update_time = DataTransformer._extract_field(
            raw_data, field_map.get("update_time", "last_update_time")
        )
        update_time = DataTransformer._normalize_timestamp(update_time)

        # 构建统一数据模型
        unified = UnifiedContent(
            platform=platform,
            content_id=content_id,
            content_type=content_type,
            title=raw_data.get("title", ""),
            description=raw_data.get("desc", ""),
            create_time=create_time,
            update_time=update_time,
            user_id=str(raw_data.get("user_id", "")),
            user_nickname=raw_data.get("nickname", ""),
            user_avatar=raw_data.get("avatar", ""),
            like_count=DataTransformer._normalize_count(raw_data.get("liked_count")),
            comment_count=DataTransformer._normalize_count(
                raw_data.get("comment_count")
            ),
            share_count=DataTransformer._normalize_count(raw_data.get("share_count")),
            view_count=DataTransformer._normalize_count(
                raw_data.get("video_play_count") or raw_data.get("viewd_count")
            ),
            collect_count=DataTransformer._normalize_count(
                raw_data.get("collected_count")
            ),
            url=raw_data.get("note_url") or raw_data.get("url", ""),
            source_keyword=raw_data.get("source_keyword", ""),
            platform_specific_data=DataTransformer._extract_platform_specific(
                platform, raw_data
            ),
            add_ts=raw_data.get("add_ts", 0),
            last_modify_ts=raw_data.get("last_modify_ts", 0),
        )

        return unified

    @staticmethod
    def transform_comment(platform: str, raw_data: Dict[str, Any]) -> UnifiedComment:
        """
        转换评论数据到统一格式

        Args:
            platform: 平台标识
            raw_data: 原始评论数据

        Returns:
            UnifiedComment: 统一格式的评论数据
        """
        # 提取 content_id（评论所属的内容ID）
        content_id = raw_data.get("note_id") or raw_data.get(
            "aweme_id"
        ) or raw_data.get("video_id") or raw_data.get("content_id", "")

        # 提取时间
        create_time = raw_data.get("create_time")
        create_time = DataTransformer._normalize_timestamp(create_time)

        # 构建统一数据模型
        unified = UnifiedComment(
            platform=platform,
            comment_id=str(raw_data.get("comment_id", "")),
            content_id=str(content_id),
            content=raw_data.get("content", ""),
            create_time=create_time,
            user_id=str(raw_data.get("user_id", "")),
            user_nickname=raw_data.get("nickname", ""),
            user_avatar=raw_data.get("avatar", ""),
            like_count=DataTransformer._normalize_count(raw_data.get("like_count")),
            sub_comment_count=DataTransformer._normalize_count(
                raw_data.get("sub_comment_count")
            ),
            parent_comment_id=str(raw_data.get("parent_comment_id", "")),
            platform_specific_data=DataTransformer._extract_platform_specific(
                platform, raw_data
            ),
            add_ts=raw_data.get("add_ts", 0),
            last_modify_ts=raw_data.get("last_modify_ts", 0),
        )

        return unified

    @staticmethod
    def transform_creator(platform: str, raw_data: Dict[str, Any]) -> UnifiedCreator:
        """
        转换创作者数据到统一格式

        Args:
            platform: 平台标识
            raw_data: 原始创作者数据

        Returns:
            UnifiedCreator: 统一格式的创作者数据
        """
        # 提取URL
        url = ""
        if platform == "xhs":
            url = raw_data.get("url", "")
        elif platform == "dy":
            url = f'https://www.douyin.com/user/{raw_data.get("sec_uid", "")}'

        # 构建统一数据模型
        unified = UnifiedCreator(
            platform=platform,
            user_id=str(raw_data.get("user_id", "")),
            nickname=raw_data.get("nickname", ""),
            avatar=raw_data.get("avatar", ""),
            gender=raw_data.get("gender", ""),
            description=raw_data.get("desc", ""),
            ip_location=raw_data.get("ip_location", ""),
            fans_count=DataTransformer._normalize_count(raw_data.get("fans_count")),
            follows_count=DataTransformer._normalize_count(
                raw_data.get("follows_count")
            ),
            interaction_count=DataTransformer._normalize_count(
                raw_data.get("total_favorited")
                or raw_data.get("interaction_count")
                or raw_data.get("liked_count")
            ),
            url=url,
            platform_specific_data=DataTransformer._extract_platform_specific(
                platform, raw_data
            ),
            add_ts=raw_data.get("add_ts", 0),
            last_modify_ts=raw_data.get("last_modify_ts", 0),
        )

        return unified

    @staticmethod
    def _extract_content_id(platform: str, raw_data: Dict[str, Any]) -> str:
        """提取内容ID（处理不同平台的ID字段）"""
        # 定义各平台的ID字段优先级
        id_field_priorities = {
            "xhs": ["note_id", "id"],
            "dy": ["aweme_id", "id"],
            "ks": ["photo_id", "video_id", "id"],
            "bili": ["video_id", "bvid", "id"],
            "wb": ["note_id", "id"],
            "tieba": ["thread_id", "id"],
            "zhihu": ["content_id", "id"],
        }

        priorities = id_field_priorities.get(platform, ["id"])
        for field in priorities:
            if field in raw_data and raw_data[field]:
                return str(raw_data[field])

        return ""

    @staticmethod
    def _extract_field(data: Dict[str, Any], field: str) -> Any:
        """提取字段值（支持嵌套字段）"""
        if "." in field:
            # 支持嵌套字段，如 "user.id"
            parts = field.split(".")
            value = data
            for part in parts:
                if isinstance(value, dict):
                    value = value.get(part)
                else:
                    return None
            return value
        else:
            return data.get(field)

    @staticmethod
    def _normalize_timestamp(timestamp: Any) -> Optional[int]:
        """
        统一时间戳格式

        支持多种格式：
        - 整数时间戳（秒或毫秒）
        - 字符串时间戳
        - 带单位的数字（如 "1.2万"）
        """
        if timestamp is None:
            return None

        try:
            # 如果已经是整数
            if isinstance(timestamp, int):
                # 判断是秒还是毫秒（毫秒时间戳通常大于13位）
                if timestamp > 1000000000000:
                    return timestamp // 1000  # 转换为秒
                return timestamp

            # 如果是字符串
            if isinstance(timestamp, str):
                # 移除可能的千位分隔符
                timestamp = timestamp.replace(",", "")

                # 尝试直接转换为整数
                try:
                    ts = int(timestamp)
                    if ts > 1000000000000:
                        return ts // 1000
                    return ts
                except ValueError:
                    pass

                # 处理日期时间字符串（如 "2024-01-15 12:00:00"）
                try:
                    dt = datetime.strptime(timestamp, "%Y-%m-%d %H:%M:%S")
                    return int(dt.timestamp())
                except ValueError:
                    pass

        except Exception:
            pass

        return None

    @staticmethod
    def _normalize_count(count: Any) -> int:
        """
        统一计数字段格式

        支持多种格式：
        - 整数：1000
        - 字符串整数："1000"
        - 带千分位："1,000"
        - 中文单位："1.2万", "3.5千"
        """
        if count is None:
            return 0

        try:
            # 如果已经是整数
            if isinstance(count, int):
                return count

            # 如果是浮点数
            if isinstance(count, float):
                return int(count)

            # 如果是字符串
            if isinstance(count, str):
                count = count.strip()

                # 移除千分位
                count = count.replace(",", "")

                # 处理中文单位
                if "万" in count:
                    number = float(count.replace("万", "").strip())
                    return int(number * 10000)
                elif "千" in count or "k" in count.lower():
                    number = float(count.replace("千", "").replace("k", "").replace("K", "").strip())
                    return int(number * 1000)
                elif "亿" in count:
                    number = float(count.replace("亿", "").strip())
                    return int(number * 100000000)

                # 尝试直接转换
                return int(float(count))

        except (ValueError, AttributeError):
            pass

        return 0

    @staticmethod
    def _infer_content_type(platform: str, data: Dict[str, Any]) -> str:
        """推断内容类型"""
        # 优先使用数据中的类型字段
        if "type" in data and data["type"]:
            return str(data["type"])

        # 根据平台特性推断
        type_inference_map = {
            "xhs": lambda d: "video" if d.get("type") == "video" else "note",
            "dy": lambda d: "video",
            "ks": lambda d: "video",
            "bili": lambda d: "video",
            "wb": lambda d: "article" if d.get("is_long_text") else "post",
            "tieba": lambda d: "post",
            "zhihu": lambda d: "article" if d.get("type") == "answer" else "question",
        }

        infer_func = type_inference_map.get(platform)
        if infer_func:
            return infer_func(data)

        return "content"

    @staticmethod
    def _extract_platform_specific(
        platform: str, data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        提取平台特有字段

        将平台特有的字段提取到 platform_specific_data 中，
        便于保留原始信息的完整性。
        """
        specific_fields = DataTransformer.PLATFORM_SPECIFIC_FIELDS.get(platform, [])
        specific_data = {}

        for field in specific_fields:
            if field in data and data[field] is not None:
                specific_data[field] = data[field]

        return specific_data

    @staticmethod
    def batch_transform_contents(
        platform: str, raw_data_list: List[Dict[str, Any]]
    ) -> List[UnifiedContent]:
        """批量转换内容数据"""
        return [
            DataTransformer.transform_content(platform, item)
            for item in raw_data_list
        ]

    @staticmethod
    def batch_transform_comments(
        platform: str, raw_data_list: List[Dict[str, Any]]
    ) -> List[UnifiedComment]:
        """批量转换评论数据"""
        return [
            DataTransformer.transform_comment(platform, item)
            for item in raw_data_list
        ]

    @staticmethod
    def batch_transform_creators(
        platform: str, raw_data_list: List[Dict[str, Any]]
    ) -> List[UnifiedCreator]:
        """批量转换创作者数据"""
        return [
            DataTransformer.transform_creator(platform, item)
            for item in raw_data_list
        ]
