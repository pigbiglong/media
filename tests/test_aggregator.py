# -*- coding: utf-8 -*-
import pytest
import asyncio
from unittest.mock import MagicMock, patch, AsyncMock
from fastapi.testclient import TestClient

from api.main import app
from services.aggregator import AggregatorService
from services.llm.base import BaseLLMProvider

# Mock LLM Provider
class MockLLMProvider(BaseLLMProvider):
    async def generate(self, prompt: str, system_prompt=None) -> str:
        return "This is a mock summary based on the crawled data."
    
    async def generate_stream(self, prompt: str, system_prompt=None):
        yield "Mock "
        yield "summary."

    async def health_check(self) -> bool:
        return True

@pytest.fixture
def mock_crawler_factory():
    with patch("services.aggregator.CrawlerFactory") as mock_factory:
        # Create a mock crawler instance
        mock_crawler = MagicMock()
        mock_crawler.index_url = "http://mock-url.com"
        mock_crawler.user_agent = "MockAgent"
        
        # Mock browser launch
        mock_context = AsyncMock()
        mock_page = AsyncMock()
        mock_context.new_page.return_value = mock_page
        
        # CORRECT WAY TO MOCK ASYNC METHODS
        # The method itself should be an AsyncMock that returns the result
        mock_crawler.launch_browser = AsyncMock(return_value=mock_context)
        mock_crawler.launch_browser_with_cdp = AsyncMock(return_value=mock_context)
        
        # Mock Client
        mock_client = AsyncMock()
        # Mock search results for different platforms
        mock_client.get_note_by_keyword.return_value = {
            "items": [
                {"title": "Test Post 1", "desc": "Content 1", "id": "1", "user": {"nickname": "User1"}},
                {"title": "Test Post 2", "desc": "Content 2", "id": "2", "user": {"nickname": "User2"}}
            ],
            "data": [ # For Zhihu structure
                {"title": "Zhihu Post 1", "excerpt": "Content Z1", "id": "z1"}
            ]
        }
        
        # Setup client creation mocks
        mock_crawler.create_xhs_client = AsyncMock(return_value=mock_client)
        mock_crawler.create_zhihu_client = AsyncMock(return_value=mock_client)
        mock_crawler.create_weibo_client = AsyncMock(return_value=mock_client)
        
        # Factory returns this mock crawler
        mock_factory.create_crawler.return_value = mock_crawler
        yield mock_factory

@pytest.fixture
def mock_llm_factory():
    with patch("services.aggregator.LLMProviderFactory") as mock_factory:
        mock_factory.create.return_value = MockLLMProvider(config=MagicMock())
        yield mock_factory

@pytest.mark.asyncio
async def test_aggregator_service_logic(mock_crawler_factory, mock_llm_factory):
    """Test the core aggregation logic with mocked crawlers and LLM"""
    service = AggregatorService()
    
    # Run aggregation
    query = "test query"
    platforms = ["xhs", "zhihu"]
    
    result = await service.run_aggregation(query, platforms)
    
    # Assertions
    assert result["query"] == query
    assert "mock summary" in result["summary"] # Lowercase match
    assert "xhs" in result["posts"]
    assert "zhihu" in result["posts"]
    
    # Verify we tried to create crawlers for both platforms
    assert mock_crawler_factory.create_crawler.call_count == 2
    mock_crawler_factory.create_crawler.assert_any_call("xhs")
    mock_crawler_factory.create_crawler.assert_any_call("zhihu")

def test_aggregator_api_endpoint(mock_crawler_factory, mock_llm_factory):
    """Test the HTTP API endpoint"""
    client = TestClient(app)
    
    payload = {
        "query": "api test",
        "platforms": ["xhs"]
    }
    
    response = client.post("/api/aggregator/search", json=payload)
    
    assert response.status_code == 200
    data = response.json()
    assert data["query"] == "api test"
    assert "summary" in data
    assert "posts" in data
    assert "xhs" in data["posts"]

@pytest.mark.asyncio
async def test_aggregator_websocket(mock_crawler_factory, mock_llm_factory):
    """Test the WebSocket endpoint flow"""
    client = TestClient(app)
    
    with client.websocket_connect("/api/aggregator/ws") as websocket:
        # Send request
        websocket.send_json({
            "query": "ws test",
            "platforms": ["xhs"]
        })
        
        # Receive messages
        messages = []
        while True:
            try:
                data = websocket.receive_json()
                messages.append(data)
                if data["status"] == "result" or data["status"] == "error":
                    break
            except Exception:
                break
        
        # Verify message sequence
        statuses = [m["status"] for m in messages]
        assert "start" in statuses
        assert "crawling" in statuses
        assert "complete" in statuses
        assert "summarizing" in statuses
        assert "finished" in statuses
        assert "result" in statuses
        
        # Verify result content
        result_msg = next(m for m in messages if m["status"] == "result")
        assert result_msg["data"]["query"] == "ws test"
