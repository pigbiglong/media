# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/database/unified_models.py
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
统一数据模型 - 用于跨平台数据聚合

该模块定义了跨平台的统一数据结构，将不同平台的数据转换为统一格式，
便于数据分析和可视化。
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime


@dataclass
class UnifiedContent:
    """统一内容数据模型"""
    platform: str                                      # 平台标识 (xhs, dy, ks, bili, wb, tieba, zhihu)
    content_id: str                                    # 内容唯一ID
    content_type: str                                  # 内容类型 (video, note, article, post)

    # 内容基础信息
    title: str = ""                                    # 标题
    description: str = ""                              # 描述/正文
    create_time: Optional[int] = None                  # 创建时间戳
    update_time: Optional[int] = None                  # 更新时间戳

    # 用户信息
    user_id: str = ""                                  # 用户ID
    user_nickname: str = ""                            # 用户昵称
    user_avatar: str = ""                              # 用户头像URL

    # 互动数据（统一为整数）
    like_count: int = 0                                # 点赞数
    comment_count: int = 0                             # 评论数
    share_count: int = 0                               # 分享数
    view_count: int = 0                                # 查看数
    collect_count: int = 0                             # 收藏数

    # 链接和来源
    url: str = ""                                      # 原始链接
    source_keyword: str = ""                           # 搜索关键词

    # 平台特有数据（JSON格式存储）
    platform_specific_data: Dict[str, Any] = field(default_factory=dict)

    # 元数据
    add_ts: int = 0                                    # 添加到数据库的时间戳
    last_modify_ts: int = 0                            # 最后修改时间戳

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "platform": self.platform,
            "content_id": self.content_id,
            "content_type": self.content_type,
            "title": self.title,
            "description": self.description,
            "create_time": self.create_time,
            "update_time": self.update_time,
            "user_id": self.user_id,
            "user_nickname": self.user_nickname,
            "user_avatar": self.user_avatar,
            "like_count": self.like_count,
            "comment_count": self.comment_count,
            "share_count": self.share_count,
            "view_count": self.view_count,
            "collect_count": self.collect_count,
            "url": self.url,
            "source_keyword": self.source_keyword,
            "platform_specific_data": self.platform_specific_data,
            "add_ts": self.add_ts,
            "last_modify_ts": self.last_modify_ts,
        }


@dataclass
class UnifiedComment:
    """统一评论数据模型"""
    platform: str                                      # 平台标识
    comment_id: str                                    # 评论唯一ID
    content_id: str                                    # 关联的内容ID

    # 评论内容
    content: str = ""                                  # 评论正文
    create_time: Optional[int] = None                  # 评论时间戳

    # 用户信息
    user_id: str = ""                                  # 评论用户ID
    user_nickname: str = ""                            # 评论用户昵称
    user_avatar: str = ""                              # 评论用户头像

    # 互动数据
    like_count: int = 0                                # 点赞数
    sub_comment_count: int = 0                         # 子评论数

    # 回复关系
    parent_comment_id: str = ""                        # 父评论ID（如果是回复评论）

    # 平台特有数据
    platform_specific_data: Dict[str, Any] = field(default_factory=dict)

    # 元数据
    add_ts: int = 0
    last_modify_ts: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "platform": self.platform,
            "comment_id": self.comment_id,
            "content_id": self.content_id,
            "content": self.content,
            "create_time": self.create_time,
            "user_id": self.user_id,
            "user_nickname": self.user_nickname,
            "user_avatar": self.user_avatar,
            "like_count": self.like_count,
            "sub_comment_count": self.sub_comment_count,
            "parent_comment_id": self.parent_comment_id,
            "platform_specific_data": self.platform_specific_data,
            "add_ts": self.add_ts,
            "last_modify_ts": self.last_modify_ts,
        }


@dataclass
class UnifiedCreator:
    """统一创作者数据模型"""
    platform: str                                      # 平台标识
    user_id: str                                       # 用户唯一ID

    # 基础信息
    nickname: str = ""                                 # 昵称
    avatar: str = ""                                   # 头像URL
    gender: str = ""                                   # 性别
    description: str = ""                              # 简介/描述
    ip_location: str = ""                              # IP地理位置

    # 统计数据
    fans_count: int = 0                                # 粉丝数
    follows_count: int = 0                             # 关注数
    interaction_count: int = 0                         # 互动数（获赞数等）

    # 链接
    url: str = ""                                      # 主页链接

    # 平台特有数据
    platform_specific_data: Dict[str, Any] = field(default_factory=dict)

    # 元数据
    add_ts: int = 0
    last_modify_ts: int = 0

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "platform": self.platform,
            "user_id": self.user_id,
            "nickname": self.nickname,
            "avatar": self.avatar,
            "gender": self.gender,
            "description": self.description,
            "ip_location": self.ip_location,
            "fans_count": self.fans_count,
            "follows_count": self.follows_count,
            "interaction_count": self.interaction_count,
            "url": self.url,
            "platform_specific_data": self.platform_specific_data,
            "add_ts": self.add_ts,
            "last_modify_ts": self.last_modify_ts,
        }


@dataclass
class AggregateStatistics:
    """聚合统计数据模型"""
    search_keyword: str                                # 搜索关键词
    crawl_time: str                                    # 爬取时间
    platforms: List[str]                               # 涉及的平台列表

    # 总体统计
    total_contents: int = 0                            # 总内容数
    total_comments: int = 0                            # 总评论数
    total_creators: int = 0                            # 总创作者数

    # 各平台统计
    platform_stats: Dict[str, Dict[str, int]] = field(default_factory=dict)

    # 热度排行
    top_contents: List[Dict[str, Any]] = field(default_factory=list)
    top_creators: List[Dict[str, Any]] = field(default_factory=list)

    # 趋势话题
    trending_topics: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """转换为字典格式"""
        return {
            "search_keyword": self.search_keyword,
            "crawl_time": self.crawl_time,
            "platforms": self.platforms,
            "total_contents": self.total_contents,
            "total_comments": self.total_comments,
            "total_creators": self.total_creators,
            "platform_stats": self.platform_stats,
            "top_contents": self.top_contents,
            "top_creators": self.top_creators,
            "trending_topics": self.trending_topics,
        }


# 平台枚举
class PlatformEnum:
    """平台枚举类"""
    XIAOHONGSHU = "xhs"
    DOUYIN = "dy"
    KUAISHOU = "ks"
    BILIBILI = "bili"
    WEIBO = "wb"
    TIEBA = "tieba"
    ZHIHU = "zhihu"
    ALL = "all"

    @classmethod
    def all_platforms(cls) -> List[str]:
        """获取所有平台列表"""
        return [
            cls.XIAOHONGSHU,
            cls.DOUYIN,
            cls.KUAISHOU,
            cls.BILIBILI,
            cls.WEIBO,
            cls.TIEBA,
            cls.ZHIHU,
        ]

    @classmethod
    def is_valid(cls, platform: str) -> bool:
        """验证平台标识是否有效"""
        return platform in cls.all_platforms()

    @classmethod
    def get_platform_name(cls, platform_code: str) -> str:
        """获取平台中文名称"""
        name_map = {
            "xhs": "小红书",
            "dy": "抖音",
            "ks": "快手",
            "bili": "B站",
            "wb": "微博",
            "tieba": "贴吧",
            "zhihu": "知乎",
        }
        return name_map.get(platform_code, platform_code)
