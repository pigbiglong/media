
## 功能说明

多平台聚合爬虫允许你一次性在多个平台（小红书、抖音、快手、B站、微博、贴吧、知乎）搜索关键词相关内容，并自动汇总为统一格式的数据文件。

---

## 使用方法

### 方法1：命令行参数（推荐）

#### 爬取所有平台
```bash
uv run main.py --platforms all --type search --keywords "英国留学"
```

#### 爬取指定平台
```bash
# 只爬取小红书和抖音
uv run main.py --platforms xhs,dy --type search --keywords "人工智能"

# 爬取小红书、抖音、B站
uv run main.py --platforms xhs,dy,bili --type search --keywords "编程"
```

### 方法2：修改配置文件

编辑 `config/base_config.py`:

```python
# 启用多平台模式
ENABLE_MULTI_PLATFORM = True

# 设置要爬取的平台
MULTI_PLATFORM_LIST = ["xhs", "dy", "ks", "bili", "wb", "tieba", "zhihu"]

# 设置关键词
KEYWORDS = "英国留学"
```

然后运行:
```bash
uv run main.py
```

---

## 参数说明

| 参数 | 说明 | 示例 |
|------|------|------|
| `--platforms` | 平台列表（逗号分隔或 all） | `--platforms xhs,dy,bili` 或 `--platforms all` |
| `--type` | 爬取类型 | `--type search` (搜索) 或 `--type detail` (详情) |
| `--keywords` | 搜索关键词 | `--keywords "人工智能"` |
| `--lt` | 登录方式 | `--lt qrcode` (二维码) 或 `--lt cookie` |

---

## 平台代码

| 代码 | 平台 | 代码 | 平台 |
|------|------|------|------|
| `xhs` | 小红书 | `wb` | 微博 |
| `dy` | 抖音 | `tieba` | 贴吧 |
| `ks` | 快手 | `zhihu` | 知乎 |
| `bili` | B站 | | |

---

## 输出文件

执行完成后，在 `data/aggregated/` 目录下会生成：

1. **JSON 文件**
   - `all_platforms_contents_YYYY-MM-DD.json` - 统一格式的内容数据
   - `all_platforms_comments_YYYY-MM-DD.json` - 统一格式的评论数据
   - `all_platforms_creators_YYYY-MM-DD.json` - 统一格式的创作者数据

2. **Excel 文件**
   - `all_platforms_aggregated_YYYY-MM-DD.xlsx` - 包含多个 Sheet 的汇总表

3. **统计报告**
   - `statistics.json` - 各平台统计数据、热门内容、热门话题

---

## 配置选项

在 `config/base_config.py` 中可以调整：

```python
# 多平台并发控制
MAX_CONCURRENT_PLATFORMS = 3  # 同时运行的平台数量（建议：2-3）
PLATFORM_DELAY_SECONDS = 5    # 平台启动间隔（秒）

# 爬取数量控制
CRAWLER_MAX_NOTES_COUNT = 15  # 每个平台爬取的内容数

# 是否爬取评论
ENABLE_GET_COMMENTS = True    # 爬取评论
CRAWLER_MAX_COMMENTS_COUNT_SINGLENOTES = 10  # 每个内容的评论数
```

---

## 注意事项

1. **并发控制**：建议 `MAX_CONCURRENT_PLATFORMS` 设置为 2-3，避免资源占用过高
2. **登录状态**：每个平台需要单独登录（二维码/手机号/Cookie）
3. **爬取间隔**：增加 `PLATFORM_DELAY_SECONDS` 可以降低被检测风险
4. **数据量**：首次运行建议先测试少量数据（`CRAWLER_MAX_NOTES_COUNT = 5`）

---

## 故障排除

### 问题1：内存不足
**解决**：降低 `MAX_CONCURRENT_PLATFORMS` 到 2

### 问题2：平台登录失败
**解决**：使用 `--lt qrcode` 手动扫码登录，或设置 `HEADLESS = False` 查看登录过程

### 问题3：数据未汇总
**解决**：运行 `uv run python test_aggregation.py` 手动汇总已有数据

---

## 示例工作流

### 场景：调研"人工智能"话题在各平台的讨论热度

```bash
# 1. 爬取所有平台（每个平台20条数据）
uv run main.py --platforms all --type search --keywords "人工智能"

# 2. 等待爬取完成（可能需要10-30分钟）

# 3. 查看汇总数据
# 打开 Excel: data/aggregated/all_platforms_aggregated_YYYY-MM-DD.xlsx
# 查看统计: data/aggregated/statistics.json
```

---

## 性能参考

| 平台数 | 每平台数据量 | 预计耗时 |
|--------|-------------|---------|
| 2-3个 | 20条 | 5-10分钟 |
| 5-7个 | 20条 | 15-30分钟 |
| 全部7个 | 50条 | 30-60分钟 |

*实际耗时取决于网络速度和登录时间*
