# Gemini PC MCP · 让 Gemini 安全遥控你的本地电脑

![Python](https://img.shields.io/badge/Python-3.12-6366F1?style=flat-square)
![MCP](https://img.shields.io/badge/Protocol-MCP%202.x%20Streamable%20HTTP-10B981?style=flat-square)
![Tailscale](https://img.shields.io/badge/Tunnel-Tailscale%20Funnel%20HTTPS-3B82F6?style=flat-square)

> 基于 **MCP Python SDK 2.x（Streamable HTTP）** 与 **Tailscale Funnel**，将本地 Windows 安全沙盒目录接入 **Gemini「自定义关联应用」**，实现网页端 / 桌面端 / 手机端 Gemini 随时远程读取、创建电脑文件与查询系统信息。

---

## 架构原理

```text
┌──────────────────────────┐     HTTPS (Tailscale Funnel)     ┌──────────────────────────────┐
│  Gemini 桌面 / 网页 / 手机 │  ──────── POST /mcp ───────────▶ │   本地 gemini-pc-mcp 服务     │
│  「关联应用 -> + 自定义」   │                                  │  Python + MCPServer 2.x      │
│  一键调用本机沙盒工具       │  ◀────── JSON-RPC 2.0 ────────── │  · 严格路径穿越防护 (_safe_path)│
└──────────────────────────┘                                  │  · 仅暴露指定安全沙盒目录     │
                                                              └──────────────────────────────┘
```

## 内置安全工具

| 工具名 | 功能描述 |
| :--- | :--- |
| `get_pc_info` | 获取本机主机名、系统版本、Python 版本、当前时间与沙盒路径 |
| `list_files` | 列出沙盒目录（或子目录）中的文件与大小 |
| `read_file` | 读取沙盒内的 UTF-8 / GB18030 文本文件（限制 200 KB 以内） |
| `write_file` | 在沙盒内新建或覆写文本文件（如远程创建 `hello.py`） |

> 默认通过环境变量 `GEMINI_PC_WORKSPACE` 指定沙盒目录（未设置时默认为项目下的 `./workspace`）。所有路径均经 `is_relative_to` 校验，严防 `../` 越界访问，且首版不开放任意终端命令执行。

---

## 快速上手（3 步打通）

### 1. 安装依赖
```bash
pip install -r requirements.txt
```
同时确保本机已安装并登录 [Tailscale](https://tailscale.com/)，并在后台启用 Funnel。

### 2. 启动本机 MCP 服务与公网隧道
- 双击 `启动_MCP服务.bat`（监听 `http://127.0.0.1:8765/mcp`）
- 双击 `启动_公网隧道.bat`（通过 `tailscale funnel 8765` 获得永久固定 HTTPS 域名）

### 3. 挂载到 Gemini
1. 打开 Gemini → **设置 → 关联应用 → `+ 自定义` → 连接到 MCP 服务器**
2. 输入 `https://<你的-tailscale-域名>/mcp`（注意末尾带 `/mcp`）→ 点击 **下一个**
3. 看到 4 个工具全部出现绿勾后点击 **关联**
4. 在自定义应用里点击 **立即使用**，直接让 Gemini 查电脑信息、读文件或新建脚本！

## 安全使用建议
- 不用时直接关闭两个黑框窗口，公网入口即刻断开；
- 如需升级添加终端命令执行或 `computer use` 桌面操控能力，请务必接入 OAuth 2.1 / 强鉴权并保留高危操作单次授权提示。
