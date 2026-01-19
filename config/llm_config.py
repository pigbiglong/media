# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/config/llm_config.py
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

import os

# LLM Configuration

# Provider: openai (Moonshot is compatible with OpenAI SDK)
LLM_PROVIDER = os.getenv("LLM_PROVIDER", "openai")

# Model name
# Moonshot models: moonshot-v1-8k, moonshot-v1-32k, moonshot-v1-128k
LLM_MODEL = os.getenv("LLM_MODEL", "kimi-k2-0905-preview")

# API Key
# Moonshot API Key provided by user
LLM_API_KEY = os.getenv("LLM_API_KEY", "sk-8I7s64sl488Vw2o1e7E0yLR2II8szhynBMrlqSxROQ7eNt9l")

# Base URL
# Moonshot API Endpoint
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.moonshot.cn/v1")

# Generation parameters
LLM_TEMPERATURE = float(os.getenv("LLM_TEMPERATURE", "0.3")) # Lower temperature for more factual summaries
LLM_MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "4096"))
