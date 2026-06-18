"""
作业检查脚本 — 完全静默运行，只发 Windows 原生通知
读取同目录下的 config.json，由 login.py 生成
"""
import sys
import os

# 修复 Windows 下 emoji 输出编码问题
try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

import requests
import time
import json
from datetime import datetime
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import base64

# ===================== Windows 通知模块 =====================
from windows_toasts import Toast, ToastButton, InteractableWindowsToaster

HOMEWORK_URL = "https://ykt.hnzj.edu.cn/spoc/html/stud_task.html"
_TOASTER = InteractableWindowsToaster("作业检查")


def _notify(title: str, body: str, url: str | None = None, button_text: str | None = None):
    """发送 Windows 原生通知"""
    toast = Toast(text_fields=[title, body])
    if url:
        if button_text:
            toast.AddAction(ToastButton(button_text, launch=url))
        toast.launch_action = url
    _TOASTER.show_toast(toast)


def _info(title: str, body: str):
    _notify(title, body)


def _success(title: str, body: str):
    _notify(f"✅ {title}", body)


def _warning(title: str, body: str, url: str | None = None):
    _notify(f"⚠️ {title}", body, url=url)


def _error(title: str, body: str):
    _notify(f"❌ {title}", body)


def _homework_alert(count: int, course_summary: str):
    _notify(
        f"未交作业提醒",
        f"发现 {count} 个未交作业\n\n{course_summary}",
        url=HOMEWORK_URL,
        button_text="📋 查看作业",
    )


def _no_homework():
    _notify("🎉 作业状态", "太棒了，当前没有未交的作业！")

# ===================== 配置加载 =====================
if getattr(sys, 'frozen', False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_FILE = os.path.join(APP_DIR, "config.json")

# AES 加密参数（从登录页面 JS 中提取）
AES_KEY = b"c2A89L6DkTAFysjy"  # 16 bytes
AES_IV = b"dMitHORyqbeYVE0o"    # 16 bytes


def load_config() -> dict | None:
    """读取 config.json，失败返回 None"""
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            cfg = json.load(f)
        if not cfg.get("username") or not cfg.get("password"):
            _error("配置不完整", "请先运行 login.py 配置账号密码。")
            return None
        return cfg
    except FileNotFoundError:
        _error("未找到配置文件", f"请先运行 登录.py 生成 {CONFIG_FILE}")
        return None
    except Exception as e:
        _error("配置文件读取失败", str(e))
        return None


def encrypt_password(password: str) -> str:
    """
    模拟登录页面的 Encrypt() 函数
    AES-CBC, Pkcs7 padding, 结果 Base64 编码
    """
    cipher = AES.new(AES_KEY, AES.MODE_CBC, AES_IV)
    encrypted = cipher.encrypt(pad(password.encode("utf-8"), AES.block_size))
    return base64.b64encode(encrypted).decode("utf-8")


def refresh_token(cfg: dict) -> bool:
    """去 SSO 登录页面重新登录，刷新 authtoken 的有效期"""
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36"
    })

    login_url = "https://we.hnzj.edu.cn/sso/login"
    verify_url = "https://we.hnzj.edu.cn/sso/api/verify"

    try:
        session.get(login_url, timeout=15)
        enc_pwd = encrypt_password(cfg["password"])

        verify_resp = session.post(
            verify_url,
            data={
                "username": cfg["username"],
                "userpwd": enc_pwd,
                "verifcationCode": ""
            },
            headers={
                "X-Requested-With": "XMLHttpRequest",
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "Referer": login_url,
            },
            timeout=15
        )
        verify_data = verify_resp.json()

        if verify_data.get("code") == 0:
            session.post(
                login_url,
                data={"username": cfg["username"], "userpwd": enc_pwd},
                headers={
                    "Referer": login_url,
                    "Content-Type": "application/x-www-form-urlencoded",
                },
                allow_redirects=True,
                timeout=15
            )
            _success("Token 刷新成功", "已自动重新登录，Token 有效期已延长。")
            session.close()
            return True
        else:
            msg = verify_data.get("msg", "未知错误")
            if verify_data.get("code") == 100:
                _error("登录失败", "服务器要求验证码，请手动打开浏览器登录一次。")
            else:
                _error("登录验证失败", msg)
            session.close()
            return False

    except Exception as e:
        _error("登录异常", str(e))
        session.close()
        return False


def check_homework(cfg: dict):
    url = "https://ykt.hnzj.edu.cn/uni-gateway/jxapi2//student/task/gettaskmodule"
    current_timestamp = int(time.time() * 1000)

    params = {
        "stuid": cfg.get("stuid", "80651"),
        "gid": "19",
        "ttid": "",
        "sclassid": "",
        "key": "",
        "taskTypeJson": "",
        "sublastType": "",
        "type": "0",
        "pcFlag": "0",
        "timeStamap": str(current_timestamp)
    }

    headers = {
        "accept": "*/*",
        "accept-language": "zh-CN,zh;q=0.9,en-GB;q=0.8,en;q=0.7",
        "authtoken": cfg.get("auth_token", "achMO/81w8DNhds9gV+BW+as1BA1pJVg"),
        "content-type": "application/x-www-form-urlencoded",
        "referer": "https://ykt.hnzj.edu.cn/spoc/html/stud_task.html",
        "user-agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36 Edg/146.0.0.0",
        "x-requested-with": "XMLHttpRequest"
    }

    try:
        response = requests.get(url, params=params, headers=headers, timeout=15)
        response.raise_for_status()
        res_data = response.json()

        # 检测 token 是否过期
        if res_data.get("errcode") != 200:
            errmsg = res_data.get("errmsg", "")
            _warning("Token 已过期", f"errcode={res_data.get('errcode')}, errmsg={errmsg}\n正在自动刷新...")

            if refresh_token(cfg):
                response = requests.get(url, params=params, headers=headers, timeout=15)
                response.raise_for_status()
                res_data = response.json()

        if res_data.get("errcode") == 200:
            data_list = res_data.get("data", [])
            if not data_list:
                _info("作业状态", "暂无任何作业数据。")
                return

            task_infos = data_list[0].get("taskModuleInfos", [])

            if not task_infos:
                _no_homework()
            else:
                lines = []
                for task in task_infos:
                    course_name = task.get("tt_name", "未知课程")
                    chapter_name = task.get("tc_name", "未知章节")
                    task_type = task.get("tm_name", "未知类型")

                    deadline_ts = task.get("deadLine")
                    if deadline_ts:
                        deadline_str = datetime.fromtimestamp(deadline_ts / 1000).strftime('%Y-%m-%d %H:%M:%S')
                    else:
                        deadline_str = "无截止时间"

                    lines.append(f"📚 {course_name} | {chapter_name}")
                    lines.append(f"📝 {task_type} | ⏰ {deadline_str}")
                    lines.append(f"📊 进度：{task.get('complete_number', 0)}/{task.get('number', 0)}")
                    lines.append("")

                summary = "\n".join(lines).strip()
                _homework_alert(len(task_infos), summary)
        else:
            _error("获取失败", f"接口返回信息：{res_data.get('errmsg')}")

    except requests.exceptions.HTTPError as e:
        if response.status_code == 401:
            _warning("Token 过期 (401)", "正在自动刷新...")
            if refresh_token(cfg):
                check_homework(cfg)
                return
        _error("HTTP 错误", str(e))
    except Exception as e:
        _error("请求异常", str(e))


if __name__ == "__main__":
    cfg = load_config()
    if cfg:
        check_homework(cfg)
