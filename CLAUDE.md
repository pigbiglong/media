# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project Overview

MediaCrawler is a multi-platform social media crawler framework supporting Xiaohongshu (小红书), Douyin (抖音), Kuaishou (快手), Bilibili (B站), Weibo (微博), Tieba (贴吧), and Zhihu (知乎). It uses Playwright for browser automation to maintain login state without requiring JS reverse engineering of encryption algorithms.

## Common Development Commands

### Environment Setup
```bash
# Install dependencies (requires uv package manager)
uv sync

# Install browser drivers
uv run playwright install

# Initialize database
uv run main.py --init_db
```

### Running the Crawler
```bash
# Basic usage: keyword search mode
uv run main.py --platform xhs --lt qrcode --type search

# Detail mode: get specific posts by ID
uv run main.py --platform xhs --lt qrcode --type detail

# Creator mode: get creator's all content
uv run main.py --platform dy --lt phone --type creator

# Available platforms: xhs, dy, ks, bili, wb, tieba, zhihu
# Available login types: qrcode, phone, cookie
# Available types: search, detail, creator
```

### WebUI Interface
```bash
# Start FastAPI server (default port 8080)
uv run uvicorn api.main:app --port 8080 --reload

# Or using module
uv run python -m api.main
```

### Testing
```bash
# Run all tests
uv run pytest

# Run specific test file
uv run pytest tests/test_store_factory.py

# Run with coverage
uv run pytest --cov=store tests/
```

### Code Quality
```bash
# Run pre-commit hooks manually
pre-commit run --all-files

# Install pre-commit hooks
pre-commit install
```

## Architecture

### Core Design Pattern: Factory Pattern

The project uses factory patterns extensively to support multiple platforms and storage backends:

