# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/services/llm/analyzer.py
# GitHub: https://github.com/NanmiCoder
# Licensed under NON-COMMERCIAL LEARNING LICENSE 1.1
#

import json
import logging
from typing import Dict, Any, Optional

from .base import BaseLLMProvider

logger = logging.getLogger("QueryAnalyzer")

ANALYZER_SYSTEM_PROMPT = """你是一个留学领域的专业搜索意图分析助手。
你的任务是分析用户的查询语句，提取关键信息以便进行更精准的搜索。

请提取以下信息并以 JSON 格式返回：
1. keywords: 适合在社交媒体（小红书/知乎/微博）搜索的关键词列表（2-3个，中文为主）。
2. university: 涉及的目标高校名称（英文官方名称），如果没有则为 null。
3. intent: 用户查询的核心意图（如：admission_requirements, scholarship, life, ranking, unknown）。
4. need_official_web: 布尔值，判断是否需要去大学官网查找权威信息（涉及申请条件、截止日期、学费等硬性指标时通常为 true）。

示例输入："悉尼大学申请条件"
示例输出：
{
  "keywords": ["悉尼大学 申请条件", "USYD 录取标准"],
  "university": "The University of Sydney",
  "intent": "admission_requirements",
  "need_official_web": true
}

注意：只返回纯 JSON 字符串，不要包含 Markdown 格式。
"""

class QueryAnalyzer:
    def __init__(self, llm_provider: BaseLLMProvider):
        self.llm = llm_provider

    async def analyze(self, query: str) -> Dict[str, Any]:
        """
        Analyze user query to extract search intent and keywords.
        """
        try:
            response = await self.llm.generate(query, ANALYZER_SYSTEM_PROMPT)
            # Cleanup markdown code blocks if present
            cleaned_response = response.replace("```json", "").replace("```", "").strip()
            result = json.loads(cleaned_response)
            logger.info(f"Query analysis result: {result}")
            return result
        except Exception as e:
            logger.error(f"Failed to analyze query: {e}")
            # Fallback
            return {
                "keywords": [query],
                "university": None,
                "intent": "unknown",
                "need_official_web": False
            }
