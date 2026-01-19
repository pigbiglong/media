# MediaCrawler Aggregator API 文档

本文档描述了智能聚合搜索模块的后端接口。

## 基础 URL
默认运行在 `http://localhost:8080/api`

## 1. 执行聚合搜索 (HTTP)

**Endpoint**: `POST /aggregator/search`

执行一次完整的聚合搜索任务。此接口是阻塞的，直到所有爬取和总结完成才返回。

**请求参数 (JSON)**:

```json
{
  "query": "悉尼大学申请条件",          // 必填，搜索关键词
  "platforms": ["xhs", "zhihu", "wb"], // 可选，指定平台
  "sort_type": "mixed",                // 可选，排序策略: general(综合), new(最新), mixed(混合)
  "limit": 20                          // 可选，每个平台抓取的帖子数量
}
```

**响应示例**:

```json
{
  "query": "悉尼大学申请条件",
  "analysis": {
    "intent": "admission_requirements",
    "keywords": ["悉尼大学 申请", "USYD admission"],
    "university": "The University of Sydney"
  },
  "summary": "根据官网显示... 小红书用户提到...",
  "posts": {
    "xhs": [...],
    "zhihu": [...]
  },
  "official_data": [...],
  "general_web_data": [...],
  "report_id": "550e8400-e29b-41d4-a716-446655440000"
}
```

## 2. 实时聚合搜索 (WebSocket)

**Endpoint**: `WS /aggregator/ws`

推荐使用 WebSocket 接口以获取实时进度反馈。

**交互流程**:
1. 连接 WebSocket。
2. 发送 JSON 请求（同 HTTP 接口参数）。
3. 服务器持续推送进度消息。

**消息类型**:

*   **进度**: `{"status": "crawling", "platform": "xhs", "message": "Initializing..."}`
*   **需要登录**: `{"status": "login", "platform": "zhihu", "message": "Waiting for manual login..."}`
*   **结果**: `{"status": "result", "data": {...完整报告...}}`
*   **错误**: `{"status": "error", "message": "..."}`

## 3. 获取历史报告

**Endpoint**: `GET /aggregator/report/{report_id}`

根据 `report_id` 获取已保存的完整报告数据。

## 4. 罗列历史报告

**Endpoint**: `GET /aggregator/reports?limit=20`

获取最近生成的报告列表（仅包含摘要元数据）。
