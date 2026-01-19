# 配置指南 (Configuration)

## 1. 大语言模型 (LLM) 配置

文件位置：`config/llm_config.py`

MediaCrawler 聚合搜索依赖 LLM 进行意图分析和总结。

**推荐配置 (OpenAI / DeepSeek / Moonshot)**:

```python
LLM_PROVIDER = "openai"
# DeepSeek 示例
LLM_BASE_URL = "https://api.deepseek.com"
LLM_API_KEY = "sk-..."
LLM_MODEL = "deepseek-chat"

# Moonshot (Kimi) 示例
LLM_BASE_URL = "https://api.moonshot.cn/v1"
LLM_API_KEY = "sk-..."
LLM_MODEL = "kimi-k2-0905-preview"
```

## 2. 爬虫参数配置

文件位置：`config/base_config.py`

虽然聚合搜索界面提供了部分参数覆盖，但以下参数仍受全局配置影响：

| 参数 | 说明 | 推荐值 |
| :--- | :--- | :--- |
| `HEADLESS` | 是否隐藏浏览器窗口 | `False` (聚合模式下默认强制开启窗口以便扫码) |
| `ENABLE_IP_PROXY` | 是否开启代理 | `False` (除非你有稳定的代理池) |
| `SAVE_LOGIN_STATE` | 是否保存登录态 | `True` |

## 3. 端口与服务

默认服务端口为 **8080**。
如需修改，请在启动命令中指定：
```bash
uv run uvicorn api.main:app --port 9000 --reload
```
