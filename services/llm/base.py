# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/services/llm/base.py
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
Base LLM provider interface and factory.
"""

from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Type, AsyncIterator

from pydantic import BaseModel


class LLMConfig(BaseModel):
    """LLM configuration model"""
    provider: str = "openai"
    model: str = "gpt-4o-mini"
    api_key: Optional[str] = None
    base_url: Optional[str] = None
    temperature: float = 0.7
    max_tokens: int = 4096


class BaseLLMProvider(ABC):
    """Abstract base class for LLM providers"""
    
    def __init__(self, config: LLMConfig):
        self.config = config
    
    @abstractmethod
    async def generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """
        Generate completion for the given prompt.
        
        :param prompt: User prompt
        :param system_prompt: Optional system prompt
        :return: Generated text
        """
        pass
    
    @abstractmethod
    async def generate_stream(
        self, prompt: str, system_prompt: Optional[str] = None
    ) -> AsyncIterator[str]:
        """
        Generate completion with streaming.
        
        :param prompt: User prompt
        :param system_prompt: Optional system prompt
        :yield: Generated text chunks
        """
        pass
    
    @abstractmethod
    async def health_check(self) -> bool:
        """Check if the provider is available"""
        pass


class LLMProviderFactory:
    """Factory for creating LLM providers"""
    
    _providers: Dict[str, Type[BaseLLMProvider]] = {}
    
    @classmethod
    def register(cls, name: str, provider_class: Type[BaseLLMProvider]) -> None:
        """Register a provider class"""
        cls._providers[name] = provider_class
    
    @classmethod
    def create(cls, config: LLMConfig) -> BaseLLMProvider:
        """
        Create an LLM provider based on configuration.
        
        :param config: LLM configuration
        :return: LLM provider instance
        :raises ValueError: If provider is not registered
        """
        provider_class = cls._providers.get(config.provider)
        if not provider_class:
            available = ", ".join(sorted(cls._providers.keys()))
            raise ValueError(
                f"Unknown LLM provider: {config.provider!r}. Available: {available}"
            )
        return provider_class(config)
    
    @classmethod
    def available_providers(cls) -> List[str]:
        """Return list of available providers"""
        return list(cls._providers.keys())
