# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/tools/multi_platform_controller.py
# GitHub: https://github.com/NanmiCoder
# Licensed under NON-COMMERCIAL LEARNING LEARNING LICENSE 1.1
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
多平台并发控制器 - 管理多平台爬虫的并发执行

该模块实现了同时运行多个平台爬虫的功能，包括：
- 并发控制（限制同时运行的平台数量）
- 错误隔离（单个平台失败不影响其他平台）
- 进度监控
- 数据自动汇总
"""

import asyncio
import sys
from typing import List, Dict, Any, Optional
from datetime import datetime
import traceback

import config
from database.unified_models import PlatformEnum
from tools.data_aggregator import DataAggregator
from tools.data_transformer import DataTransformer
from store.unified_store import UnifiedStore


class MultiPlatformController:
    """多平台并发控制器"""

    def __init__(
        self,
        platforms: List[str],
        keywords: str,
        crawler_type: str = "search",
        max_concurrent: int = 3,
        delay_between_platforms: int = 5,
    ):
        """
        初始化多平台控制器

        Args:
            platforms: 要爬取的平台列表
            keywords: 搜索关键词
            crawler_type: 爬取类型 (search, detail, creator)
            max_concurrent: 最大并发平台数
            delay_between_platforms: 平台启动间隔（秒）
        """
        self.platforms = platforms
        self.keywords = keywords
        self.crawler_type = crawler_type
        self.max_concurrent = max_concurrent
        self.delay_between_platforms = delay_between_platforms

        # 统一存储
        self.unified_store = UnifiedStore(search_keyword=keywords)

        # 结果统计
        self.results: Dict[str, Dict[str, Any]] = {}

    async def crawl_all_platforms(self) -> Dict[str, Any]:
        """
        并发爬取所有平台

        Returns:
            包含爬取结果的字典
        """
        print("=" * 80)
        print(f"开始多平台并发爬取")
        print(f"  平台: {', '.join([PlatformEnum.get_platform_name(p) for p in self.platforms])}")
        print(f"  关键词: {self.keywords}")
        print(f"  爬取类型: {self.crawler_type}")
        print(f"  最大并发: {self.max_concurrent}")
        print("=" * 80)

        # 创建信号量控制并发数
        semaphore = asyncio.Semaphore(self.max_concurrent)

        # 创建所有平台的爬取任务
        tasks = []
        for platform in self.platforms:
            task = self._crawl_single_platform(platform, semaphore)
            tasks.append(task)

        # 并发执行所有任务
        start_time = datetime.now()

        completed_results = await asyncio.gather(*tasks, return_exceptions=True)

        end_time = datetime.now()
        duration = (end_time - start_time).total_seconds()

        # 处理结果
        success_count = 0
        failed_platforms = []

        for i, result in enumerate(completed_results):
            platform = self.platforms[i]

            if isinstance(result, Exception):
                # 任务失败
                print(f"\n❌ {PlatformEnum.get_platform_name(platform)} 爬取失败: {str(result)}")
                self.results[platform] = {
                    "status": "failed",
                    "error": str(result),
                }
                failed_platforms.append(platform)
            else:
                # 任务成功
                success_count += 1
                self.results[platform] = result

        # 打印总结
        print("\n" + "=" * 80)
        print("多平台爬取完成!")
        print(f"  成功: {success_count}/{len(self.platforms)} 个平台")
        print(f"  失败: {len(failed_platforms)} 个平台")
        print(f"  总耗时: {duration:.1f} 秒")
        if failed_platforms:
            print(f"  失败平台: {', '.join([PlatformEnum.get_platform_name(p) for p in failed_platforms])}")
        print("=" * 80)

        # 生成汇总数据
        print("\n正在生成汇总数据...")
        await self._generate_aggregated_data()

        return {
            "success_count": success_count,
            "failed_count": len(failed_platforms),
            "failed_platforms": failed_platforms,
            "duration": duration,
            "results": self.results,
        }

    async def _crawl_single_platform(
        self, platform: str, semaphore: asyncio.Semaphore
    ) -> Dict[str, Any]:
        """
        爬取单个平台

        Args:
            platform: 平台标识
            semaphore: 并发控制信号量

        Returns:
            爬取结果字典
        """
        async with semaphore:
            try:
                # 等待一段时间避免同时启动
                await asyncio.sleep(self.delay_between_platforms)

                print(f"\n{'='*60}")
                print(f"开始爬取: {PlatformEnum.get_platform_name(platform)}")
                print(f"{'='*60}")

                # 保存原始配置
                original_platform = config.PLATFORM
                original_keywords = config.KEYWORDS

                # 临时修改配置
                config.PLATFORM = platform
                config.KEYWORDS = self.keywords

                # 动态导入并创建爬虫
                crawler = self._create_crawler(platform)

                # 执行爬取
                await crawler.start()

                # 恢复原始配置
                config.PLATFORM = original_platform
                config.KEYWORDS = original_keywords

                # 清理浏览器资源
                if hasattr(crawler, "browser_context"):
                    try:
                        await crawler.browser_context.close()
                    except:
                        pass

                print(f"\n✅ {PlatformEnum.get_platform_name(platform)} 爬取完成")

                return {
                    "status": "success",
                    "platform": platform,
                }

            except Exception as e:
                error_msg = f"{type(e).__name__}: {str(e)}"
                print(f"\n❌ {PlatformEnum.get_platform_name(platform)} 爬取出错: {error_msg}")
                traceback.print_exc()
                raise

    def _create_crawler(self, platform: str):
        """
        创建爬虫实例

        Args:
            platform: 平台标识

        Returns:
            爬虫实例
        """
        from main import CrawlerFactory

        return CrawlerFactory.create_crawler(platform)

    async def _generate_aggregated_data(self) -> None:
        """生成汇总数据"""
        print("\n正在汇总各平台数据...")

        # 创建数据汇总器
        aggregator = DataAggregator(search_keyword=self.keywords)

        # 扫描并汇总数据
        await aggregator.aggregate_from_files()

        # 保存汇总数据
        files = await aggregator.aggregate_and_save()

        print("\n✅ 汇总数据已生成:")
        if "json" in files:
            for data_type, filepath in files["json"].items():
                print(f"  📄 JSON ({data_type}): {filepath}")
        if "excel" in files:
            print(f"  📊 Excel: {files['excel']}")

    def get_results(self) -> Dict[str, Dict[str, Any]]:
        """获取爬取结果"""
        return self.results


async def crawl_multiple_platforms(
    platforms: List[str],
    keywords: str,
    crawler_type: str = "search",
    max_concurrent: int = 3,
) -> Dict[str, Any]:
    """
    便捷函数：并发爬取多个平台

    Args:
        platforms: 平台列表，如 ["xhs", "dy", "bili"]
        keywords: 搜索关键词
        crawler_type: 爬取类型
        max_concurrent: 最大并发数

    Returns:
        爬取结果字典
    """
    controller = MultiPlatformController(
        platforms=platforms,
        keywords=keywords,
        crawler_type=crawler_type,
        max_concurrent=max_concurrent,
    )

    return await controller.crawl_all_platforms()


async def crawl_all_supported_platforms(
    keywords: str,
    crawler_type: str = "search",
    exclude_platforms: List[str] = None,
) -> Dict[str, Any]:
    """
    便捷函数：爬取所有支持的平台

    Args:
        keywords: 搜索关键词
        crawler_type: 爬取类型
        exclude_platforms: 要排除的平台列表

    Returns:
        爬取结果字典
    """
    all_platforms = PlatformEnum.all_platforms()

    if exclude_platforms:
        all_platforms = [p for p in all_platforms if p not in exclude_platforms]

    return await crawl_multiple_platforms(
        platforms=all_platforms,
        keywords=keywords,
        crawler_type=crawler_type,
    )
