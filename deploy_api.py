# -*- coding: utf-8 -*-
"""通过 api.github.com 部署静态站到 GitHub Pages（不依赖被墙的 github.com）。

用法：
    python deploy_api.py <token> <用户名> [仓库名]

做三件事：
  1. 创建 public 仓库（已存在则跳过）
  2. 用 Contents API 逐个上传文件
  3. 开启 Pages（main 分支根目录），轮询发布状态
"""
import base64
import json
import os
import sys
import time
import urllib.error
import urllib.request

API = "https://api.github.com"
FILES = ["index.html", "README.md", "README.txt"]
ROOT = os.path.dirname(os.path.abspath(__file__))


def call(method, path, token, payload=None, raw=False):
    url = path if path.startswith("http") else API + path
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", "Bearer " + token)
    req.add_header("Accept", "application/vnd.github+json")
    req.add_header("X-GitHub-Api-Version", "2022-11-28")
    req.add_header("User-Agent", "dsh-deploy")
    if data:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read()
            return r.status, (body if raw else (json.loads(body) if body else None))
    except urllib.error.HTTPError as e:
        body = e.read()
        try:
            msg = json.loads(body)
        except Exception:
            msg = body[:300]
        return e.code, msg


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        return 1
    token, user = sys.argv[1], sys.argv[2]
    repo = sys.argv[3] if len(sys.argv) > 3 else "national-security-quiz"

    st, me = call("GET", "/user", token)
    if st != 200:
        print("[x] token 无效:", st, me)
        return 1
    user = me["login"]
    print("[1/4] 已认证:", user)

    st, r = call("POST", "/user/repos", token, {
        "name": repo,
        "description": "国家安全教育期末刷题网站（一题一屏 / 即时判分 / 总分统计）",
        "private": False,
        "has_issues": False,
        "has_wiki": False,
        "auto_init": False,
    })
    if st == 201:
        print("[2/4] 已创建仓库:", r["full_name"])
    elif st == 422:
        print("[2/4] 仓库已存在，直接上传")
    else:
        print("[x] 建仓库失败:", st, r)
        return 1

    for name in FILES:
        path = os.path.join(ROOT, name)
        if not os.path.exists(path):
            print("     跳过不存在的文件:", name)
            continue
        with open(path, "rb") as f:
            content = base64.b64encode(f.read()).decode()
        st, cur = call("GET", f"/repos/{user}/{repo}/contents/{name}", token)
        payload = {"message": f"add {name}", "content": content, "branch": "main"}
        if st == 200:
            payload["sha"] = cur["sha"]
        st2, res = call("PUT", f"/repos/{user}/{repo}/contents/{name}", token, payload)
        print(f"     {name}: {st2}")

    st, p = call("POST", f"/repos/{user}/{repo}/pages", token, {
        "source": {"branch": "main", "path": "/"}
    })
    if st in (201, 409):
        print("[3/4] Pages 已开启" if st == 201 else "[3/4] Pages 本来就开着")
    else:
        print("[!] Pages 开启返回:", st, p)

    url = f"https://{user}.github.io/{repo}/"
    for i in range(12):
        time.sleep(8)
        st, info = call("GET", f"/repos/{user}/{repo}/pages", token)
        status = info.get("status") if isinstance(info, dict) else "?"
        print(f"[4/4] 第{i+1}次检查，Pages 状态: {status}")
        if status in ("built", "errored"):
            break
    print("\n完成。访问地址：", url)
    return 0


if __name__ == "__main__":
    sys.exit(main())