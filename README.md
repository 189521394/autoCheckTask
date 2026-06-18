# AutoCheckTask

河职院作业自动检查工具 — 登录一次，定时帮你盯着未交作业，Windows 桌面通知提醒。

## 功能

- 🔐 交互式 SSO 登录，凭据本地加密保存
- 📋 自动查询未交作业（课程、章节、类型、截止时间、完成进度）
- 🔔 Windows 原生通知，点击直接跳转作业页面
- ⏰ 安装后全自动：开机自启 + 每 2 小时定时检查
- 🔑 Token 过期自动刷新，无需反复登录

## 快速开始

1. 下载 `AutoCheckTask_Setup.exe`，双击安装
2. 安装完成后自动弹出登录窗口，输入学号和密码
3. 登录成功即完成配置，之后全自动运行

## 目录结构

```
├── main.py             # 入口：有配置→查作业→退出；无配置→登录
├── login.py            # SSO 登录，保存 config.json
├── getTask.py          # 作业查询 + Windows 通知
├── config.json         # 运行时生成，存放加密凭据
├── pack.iss            # Inno Setup 安装脚本
└── dist/
    └── AutoCheckTask.exe   # PyInstaller 打包产物
```

## 依赖

- Python 3.12+
- requests, pycryptodome, windows-toasts
- PyInstaller（打包用）
- Inno Setup（构建安装包用）

## 构建

```bash
# 打包 exe
pyinstaller --onefile --console --name AutoCheckTask main.py

# 用 Inno Setup 打开 pack.iss 编译安装包
```

## 许可

个人使用，无许可证。
