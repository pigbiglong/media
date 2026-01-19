# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/services/aggregator.py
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

import asyncio
import logging
import json
import os
import traceback
from typing import Dict, List, Any, Callable, Optional, Union

from playwright.async_api import async_playwright

import config
from base.factory import CrawlerFactory
from services.llm.base import LLMConfig, LLMProviderFactory
from services.llm.analyzer import QueryAnalyzer
from services.official_crawler import OfficialWebCrawler
from services.report_manager import ReportManager
from services.prompts.summarize import build_summarize_prompt, SUMMARIZE_SYSTEM_PROMPT
from tools import utils

# Import Login modules for manual login support
from media_platform.xhs.login import XiaoHongShuLogin
from media_platform.zhihu.login import ZhiHuLogin
from media_platform.weibo.login import WeiboLogin

# Import Sort Enums
from media_platform.xhs.field import SearchSortType
from media_platform.zhihu.field import SearchSort
from media_platform.weibo.field import SearchType

logger = logging.getLogger("AggregatorService")


class AggregatorService:
    def __init__(self):
        self.llm_provider = None
        self._init_llm()
        # Initialize analyzers and crawlers
        if self.llm_provider:
            self.query_analyzer = QueryAnalyzer(self.llm_provider)
        else:
            self.query_analyzer = None
        self.official_crawler = OfficialWebCrawler()
        self.report_manager = ReportManager()

    def _init_llm(self):
        """Initialize LLM provider from config"""
        # In a real app, these should come from config/llm_config.py
        # For now, we default to OpenAI or allow config override
        llm_config = LLMConfig(
            provider=getattr(config, "LLM_PROVIDER", "openai"),
            model=getattr(config, "LLM_MODEL", "gpt-4o-mini"),
            api_key=getattr(config, "LLM_API_KEY", ""),
            base_url=getattr(config, "LLM_BASE_URL", None),
        )
        try:
            self.llm_provider = LLMProviderFactory.create(llm_config)
        except Exception as e:
            logger.warning(f"Failed to initialize LLM provider: {e}")

    def _get_cookie_path(self, platform: str) -> str:
        return os.path.join(os.getcwd(), "browser_data", f"{platform}_cookies.json")

    async def _save_cookies(self, platform: str, context: Any):
        cookies = await context.cookies()
        path = self._get_cookie_path(platform)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(cookies, f)
        logger.info(f"Saved cookies for {platform}")

    async def _load_cookies(self, platform: str, context: Any):
        path = self._get_cookie_path(platform)
        if os.path.exists(path):
            try:
                with open(path, "r") as f:
                    cookies = json.load(f)
                await context.add_cookies(cookies)
                logger.info(f"Loaded cookies for {platform}")
            except Exception as e:
                logger.error(f"Failed to load cookies for {platform}: {e}")

    async def run_aggregation(
        self,
        query: str,
        platforms: List[str],
        on_progress: Optional[Callable[[Dict], Any]] = None,
        sort_type: str = "general",
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        Run aggregation task: Analyze -> Crawl (Social + Official) -> Summarize
        """
        if on_progress:
            await on_progress({"status": "start", "message": f"Starting aggregation for: {query}"})

        # 1. Analyze Query
        analysis = {}
        search_query = query
        
        if self.query_analyzer:
            if on_progress: await on_progress({"status": "analyzing", "message": "AI is analyzing your intent..."})
            try:
                analysis = await self.query_analyzer.analyze(query)
                keywords = analysis.get("keywords", [])
                if keywords:
                    search_query = keywords[0] # Use the best keyword
                    if on_progress: await on_progress({"status": "analyzing", "message": f"Optimized keyword: {search_query}"})
            except Exception as e:
                logger.error(f"Analysis failed: {e}")

        # 2. Start Official Search (Parallel Background Task)
        official_task = None
        general_task = None
        
        # Task A: Official University Site
        if analysis.get("need_official_web") and analysis.get("university"):
            uni_name = analysis["university"]
            intent = analysis.get("intent", "")
            official_query = f"{uni_name} {intent}"
            if on_progress: await on_progress({"status": "crawling_official", "message": f"Searching official site: {uni_name}..."})
            official_task = asyncio.create_task(self.official_crawler.search_and_scrape(official_query, max_results=2, source_type="official_web"))

        # Task B: General Web Search (New feature)
        # Always run to get broader context (news, rankings, generic info)
        if on_progress: await on_progress({"status": "crawling_general", "message": f"Searching general web: {search_query}..."})
        general_task = asyncio.create_task(self.official_crawler.search_and_scrape(search_query, max_results=3, source_type="general_web"))

        # 3. Sequential Social Crawling (to avoid browser resource/lock conflicts)
        posts_by_platform: Dict[str, List[Dict]] = {}
        
        for platform in platforms:
            try:
                res = await self._crawl_platform(platform, search_query, on_progress, sort_type=sort_type, limit=limit)
                
                # Retry Logic: If no results with optimized keyword, try original query
                if not res and search_query != query:
                    if on_progress: 
                        await on_progress({"status": "crawling", "platform": platform, "message": "No results with optimized keyword, retrying with original query..."})
                    res = await self._crawl_platform(platform, query, on_progress, sort_type=sort_type, limit=limit)
                
                posts_by_platform[platform] = res
                if on_progress:
                    await on_progress({"status": "complete", "platform": platform, "count": len(res)})
            except Exception as e:
                logger.error(f"Error crawling {platform}: {e}")
                if on_progress:
                    await on_progress({"status": "error", "platform": platform, "message": str(e)})
                posts_by_platform[platform] = []

        # 4. Wait for Background Results
        official_data = []
        general_web_data = []
        
        if official_task:
            try:
                official_data = await official_task
                if on_progress: await on_progress({"status": "complete", "platform": "official", "count": len(official_data)})
            except Exception as e:
                logger.error(f"Official task failed: {e}")
                if on_progress: await on_progress({"status": "error", "platform": "official", "message": str(e)})

        if general_task:
            try:
                general_web_data = await general_task
                if on_progress: await on_progress({"status": "complete", "platform": "general_web", "count": len(general_web_data)})
            except Exception as e:
                logger.error(f"General web task failed: {e}")
                if on_progress: await on_progress({"status": "error", "platform": "general_web", "message": str(e)})

        # 5. Summarize
        if on_progress:
            await on_progress({"status": "summarizing", "message": "Generating summary with AI..."})
        
        summary = ""
        if self.llm_provider:
            try:
                # Pass both official and general data to prompt
                all_web_data = official_data + general_web_data
                # Limit web data count to avoid noise/overflow
                all_web_data = all_web_data[:5]
                
                prompt = build_summarize_prompt(query, posts_by_platform, official_data=all_web_data)
                
                # Safety truncate prompt if too long (rough char count)
                # Kimi K2 supports 32k tokens (~50k chars), but let's be safe with 30k chars
                if len(prompt) > 30000:
                    logger.warning(f"Prompt too long ({len(prompt)}), truncating...")
                    prompt = prompt[:30000] + "\n...(truncated)..."
                
                summary = await self.llm_provider.generate(prompt, SUMMARIZE_SYSTEM_PROMPT)
            except Exception as e:
                logger.error(f"Summarization failed: {e}")
                traceback.print_exc()
                summary = f"Summarization failed. Error: {str(e)}\n\nPlease try reducing the number of posts or using a different model."
        else:
            summary = "LLM provider not configured. Please check config."

        if on_progress:
            await on_progress({"status": "finished", "message": "Task completed"})

        result_data = {
            "query": query,
            "analysis": analysis,
            "summary": summary,
            "posts": posts_by_platform,
            "official_data": official_data,
            "general_web_data": general_web_data,
            "config": {"sort": sort_type, "limit": limit}
        }
        
        # Save Report
        report_id = self.report_manager.save_report(result_data)
        result_data["report_id"] = report_id
        
        return result_data

    async def _crawl_platform(
        self,
        platform: str,
        keyword: str,
        on_progress: Optional[Callable[[Dict], Any]] = None,
        sort_type: str = "general",
        limit: int = 20
    ) -> List[Dict]:
        """Crawl a specific platform for a keyword"""
        utils.logger.info(f"[Aggregator] Starting crawl for {platform}: {keyword} (sort={sort_type}, limit={limit})")
        if on_progress:
            await on_progress({"status": "crawling", "platform": platform, "message": "Initializing..."})

        crawler = CrawlerFactory.create_crawler(platform)
        
        # We need to manage the lifecycle manually since we are bypassing 'start()'
        # to inject a specific keyword and avoid global config conflicts
        
        playwright_proxy_format, httpx_proxy_format = None, None
        if config.ENABLE_IP_PROXY and getattr(crawler, "ip_proxy_pool", None):
            pass

        async with async_playwright() as playwright:
            # 1. Launch Browser
            # FORCE STANDARD MODE for Aggregator to avoid CDP port conflicts during parallel execution
            browser_context = None
            
            chromium = playwright.chromium
            browser_context = await crawler.launch_browser(
                chromium,
                playwright_proxy_format,
                crawler.user_agent,
                headless=False  # FORCE VISIBLE BROWSER for manual login
            )
            await browser_context.add_init_script(path="libs/stealth.min.js")
            
            # Auto-load cookies if available
            await self._load_cookies(platform, browser_context)

            crawler.browser_context = browser_context
            crawler.context_page = await browser_context.new_page()
            await crawler.context_page.goto(crawler.index_url)

            # 2. Create Client & Login Check
            client = None
            if platform == "xhs":
                client = await crawler.create_xhs_client(httpx_proxy_format)
                crawler.xhs_client = client
                if not await client.pong():
                    if on_progress: await on_progress({"status": "login", "platform": platform, "message": "Waiting for manual login (2 mins)..."})
                    login_obj = XiaoHongShuLogin(
                        login_type="qrcode",
                        login_phone="",
                        browser_context=browser_context,
                        context_page=crawler.context_page,
                        cookie_str=""
                    )
                    await login_obj.begin()
                    await client.update_cookies(browser_context)
                    await self._save_cookies(platform, browser_context)

            elif platform == "zhihu":
                client = await crawler.create_zhihu_client(httpx_proxy_format)
                crawler.zhihu_client = client
                await crawler.context_page.goto(f"{crawler.index_url}/search?q=python&type=content")
                await asyncio.sleep(2)
                await client.update_cookies(browser_context)
                if not await client.pong():
                    if on_progress: await on_progress({"status": "login", "platform": platform, "message": "Waiting for manual login (2 mins)..."})
                    login_obj = ZhiHuLogin(
                        login_type="qrcode",
                        login_phone="",
                        browser_context=browser_context,
                        context_page=crawler.context_page,
                        cookie_str=""
                    )
                    await login_obj.begin()
                    await client.update_cookies(browser_context)
                    await self._save_cookies(platform, browser_context)

            elif platform == "wb":
                client = await crawler.create_weibo_client(httpx_proxy_format)
                crawler.wb_client = client
                await crawler.context_page.goto(crawler.mobile_index_url)
                await asyncio.sleep(2)
                await client.update_cookies(browser_context, urls=[crawler.mobile_index_url])
                if not await client.pong():
                    if on_progress: await on_progress({"status": "login", "platform": platform, "message": "Waiting for manual login (2 mins)..."})
                    login_obj = WeiboLogin(
                        login_type="qrcode",
                        login_phone="",
                        browser_context=browser_context,
                        context_page=crawler.context_page,
                        cookie_str=""
                    )
                    await login_obj.begin()
                    await client.update_cookies(browser_context, urls=[crawler.mobile_index_url])
                    await self._save_cookies(platform, browser_context)

            else:
                logger.warning(f"Platform {platform} adapter not fully implemented in Aggregator")
                return []

            # 3. Search Loop (Strategy Based)
            items = []
            
            strategies = []
            if sort_type == "mixed":
                limit_hot = limit // 2
                limit_new = limit - limit_hot
                strategies = [("general", limit_hot), ("new", limit_new)]
            else:
                strategies = [(sort_type, limit)]
                
            seen_ids = set()
            
            for strat_name, strat_limit in strategies:
                if strat_limit <= 0: continue
                if on_progress: await on_progress({"status": "crawling", "platform": platform, "message": f"Fetching {strat_name} posts..."})
                
                try:
                    res_items = []
                    if platform == "xhs":
                        sort_param = SearchSortType.TIME_DESC if strat_name == "new" else SearchSortType.GENERAL
                        res = await client.get_note_by_keyword(
                            keyword=keyword,
                            page=1,
                            page_size=strat_limit,
                            sort=sort_param
                        )
                        res_items = res.get("items", [])
                        
                    elif platform == "zhihu":
                        sort_param = SearchSort.CREATE_TIME if strat_name == "new" else SearchSort.DEFAULT
                        # Zhihu returns List
                        res = await client.get_note_by_keyword(
                            keyword=keyword,
                            page=1,
                            page_size=strat_limit,
                            sort=sort_param
                        )
                        res_items = res
                        
                    elif platform == "wb":
                        sort_param = SearchType.REAL_TIME if strat_name == "new" else SearchType.POPULAR
                        # Weibo returns dict
                        res = await client.get_note_by_keyword(
                            keyword=keyword,
                            page=1,
                            search_type=sort_param
                        )
                        res_items = res.get("cards", []) if isinstance(res, dict) else res

                    # Deduplicate and Add
                    for item in res_items:
                        # Determine ID for dedup
                        item_id = None
                        if platform == "xhs": item_id = item.get("id")
                        elif platform == "zhihu":
                            if hasattr(item, "id"): item_id = str(item.id)
                            elif isinstance(item, dict): item_id = str(item.get("id"))
                        elif platform == "wb":
                            mblog = item.get("mblog")
                            if mblog: item_id = str(mblog.get("id"))
                        
                        if item_id and item_id not in seen_ids:
                            seen_ids.add(item_id)
                            items.append(item)
                            
                        if len(items) >= limit: break
                        
                except Exception as e:
                    logger.error(f"Search failed for {platform} ({strat_name}): {e}")
            
            # 3.5 Deep Fetching (Details + Comments)
            if len(items) > 0:
                if on_progress:
                    await on_progress({"status": "crawling_deep", "platform": platform, "message": f"Fetching details for {len(items)} posts..."})
                items = await self._fetch_details(platform, client, items)

            # 4. Normalize Data
            normalized_items = []
            for item in items:
                norm = {}
                
                if platform == "xhs":
                    # Dict structure
                    norm["title"] = item.get("title", "")
                    norm["content"] = item.get("desc", "")
                    norm["author"] = item.get("user", {}).get("nickname", "Unknown")
                    norm["likes"] = item.get("liked_count", 0)
                    norm["url"] = f"https://www.xiaohongshu.com/explore/{item.get('id')}"
                    norm["comments"] = item.get("comments", [])
                    
                elif platform == "zhihu":
                    # Pydantic model or Dict
                    if hasattr(item, "dict"):
                        d = item.dict()
                        norm["title"] = d.get("title", "")
                        norm["content"] = d.get("excerpt", "")
                        norm["author"] = d.get("author", {}).get("name", "Unknown")
                        norm["likes"] = d.get("voteup_count", 0)
                        norm["url"] = d.get("url", "")
                        norm["comments"] = d.get("comments", [])
                    else:
                        norm["title"] = item.get("title", "")
                        norm["content"] = item.get("excerpt", "")
                        norm["author"] = item.get("author", {}).get("name", "Unknown")
                        norm["likes"] = item.get("voteup_count", 0)
                        norm["url"] = item.get("url", "")
                        norm["comments"] = item.get("comments", [])

                elif platform == "wb":
                    # Weibo 'card' structure -> mblog
                    mblog = item.get("mblog", {})
                    norm["title"] = mblog.get("text", "")[:30] # Weibo no title, use start of text
                    norm["content"] = mblog.get("text", "")
                    norm["author"] = mblog.get("user", {}).get("screen_name", "Unknown")
                    norm["likes"] = mblog.get("attitudes_count", 0)
                    norm["url"] = f"https://m.weibo.cn/detail/{mblog.get('id')}"
                    norm["comments"] = item.get("comments", [])

                normalized_items.append(norm)

            # Cleanup
            try:
                if getattr(crawler, "cdp_manager", None):
                    await crawler.cdp_manager.cleanup()
                else:
                    await browser_context.close()
            except Exception:
                pass
                
            return normalized_items

    async def _fetch_details(self, platform, client, items):
        tasks = []
        semaphore = asyncio.Semaphore(5) # Limit concurrency to avoid IP ban
        
        for item in items:
            task = self._fetch_single_detail(platform, client, item, semaphore)
            tasks.append(task)
            
        return await asyncio.gather(*tasks)

    async def _fetch_single_detail(self, platform, client, item, semaphore):
        max_comments = getattr(config, "CRAWLER_MAX_COMMENTS_COUNT_SINGLENOTES", 20)
        async with semaphore:
            try:
                if platform == "xhs":
                    note_id = item["id"]
                    xsec_token = item.get("xsec_token")
                    # Detail
                    try:
                        detail = await client.get_note_by_id(note_id, item.get("xsec_source", ""), xsec_token)
                        if detail: item.update(detail)
                    except Exception:
                        pass
                    # Comments
                    comments = await client.get_note_all_comments(note_id, crawl_interval=1, callback=None)
                    # Manually slice if client doesn't support limit
                    if len(comments) > max_comments:
                        comments = comments[:max_comments]
                    item["comments"] = comments

                elif platform == "zhihu":
                    # Item is ZhihuContent (Pydantic model)
                    if hasattr(item, "dict"):
                        item_dict = item.dict()
                        content_id = str(item.id)
                        content_type = item.type # answer, article
                    else:
                        item_dict = item
                        content_id = str(item.get("id"))
                        content_type = item.get("type")

                    # Comments
                    # get_root_comments returns dict with 'data'
                    res = await client.get_root_comments(content_id, content_type, limit=max_comments)
                    comments = res.get("data", [])
                    item_dict["comments"] = comments
                    return item_dict

                elif platform == "wb":
                    # Item is Dict (card)
                    # Weibo search results structure check
                    mblog = item.get("mblog")
                    if not mblog:
                        # Some cards are not tweets (e.g. topic cards, user cards), skip details
                        return item
                        
                    mid = str(mblog.get("id"))
                    if not mid or mid == "None":
                        return item

                    # Detail
                    try:
                        detail = await client.get_note_info_by_id(mid) 
                        if detail and detail.get("mblog"):
                            item["mblog"].update(detail["mblog"])
                    except Exception:
                        pass
                    # Comments
                    try:
                        comments = await client.get_note_all_comments(mid, crawl_interval=1, callback=None, max_count=max_comments)
                        item["comments"] = comments
                    except Exception:
                        item["comments"] = []

            except Exception as e:
                # logger.warning(f"Failed to fetch detail for {platform}: {e}")
                pass
            return item

