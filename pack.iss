; ============================================================
; AutoCheckTask — Inno Setup 安装脚本
; 河职院作业检查工具
; ============================================================

[Setup]
AppName=AutoCheckTask
AppVersion=1.0
; {userpf} 是当前用户的 AppData\Local\Programs，不需要管理员权限
DefaultDirName={userpf}\AutoCheckTask
DefaultGroupName=AutoCheckTask
OutputBaseFilename=AutoCheckTask_Setup
Compression=lzma2
SolidCompression=yes
UninstallDisplayName=AutoCheckTask
; 明确指定不需要管理员权限即可安装
PrivilegesRequired=lowest

[Files]
Source: "dist\AutoCheckTask.exe"; DestDir: "{app}"; Flags: ignoreversion

[Icons]
; 开始菜单快捷方式
Name: "{group}\AutoCheckTask"; Filename: "{app}\AutoCheckTask.exe"
; 开机自启（用户每次登录时触发检查）
Name: "{userstartup}\AutoCheckTask"; Filename: "{app}\AutoCheckTask.exe"

[Run]
; 1. 安装完成后立刻启动，用户完成首次登录配置
Filename: "{app}\AutoCheckTask.exe"; Description: "立刻运行 AutoCheckTask 完成初始化配置"; Flags: postinstall nowait skipifsilent

; 2. 创建 Windows 任务计划：每天每 2 小时触发一次
; 移除了 /rl highest，适配普通用户权限，防止由于权限不足导致任务创建失败
Filename: "schtasks"; \
    Parameters: "/create /tn AutoCheckTask /tr ""{app}\AutoCheckTask.exe"" /sc daily /st 00:00 /ri 120 /du 24:00 /f"; \
    Flags: runhidden waituntilterminated

[UninstallRun]
; 卸载时删除任务计划
Filename: "schtasks"; Parameters: "/delete /tn AutoCheckTask /f"; Flags: runhidden waituntilterminated

[UninstallDelete]
; 卸载时清理开机自启快捷方式
Type: files; Name: "{userstartup}\AutoCheckTask.lnk"