#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
多平台聚合爬虫 - 功能演示脚本

演示如何使用多平台聚合爬虫功能
"""

import sys


def print_usage_examples():
    """打印使用示例"""
    print("=" * 80)
    print("多平台聚合爬虫 - 使用示例")
    print("=" * 80)

    print("\n【示例1】爬取所有平台")
    print("-" * 80)
    print("命令: uv run main.py --platforms all --type search --keywords \"英国留学\"")
    print("说明: 在所有7个平台搜索关键词")

    print("\n【示例2】爬取指定平台（小红书 + 抖音）")
    print("-" * 80)
    print("命令: uv run main.py --platforms xhs,dy --type search --keywords \"人工智能\"")
    print("说明: 只在小红书和抖音搜索")

    print("\n【示例3】爬取多个视频平台")
    print("-" * 80)
    print("命令: uv run main.py --platforms dy,ks,bili --type search --keywords \"编程教程\"")
    print("说明: 在抖音、快手、B站搜索")

    print("\n【示例4】详细配置（使用Cookie登录）")
    print("-" * 80)
    print("命令: uv run main.py --platforms xhs,wb --lt cookie --type search --keywords \"留学\"")
    print("说明: 使用Cookie登录，爬取小红书和微博")

    print("\n" + "=" * 80)
    print("平台代码对照表")
    print("=" * 80)
    platforms = [
        ("xhs", "小红书"),
        ("dy", "抖音"),
        ("ks", "快手"),
        ("bili", "B站"),
        ("wb", "微博"),
        ("tieba", "贴吧"),
        ("zhihu", "知乎"),
    ]
    for code, name in platforms:
        print(f"  {code:8s} - {name}")

    print("\n" + "=" * 80)
    print("输出文件位置")
    print("=" * 80)
    print("  data/aggregated/")
    print("    ├── all_platforms_contents_YYYY-MM-DD.json     (统一格式内容数据)")
    print("    ├── all_platforms_comments_YYYY-MM-DD.json     (统一格式评论数据)")
    print("    ├── all_platforms_creators_YYYY-MM-DD.json    (统一格式创作者数据)")
    print("    ├── all_platforms_aggregated_YYYY-MM-DD.xlsx   (Excel汇总表)")
    print("    └── statistics.json                            (统计报告)")

    print("\n" + "=" * 80)
    print("配置选项")
    print("=" * 80)
    print("  在 config/base_config.py 中可以调整:")
    print("    MAX_CONCURRENT_PLATFORMS = 3  # 同时运行的平台数量")
    print("    CRAWLER_MAX_NOTES_COUNT = 15  # 每个平台爬取的内容数")
    print("    ENABLE_GET_COMMENTS = True    # 是否爬取评论")

    print("\n" + "=" * 80)
    print("注意事项")
    print("=" * 80)
    print("  1. 首次使用建议先测试少量数据")
    print("  2. 每个平台需要单独登录（二维码/手机号/Cookie）")
    print("  3. 建议并发数设置为 2-3，避免资源占用过高")
    print("  4. 爬取过程中请保持网络连接稳定")

    print("\n" + "=" * 80)


def main():
    """主函数"""
    if len(sys.argv) > 1 and sys.argv[1] in ["-h", "--help"]:
        print_usage_examples()
        return

    print("\n" + "🚀 " * 20)
    print("欢迎使用多平台聚合爬虫!")
    print("🚀 " * 20)

    print_usage_examples()

    print("\n快速开始:")
    print("  1. 查看 'MULTI_PLATFORM_GUIDE.md' 了解详细使用方法")
    print("  2. 运行: uv run main.py --platforms xhs,dy --type search --keywords \"测试\"")
    print("  3. 等待爬取完成后，查看 data/aggregated/ 目录下的汇总文件")
    print("\n")


if __name__ == "__main__":
    main()