- **CrawlerFactory** ([main.py:50](main.py#L50)): Creates platform-specific crawlers
- **StoreFactory**: Each platform has its own factory for different storage types (csv, json, db, sqlite, mongodb, excel)

### Key Abstractions

All platforms implement abstract base classes from [base/base_crawler.py](base/base_crawler.py):

- **AbstractCrawler**: Base for all platform crawlers (start, search, launch_browser)
- **AbstractApiClient**: Base for API clients (request, update_cookies)
- **AbstractLogin**: Base for login implementations (login_by_qrcode, login_by_mobile, login_by_cookies)
- **AbstractStore**: Base for storage implementations (store_content, store_comment, store_creator)

### Platform Implementation Structure

Each platform in [media_platform/](media_platform/) follows this structure:
```
media_platform/{platform}/
├── core.py          # Main crawler class extends AbstractCrawler
├── client.py        # API client extends AbstractApiClient + ProxyRefreshMixin
├── login.py         # Login extends AbstractLogin
├── field.py         # Enums and constants
├── help.py          # Helper functions
├── extractor.py     # Data extraction logic
└── exception.py     # Platform-specific exceptions
```

Example: To add a new platform, copy [media_platform/xhs/](media_platform/xhs/) and implement the abstract methods.

### Browser Management: Two Modes

1. **Standard Playwright Mode** ([config/base_config.py:41](config/base_config.py#L41)): Launches new Chromium instance
2. **CDP Mode** ([config/base_config.py:50](config/base_config.py#L50)): Connects to existing Chrome/Edge via Chrome DevTools Protocol for better anti-detection

CDP mode is enabled by default (`ENABLE_CDP_MODE = True`) and managed by [tools/cdp_browser.py](tools/cdp_browser.py).

### Request Signing Without JS Reverse Engineering

Instead of reverse-engineering encryption, the project:
1. Uses Playwright to load the target site in a real browser context
2. Executes JavaScript expressions to obtain signature parameters
3. Maintains login state via cookies

See [media_platform/xhs/playwright_sign.py](media_platform/xhs/playwright_sign.py) for an example.

### Data Flow

1. **main.py** → Parse CLI args → Create crawler via **CrawlerFactory**
2. **Crawler** → Launch browser (standard or CDP) → Create **API Client**
3. **Client** → Check login status → Trigger **Login** if needed
4. **Client** → Fetch data (search/detail/creator) using browser context
5. **Crawler** → Pass data to **StoreFactory** → Persist to configured storage
6. **Cleanup** → Close browser, flush buffers

### Storage Layer

[store/](store/) contains platform-specific storage implementations. Each storage type:
- **CSV/JSON**: Uses [tools/async_file_writer.py](tools/async_file_writer.py) for async writes
- **DB (MySQL)**: Uses SQLAlchemy ORM with async sessions ([database/db_session.py](database/db_session.py))
- **SQLite**: Same as MySQL but local file-based
- **MongoDB**: Uses Motor async driver ([database/mongodb_store_base.py](database/mongodb_store_base.py))
- **Excel**: Uses [store/excel_store_base.py](store/excel_store_base.py) with batch writing

Data models defined in [database/models.py](database/models.py) using SQLAlchemy ORM.

### Proxy IP Pool

[proxy/proxy_ip_pool.py](proxy/proxy_ip_pool.py) manages rotating proxy IPs:
- Supports multiple providers: kuaidaili, wandouhttp
- Auto-refreshes expired proxies
- Integrates via **ProxyRefreshMixin** in API clients

### Three Crawler Modes

Set via [config/base_config.py:26](config/base_config.py#L26) `CRAWLER_TYPE`:

1. **search**: Keyword search (uses `KEYWORDS` config)
2. **detail**: Get specific post IDs (uses `SPECIFIED_ID_LIST` config)
3. **creator**: Get creator's content (uses `CREATOR_ID_LIST` config)

## Configuration

All configuration is in Python files under [config/](config/):

- **base_config.py**: Main settings (platform, keywords, crawler type, storage option)
- **db_config.py**: Database connections (MySQL, Redis, MongoDB, SQLite)
- Platform-specific configs: e.g., `xhs_config.py`, `dy_config.py`

Key config items:
- `PLATFORM`: Target platform code
- `KEYWORDS`: Comma-separated search keywords
- `CRAWLER_TYPE`: "search", "detail", or "creator"
- `SAVE_DATA_OPTION`: "csv", "json", "db", "sqlite", "mongodb", "excel"
- `ENABLE_IP_PROXY`: Enable proxy IP pool
- `HEADLESS`: Run browser in headless mode
- `ENABLE_CDP_MODE`: Use CDP browser mode (better anti-detection)

## Important Files

- [main.py](main.py): Entry point, crawler factory, cleanup logic
- [base/base_crawler.py](base/base_crawler.py): Abstract base classes
- [var.py](var.py): Global context variables (crawler_type, source_keyword)
- [config/base_config.py](config/base_config.py): Main configuration
- [database/models.py](database/models.py): ORM models for all platforms
- [tools/cdp_browser.py](tools/cdp_browser.py): CDP browser manager
- [tools/app_runner.py](tools/app_runner.py): Application runner with signal handling

## Adding New Features

### Adding a New Platform

1. Create directory in [media_platform/](media_platform/) with structure shown above
2. Implement abstract methods from base classes
3. Create storage implementations in [store/](store/)
4. Add database models in [database/models.py](database/models.py)
5. Register in [main.py:51](main.py#L51) `CrawlerFactory.CRAWLERS`

### Adding a New Storage Type

1. Create implementation class extending `AbstractStore`
2. Implement `store_content()`, `store_comment()`, `store_creator()`
3. Register in each platform's `StoreFactory.STORES`

## Testing

Tests are in [tests/](tests/):
- Use pytest with asyncio support
- Fixtures in [tests/conftest.py](tests/conftest.py)
- Test utilities and mocks available

## API/WebUI

FastAPI-based web interface in [api/](api/):
- Main app: [api/main.py](api/main.py)
- Routers: [api/routers/](api/routers/)
- WebUI: [api/webui/](api/webui/)
- Start with: `uv run uvicorn api.main:app --reload`

## Notes

- All Python files include copyright headers (managed by [tools/file_header_manager.py](tools/file_header_manager.py))
- Asyncio is used throughout - use `async`/`await` consistently
- Browser contexts are expensive - reuse where possible
- CDP mode provides better anti-detection than standard Playwright
- Login state is cached when `SAVE_LOGIN_STATE = True`
- For抖音 and 知乎, Node.js >= 16 is required for signature generation
