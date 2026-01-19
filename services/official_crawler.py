# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/services/official_crawler.py
# GitHub: https://github.com/NanmiCoder
# Licensed under NON-COMMERCIAL LEARNING LICENSE 1.1
#

import asyncio
import logging
from typing import List, Dict

from playwright.async_api import async_playwright

logger = logging.getLogger("OfficialWebCrawler")

class OfficialWebCrawler:
    """
    Lightweight crawler for searching and scraping official university websites.
    """
    
    async def search_and_scrape(self, query: str, max_results: int = 2, source_type: str = "official_web") -> List[Dict]:
        """
        Search on DuckDuckGo and scrape top results.
        """
        logger.info(f"Searching web ({source_type}) for: {query}")
        results = []
        
        async with async_playwright() as p:
            # Use standard browser launch
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            )
            page = await context.new_page()
            
            try:
                # 1. Search
                # Using DuckDuckGo HTML version for stability
                search_url = f"https://html.duckduckgo.com/html/?q={query}"
                await page.goto(search_url, timeout=15000)
                
                # Extract links (result__a)
                links = await page.locator(".result__a").all()
                target_urls = []
                for link in links[:max_results]:
                    url = await link.get_attribute("href")
                    if url and not "duckduckgo" in url:
                        target_urls.append(url)
                
                logger.info(f"Found urls: {target_urls}")
                
                # 2. Scrape each URL
                for url in target_urls:
                    try:
                        logger.info(f"Scraping: {url}")
                        scrape_page = await context.new_page()
                        await scrape_page.goto(url, timeout=20000, wait_until="domcontentloaded")
                        
                        # Simple extraction
                        title = await scrape_page.title()
                        
                        # Extract main text content
                        await scrape_page.evaluate("""
                            document.querySelectorAll('nav, footer, script, style, meta, noscript').forEach(el => el.remove());
                        """)
                        
                        body_text = await scrape_page.locator("body").inner_text()
                        # Clean up whitespace
                        clean_text = "\n".join([line.strip() for line in body_text.splitlines() if line.strip()])
                        
                        results.append({
                            "title": title,
                            "url": url,
                            "content": clean_text[:3000], # Limit content length
                            "source": source_type
                        })
                        
                        await scrape_page.close()
                    except Exception as e:
                        logger.warning(f"Failed to scrape {url}: {e}")
                        
            except Exception as e:
                logger.error(f"Web search failed: {e}")
            finally:
                await browser.close()
                
        return results
