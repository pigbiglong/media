# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/api/routers/aggregator.py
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

import json
from typing import List

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from services.aggregator import AggregatorService

router = APIRouter()


class AggregateSearchRequest(BaseModel):
    query: str
    platforms: List[str] = ["xhs", "zhihu", "wb"]
    sort_type: str = "general" # general, new, mixed
    limit: int = 20


@router.post("/aggregator/search")
async def aggregate_search(request: AggregateSearchRequest):
    """
    HTTP endpoint for aggregation (non-streaming, waits for completion)
    """
    service = AggregatorService()
    result = await service.run_aggregation(
        request.query, 
        request.platforms, 
        sort_type=request.sort_type, 
        limit=request.limit
    )
    return result


@router.get("/aggregator/reports")
async def list_reports(limit: int = 20):
    """List recent reports"""
    service = AggregatorService()
    return service.report_manager.list_reports(limit)


@router.get("/aggregator/report/{report_id}")
async def get_report(report_id: str):
    """Get specific report details"""
    service = AggregatorService()
    report = service.report_manager.get_report(report_id)
    if not report:
        return {"error": "Report not found"}
    return report


@router.websocket("/aggregator/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    service = AggregatorService()
    
    try:
        while True:
            try:
                data = await websocket.receive_text()
            except Exception:
                # Handle connection closed or other errors during receive
                break
                
            try:
                request_data = json.loads(data)
                query = request_data.get("query")
                platforms = request_data.get("platforms", ["xhs", "zhihu", "wb"])
                sort_type = request_data.get("sort_type", "general")
                limit = request_data.get("limit", 20)
                
                if not query:
                    await websocket.send_json({"status": "error", "message": "Query is required"})
                    continue

                async def progress_callback(info):
                    try:
                        await websocket.send_json(info)
                    except Exception:
                        pass

                result = await service.run_aggregation(
                    query, 
                    platforms, 
                    on_progress=progress_callback,
                    sort_type=sort_type,
                    limit=limit
                )
                try:
                    await websocket.send_json({
                        "status": "result",
                        "data": result
                    })
                except Exception:
                    pass
                
            except json.JSONDecodeError:
                try:
                    await websocket.send_json({"status": "error", "message": "Invalid JSON"})
                except Exception:
                    pass
            except Exception as e:
                try:
                    await websocket.send_json({"status": "error", "message": str(e)})
                except Exception:
                    pass
                
    except WebSocketDisconnect:
        pass
