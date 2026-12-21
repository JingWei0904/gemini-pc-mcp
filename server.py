"""
Gemini PC MCP（安全沙盒版）
==========================
通过 MCP (Streamable HTTP) + Tailscale Funnel，让 Gemini 桌面端 / 网页版 / 手机端
安全地访问并操作你 Windows 电脑上的【指定沙盒目录】。

安全设计：
- 所有文件读写严格锁死在 WORKSPACE_DIR 内，自动拦截 ../ 路径穿越；
- 默认仅开放基础信息查询与沙盒文件读写工具，不暴露任意终端命令执行；
- 开启 stateless_http 与 json_response，对云端公网隧道转发高度友好。
"""

from __future__ import annotations

import datetime
import os
import platform
import socket
from pathlib import Path

import uvicorn
from mcp.server.mcpserver import MCPServer
from mcp.server.transport_security import TransportSecuritySettings

# =========================================================
# 1. 安全沙盒目录配置（支持通过环境变量 GEMINI_PC_WORKSPACE 自定义）
# =========================================================
DEFAULT_WORKSPACE = Path(__file__).resolve().parent / "workspace"
WORKSPACE_DIR = Path(
    os.environ.get("GEMINI_PC_WORKSPACE", str(DEFAULT_WORKSPACE))
).resolve()
WORKSPACE_DIR.mkdir(parents=True, exist_ok=True)


def _safe_path(rel_path: str) -> Path:
    """将相对路径安全解析到沙盒目录内，严防 ../ 越界访问"""
    cleaned = (rel_path or "").strip().lstrip("/\\")
    target = (WORKSPACE_DIR / cleaned).resolve()
    if target != WORKSPACE_DIR and not target.is_relative_to(WORKSPACE_DIR):
        raise ValueError("权限被拒绝：禁止访问沙盒工作目录以外的路径。")
    return target


# =========================================================
# 2. 定义 MCPServer 与暴露给 Gemini 的安全工具
# =========================================================
mcp = MCPServer(
    name="gemini-pc-mcp",
    instructions=(
        "你是用户的个人电脑助手，连接到了用户电脑上的安全沙盒目录。"
        "你只能读写该沙盒目录内的文件，不能访问系统其他位置。"
    ),
)


@mcp.tool()
def get_pc_info() -> str:
    """获取当前连接的电脑基础信息（主机名、系统版本、当前时间、沙盒目录路径）。"""
    now = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    return (
        f"主机名：{socket.gethostname()}\n"
        f"操作系统：{platform.system()} {platform.release()} ({platform.machine()})\n"
        f"Python 版本：{platform.python_version()}\n"
        f"当前电脑时间：{now}\n"
        f"允许操作的沙盒目录：{WORKSPACE_DIR}"
    )


@mcp.tool()
def list_files(subpath: str = "") -> str:
    """列出沙盒工作目录（或其子目录）里的所有文件与文件夹。"""
    target = _safe_path(subpath)
    if not target.exists():
        return f"文件未找到：目录不存在（{subpath or '/'}）"
    if not target.is_dir():
        return f"错误：{subpath} 不是一个文件夹。"

    entries = sorted(target.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    if not entries:
        return "当前目录为空。"

    lines = []
    for item in entries:
        kind = "[文件夹]" if item.is_dir() else f"[文件 {item.stat().st_size} B]"
        lines.append(f"- {kind} {item.relative_to(WORKSPACE_DIR)}")
    return "\n".join(lines)


@mcp.tool()
def read_file(rel_path: str) -> str:
    """读取沙盒工作目录内某个文本文件的内容（UTF-8 编码）。"""
    target = _safe_path(rel_path)
    if not target.exists() or not target.is_file():
        return f"文件未找到：{rel_path}"
    if target.stat().st_size > 200_000:
        return "错误：文件超过 200 KB，暂不支持读取超大文本。"
    try:
        return target.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return target.read_text(encoding="gb18030", errors="replace")


@mcp.tool()
def write_file(rel_path: str, content: str) -> str:
    """在沙盒工作目录内新建或覆盖写入一个文本文件（会自动创建上级文件夹）。"""
    if not rel_path or not rel_path.strip():
        return "错误：请提供有效的相对文件名。"
    target = _safe_path(rel_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(content, encoding="utf-8")
    return f"操作成功完成：已写入 {target.relative_to(WORKSPACE_DIR)}（共 {len(content)} 字符）"


# =========================================================
# 3. 构建 Streamable HTTP 应用（兼容公网隧道反向代理）
# =========================================================
app = mcp.streamable_http_app(
    streamable_http_path="/mcp",
    json_response=True,
    stateless_http=True,
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=False
    ),
)

if __name__ == "__main__":
    port = int(os.environ.get("MCP_PORT", "8765"))
    print("=" * 60)
    print("Gemini PC MCP (Sandbox Edition) is running!")
    print(f"Local MCP URL: http://127.0.0.1:{port}/mcp")
    print(f"Workspace Dir: {WORKSPACE_DIR}")
    print("Press Ctrl+C to stop.")
    print("=" * 60)
    uvicorn.run(app, host="127.0.0.1", port=port, log_level="info")
