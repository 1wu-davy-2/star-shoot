#!/usr/bin/env python
"""Django 命令行管理入口。"""
from __future__ import annotations

import os
import sys


def main() -> None:
    """设置默认配置模块并把命令行交给 Django 执行。"""
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    from django.core.management import execute_from_command_line

    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
