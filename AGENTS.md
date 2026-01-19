# AGENTS.md

Guidelines for AI coding agents working in the MediaCrawler codebase.

## Build/Lint/Test Commands

```bash
# Install dependencies (uv package manager required)
uv sync

# Install browser drivers
uv run playwright install

# Initialize database
uv run main.py --init_db

# Run all tests
uv run pytest

# Run a single test file
uv run pytest tests/test_store_factory.py

# Run a single test function
uv run pytest tests/test_store_factory.py::TestXhsStoreFactory::test_create_csv_store

# Run tests with verbose output
uv run pytest -v tests/

# Run tests with coverage
uv run pytest --cov=store tests/

# Pre-commit hooks (checks + auto-fixes)
pre-commit run --all-files

# Install pre-commit hooks
pre-commit install

# Run the crawler
uv run main.py --platform xhs --lt qrcode --type search

# Start WebUI (FastAPI server)
uv run uvicorn api.main:app --port 8080 --reload
```

## Code Style Guidelines

### File Headers (MANDATORY)

Every Python file MUST include the copyright header. Pre-commit hooks enforce this:

```python
# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/{path/to/file.py}
# GitHub: https://github.com/NanmiCoder
# Licensed under NON-COMMERCIAL LEARNING LICENSE 1.1
#

# 声明：本代码仅供学习和研究目的使用。使用者应遵守以下原则：
# 1. 不得用于任何商业用途。
# ...
```

Run `pre-commit run --all-files` to auto-add headers.

### Import Order

1. Standard library imports
2. Third-party imports  
3. Local/project imports (with blank line separating each group)

```python
import asyncio
import os
from typing import Dict, List, Optional

from playwright.async_api import BrowserContext, Page
from tenacity import RetryError

import config
from base.base_crawler import AbstractCrawler
from tools import utils
```

### Naming Conventions

| Type | Convention | Example |
|------|------------|---------|
| Classes | PascalCase | `XiaoHongShuCrawler`, `AbstractApiClient` |
| Functions/Methods | snake_case | `store_content`, `launch_browser` |
| Variables | snake_case | `browser_context`, `ip_proxy_pool` |
| Constants | UPPER_SNAKE_CASE | `ENABLE_CDP_MODE`, `CRAWLER_TYPE` |
| Private | Leading underscore | `_flush_excel_if_needed` |
| Modules | snake_case | `base_crawler.py`, `async_file_writer.py` |

### Type Hints

Use type hints consistently. Import from `typing` for complex types:

```python
from typing import Dict, List, Optional, Type

def create_crawler(platform: str) -> AbstractCrawler:
    ...

async def store_content(self, content_item: Dict) -> None:
    ...

crawler: Optional[AbstractCrawler] = None
```

### Async/Await

This codebase uses asyncio throughout. Always use `async`/`await`:

```python
async def start(self) -> None:
    async with async_playwright() as playwright:
        self.browser_context = await self.launch_browser(...)
        await self.context_page.goto(self.index_url)
```

### Error Handling

- Create platform-specific exceptions extending base errors
- Use descriptive exception classes
- Never use bare `except:` clauses

```python
# Define in exception.py
from httpx import RequestError

class DataFetchError(RequestError):
    """Error when fetching data"""

class IPBlockError(RequestError):
    """IP blocked by server"""

# Usage
try:
    result = await self.fetch_data()
except DataFetchError as e:
    utils.logger.error(f"Failed to fetch: {e}")
    raise
```

### Logging

Use the project logger from `tools.utils`:

```python
from tools import utils

utils.logger.info("[XiaoHongShuCrawler] Launching browser using CDP mode")
utils.logger.error(f"Error occurred: {error}")
```

### Docstrings

Use docstrings for public methods, especially abstract ones:

```python
async def launch_browser(
    self, chromium: BrowserType, playwright_proxy: Optional[Dict], 
    user_agent: Optional[str], headless: bool = True
) -> BrowserContext:
    """
    Launch browser
    :param chromium: chromium browser
    :param playwright_proxy: playwright proxy
    :param user_agent: user agent
    :param headless: headless mode
    :return: browser context
    """
    pass
```

### Testing Patterns

- Use pytest with async support (`pytest-asyncio`)
- Use `@patch` for mocking config values
- Test classes prefixed with `Test`
- Test functions prefixed with `test_`

```python
import pytest
from unittest.mock import patch

class TestXhsStoreFactory:
    """Test cases for XhsStoreFactory"""
    
    @patch('config.SAVE_DATA_OPTION', 'csv')
    def test_create_csv_store(self):
        """Test creating CSV store"""
        store = XhsStoreFactory.create_store()
        assert isinstance(store, XhsCsvStoreImplement)
```

## Architecture Patterns

### Factory Pattern

Use factory classes for platform/storage creation:

```python
class CrawlerFactory:
    CRAWLERS: dict[str, Type[AbstractCrawler]] = {
        "xhs": XiaoHongShuCrawler,
        "dy": DouYinCrawler,
    }

    @staticmethod
    def create_crawler(platform: str) -> AbstractCrawler:
        crawler_class = CrawlerFactory.CRAWLERS.get(platform)
        if not crawler_class:
            raise ValueError(f"Invalid platform: {platform}")
        return crawler_class()
```

### Abstract Base Classes

Extend ABC classes from `base/base_crawler.py`:
- `AbstractCrawler` - Platform crawlers
- `AbstractApiClient` - API clients
- `AbstractLogin` - Login implementations
- `AbstractStore` - Storage implementations

### Platform Structure

New platforms follow this structure:
```
media_platform/{platform}/
├── core.py          # Crawler class
├── client.py        # API client
├── login.py         # Login logic
├── field.py         # Enums/constants
├── help.py          # Helpers
├── extractor.py     # Data extraction
└── exception.py     # Custom exceptions
```

## Key Constraints

- Python >= 3.11 required
- Node.js >= 16 for Douyin/Zhihu signature generation
- All code is async - no blocking calls
- Browser contexts are expensive - reuse them
- CDP mode preferred over standard Playwright for anti-detection
- Never commit secrets or cookies to config files
