"""
河职院 · 作业检查工具 — 统一入口
有配置 → 随机延迟后查作业 → 退出
无配置 → 登录（末尾自动查作业） → 退出
由 Windows 任务计划定时触发，不需要常驻后台。
"""
import sys
import os

# 修复 Windows 下 emoji 输出编码问题
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

import json
import time
import random

from getTask import check_homework
from login import main as login_main

# ===================== 路径 =====================

if getattr(sys, 'frozen', False):
    APP_DIR = os.path.dirname(sys.executable)           # PyInstaller 打包后
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))  # 开发模式

CONFIG_FILE = os.path.join(APP_DIR, "config.json")


def config_is_valid() -> bool:
    """检查配置文件是否存在且完整"""
    if not os.path.exists(CONFIG_FILE):
        return False
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        return bool(cfg.get("username") and cfg.get("password"))
    except Exception:
        return False


def load_config() -> dict | None:
    """读取配置文件"""
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        if cfg.get("username") and cfg.get("password"):
            return cfg
    except Exception:
        pass
    return None


def main():
    # ---------- 无配置 → 登录 ----------
    if not config_is_valid():
        print("📝 未检测到有效配置，请先登录...\n")
        from login import main as login_main
        try:
            login_main()
        except (KeyboardInterrupt, EOFError):
            print("\n已取消。")
        return  # login 末尾已自动查过一次，直接退出

    # ---------- 随机延迟，打散触发时间 ----------
    delay_seconds = random.randint(0, 15 * 60)  # 0 ~ 15 分钟
    if delay_seconds > 0:
        delay_min = delay_seconds // 60
        delay_sec = delay_seconds % 60
        print(f"⏳ 稍等 {delay_min} 分 {delay_sec} 秒后开始检查...")
        time.sleep(delay_seconds)

    # ---------- 检查作业 ----------
    cfg = load_config()
    if not cfg:
        print("❌ 配置文件丢失，请重新运行程序。")
        return

    print("🔍 正在检查作业...")
    try:
        check_homework(cfg)
    except Exception as e:
        print(f"⚠️ 检查失败：{e}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n已退出。")
    except EOFError:
        print("\n已退出。")
