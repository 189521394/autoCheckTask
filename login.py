"""
登录配置工具 — 交互式 CLI
输入账号密码 → 确认 → SSO 登录验证 → 写入 config.json
"""
import os
import sys
import json
import requests
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
import base64

# ===================== 路径 =====================
if getattr(sys, 'frozen', False):
    APP_DIR = os.path.dirname(sys.executable)
else:
    APP_DIR = os.path.dirname(os.path.abspath(__file__))

CONFIG_FILE = os.path.join(APP_DIR, "config.json")

AES_KEY = b"c2A89L6DkTAFysjy"
AES_IV = b"dMitHORyqbeYVE0o"
LOGIN_URL = "https://we.hnzj.edu.cn/sso/login"
VERIFY_URL = "https://we.hnzj.edu.cn/sso/api/verify"
AUTH_TOKEN = "achMO/81w8DNhds9gV+BW+as1BA1pJVg"


def encrypt_password(password: str) -> str:
    cipher = AES.new(AES_KEY, AES.MODE_CBC, AES_IV)
    encrypted = cipher.encrypt(pad(password.encode("utf-8"), AES.block_size))
    return base64.b64encode(encrypted).decode("utf-8")


def load_config() -> dict:
    """读取现有配置文件"""
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except (json.JSONDecodeError, IOError):
            pass
    return {"username": "", "password": "", "stuid": "80651", "auth_token": AUTH_TOKEN}


def save_config(config: dict):
    """写入配置文件"""
    config.pop("comment", None)
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=4)
    print(f"\n✅ 配置已保存到：{CONFIG_FILE}")


def run_gettask():
    """运行作业检查（直接调用 getTask 模块）"""
    print("\n🚀 正在检查作业...")
    from getTask import check_homework, load_config as g_load_config
    cfg = g_load_config()
    if cfg:
        check_homework(cfg)


def test_login(username: str, password: str) -> tuple[bool, str]:
    """
    尝试 SSO 登录，返回 (成功与否, 消息)
    """
    session = requests.Session()
    session.headers.update({
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    })

    try:
        # Step 1: GET login page
        print("  🔑 正在访问登录页面...")
        session.get(LOGIN_URL, timeout=15)

        # Step 2: POST verify
        enc_pwd = encrypt_password(password)
        print("  🔐 正在验证账号密码...")
        verify_resp = session.post(
            VERIFY_URL,
            data={
                "username": username,
                "userpwd": enc_pwd,
                "verifcationCode": ""
            },
            headers={
                "X-Requested-With": "XMLHttpRequest",
                "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8",
                "Referer": LOGIN_URL,
            },
            timeout=15
        )
        verify_data = verify_resp.json()

        if verify_data.get("code") != 0:
            msg = verify_data.get("msg", "未知错误")
            if verify_data.get("code") == 100:
                return False, f"服务器要求验证码，请稍后再试或手动浏览器登录一次：{LOGIN_URL}"
            return False, f"验证失败：{msg}"

        # Step 3: Submit login form
        print("  📋 正在提交登录...")
        login_resp = session.post(
            LOGIN_URL,
            data={
                "username": username,
                "userpwd": enc_pwd,
            },
            headers={
                "Referer": LOGIN_URL,
                "Content-Type": "application/x-www-form-urlencoded",
            },
            allow_redirects=True,
            timeout=15
        )

        if "i.hnzj.edu.cn" in login_resp.url:
            return True, "登录成功！"
        else:
            return False, f"登录后跳转异常，最终页面：{login_resp.url}"

    except requests.exceptions.Timeout:
        return False, "连接超时，请检查网络"
    except requests.exceptions.ConnectionError:
        return False, "无法连接到服务器，请检查网络"
    except Exception as e:
        return False, f"登录异常：{e}"
    finally:
        session.close()


def input_with_default(prompt: str, default: str = "") -> str:
    """带默认值的输入，直接回车使用默认值"""
    if default:
        result = input(f"{prompt} [{default}]：").strip()
        return result if result else default
    else:
        while True:
            result = input(f"{prompt}：").strip()
            if result:
                return result
            print("  ⚠️ 此项不能为空，请重新输入")


def print_header():
    print()
    print("=" * 50)
    print("       河职院 · 作业检查工具 — 登录配置")
    print("=" * 50)
    print()


def main():
    print_header()

    # 加载已有配置
    old_config = load_config()
    old_username = old_config.get("username", "")
    old_password = old_config.get("password", "")

    if old_username and old_password:
        print(f"📁 检测到已有配置：")
        print(f"   账号：{old_username}")
        print(f"   密码：{old_password}")
        print()
        choice = input("是否使用已有配置？[y/n]：").strip().lower()
        if choice in ("", "y", "yes"):
            username, password = old_username, old_password
            print("\n🔍 正在验证已有配置...")
            ok, msg = test_login(username, password)
            if ok:
                print(f"  ✅ {msg}")
                save_config({"username": username, "password": password,
                             "stuid": old_config.get("stuid", "80651"),
                             "auth_token": old_config.get("auth_token", AUTH_TOKEN)})
                print("\n🎉 配置完成！")
                run_gettask()
                return
            else:
                print(f"  ❌ {msg}")
                print("  ⚠️ 已有配置验证失败，请重新输入\n")
        else:
            # 用户拒绝使用已有配置，清空默认值
            old_username = ""
            old_password = ""

    # ====== 输入循环 ======
    username = old_username
    password = old_password

    while True:
        print("-" * 50)
        print("📝 请输入账号密码")
        print("💡 输错了？别担心，下一步确认时还能修改")
        print("-" * 50)

        username = input_with_default("  学号/工号", username)
        password = input_with_default("  密码", password)

        # 确认环节
        print()
        print("=" * 50)
        print("📋 请确认信息：")
        print(f"   学号/工号：{username}")
        print(f"   密码：     {password}")
        print("=" * 50)
        print()
        print("  [y] 确认，开始验证登录")
        print("  [e] 重新编辑")
        print("  [q] 退出")
        print()

        choice = input("请选择 [y/e/q]：").strip().lower()

        if choice in ("", "y", "yes"):
            # 确认 → 测试登录
            print()
            print("🔍 正在验证登录，请稍候...")
            ok, msg = test_login(username, password)

            if ok:
                print(f"  ✅ {msg}")
                config = {
                    "username": username,
                    "password": password,
                    "stuid": old_config.get("stuid", "80651"),
                    "auth_token": old_config.get("auth_token", AUTH_TOKEN),
                }
                save_config(config)
                print()
                print("=" * 50)
                print("🎉 配置完成！")
                print("=" * 50)
                run_gettask()
                return
            else:
                print(f"  ❌ {msg}")
                print()
                choice2 = input("是否重新输入？[y/n]：").strip().lower()
                if choice2 in ("n", "no"):
                    print("已退出。")
                    return
                # 否则回到输入循环

        elif choice in ("e", "edit"):
            # 编辑 → 回到循环
            continue

        elif choice in ("q", "quit", "exit"):
            print("已退出，未保存任何更改。")
            return

        else:
            print("  ⚠️ 无效选项，请重新选择\n")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n已取消。")
    except EOFError:
        print("\n已退出。")
