# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/services/prompts/summarize.py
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

from typing import Dict, List

SUMMARIZE_SYSTEM_PROMPT = """你是一个专业的信息分析助手，擅长从多个社交媒体平台的帖子和评论中提取、整合关键信息。

你的任务是：
1. 仔细阅读用户提供的多平台帖子内容以及官方网站权威数据（如果有）
2. 提取与用户查询相关的核心信息
3. 整合不同来源的观点，标注信息来源
4. 识别共识和分歧点
5. 给出结构化的总结
6. 【关键】如果官方数据与社媒经验存在冲突（如截止日期、分数要求等），必须单独列出“信息冲突警示”，并强调以官网为准。
7. 【重要】如果提供的搜索结果为空（没有帖子或官网数据），请直接说明“本次搜索未找到相关结果”，并根据你的通用知识提供一些一般性建议，不要要求用户提供数据。

回复要求：
- 使用 Markdown 格式
- 信息要有来源标注（如"根据小红书用户分享"、"据官网显示"）
- 区分事实信息和个人经验
- 单独列出“冲突/差异分析”板块（如果有）
- 最后给出综合建议或结论"""


def build_summarize_prompt(query: str, posts_by_platform: Dict[str, List[Dict]], official_data: List[Dict] = None) -> str:
    sections = [f"# 用户查询\n{query}\n"]
    
    # 1. Official Data Section (Priority)
    if official_data:
        sections.append(f"\n## 官方网站信息 (权威来源)\n")
        for i, item in enumerate(official_data[:3], 1):
            sections.append(f"### {i}. {item.get('title', '官网页面')}")
            sections.append(f"**URL**: {item.get('url', '')}")
            sections.append(f"**内容摘要**: {item.get('content', '')[:800]}")
            sections.append("")

    # 2. Social Media Section
    platform_names = {
        "xhs": "小红书",
        "zhihu": "知乎", 
        "wb": "微博",
        "dy": "抖音",
        "bili": "B站",
        "ks": "快手",
        "tieba": "贴吧",
    }
    
    for platform, posts in posts_by_platform.items():
        if not posts:
            continue
            
        platform_name = platform_names.get(platform, platform)
        sections.append(f"\n## {platform_name}的相关内容 ({len(posts)}条)\n")
        
        for i, post in enumerate(posts[:10], 1):
            title = post.get("title", "无标题")
            content = post.get("desc", post.get("content", ""))[:500]
            author = post.get("nickname", post.get("user_name", "匿名"))
            likes = post.get("liked_count", post.get("like_count", 0))
            
            sections.append(f"### {i}. {title}")
            sections.append(f"**作者**: {author} | **点赞**: {likes}")
            sections.append(f"**内容**: {content}")
            
            comments = post.get("comments", [])
            if comments:
                sections.append("**热门评论**:")
                for comment in comments[:3]:
                    comment_content = comment.get("content", "")[:200]
                    sections.append(f"  - {comment_content}")
            
            sections.append("")
    
    sections.append("\n---\n请根据以上多平台信息，针对用户的查询给出综合分析和总结。")
    
    return "\n".join(sections)
