# -*- coding: utf-8 -*-
# Copyright (c) 2025 relakkes@gmail.com
#
# This file is part of MediaCrawler project.
# Repository: https://github.com/NanmiCoder/MediaCrawler/blob/main/services/report_manager.py
# GitHub: https://github.com/NanmiCoder
# Licensed under NON-COMMERCIAL LEARNING LICENSE 1.1
#

import json
import os
import uuid
import time
from typing import Dict, Optional, List

class ReportManager:
    def __init__(self, data_dir: str = "data/reports"):
        self.data_dir = data_dir
        os.makedirs(self.data_dir, exist_ok=True)

    def save_report(self, report_data: Dict) -> str:
        """
        Save report to JSON file and return report ID.
        """
        report_id = str(uuid.uuid4())
        timestamp = int(time.time())
        report_data["id"] = report_id
        report_data["created_at"] = timestamp
        
        file_path = os.path.join(self.data_dir, f"{report_id}.json")
        
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(report_data, f, ensure_ascii=False, indent=2)
            
        return report_id

    def get_report(self, report_id: str) -> Optional[Dict]:
        """
        Load report by ID.
        """
        file_path = os.path.join(self.data_dir, f"{report_id}.json")
        if not os.path.exists(file_path):
            return None
            
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return None

    def list_reports(self, limit: int = 20) -> List[Dict]:
        """
        List recent reports (metadata only).
        """
        reports = []
        try:
            files = sorted(os.listdir(self.data_dir), key=lambda x: os.path.getmtime(os.path.join(self.data_dir, x)), reverse=True)
            for f in files[:limit]:
                if f.endswith(".json"):
                    data = self.get_report(f.replace(".json", ""))
                    if data:
                        reports.append({
                            "id": data.get("id"),
                            "query": data.get("query"),
                            "created_at": data.get("created_at"),
                            "summary_preview": data.get("summary", "")[:100]
                        })
        except Exception:
            pass
        return reports
