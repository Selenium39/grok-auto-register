# Grok Register

[English](README.md) | 中文

用于授权场景下的 xAI/Grok 注册流程自动化测试。脚本使用 DrissionPage 驱动 Chromium，通过 [ChatTempMail](https://chat-tempmail.com/zh) 获取临时邮箱验证码，完成注册流程，并将生成的 `sso` cookie 写入本地输出文件。

> 请仅在你拥有权限的账号和环境中使用本项目。请遵守目标服务的使用条款和速率限制。

## 功能

- 每轮注册都会启动一个新的 Chromium 实例。
- 使用 [ChatTempMail](https://chat-tempmail.com/zh) 创建临时邮箱并轮询验证码邮件。
- 自动填写邮箱、验证码、资料和密码字段。
- 默认使用 headless 模式，也可以切换到可视化浏览器窗口进行调试。
- 将 `sso` 值按每行一个持续追加到本地输出文件。

## 环境要求

- 推荐 Python 3.12 或 3.13。
- 本机需要可用的 Chromium 或 Chrome。
- 需要 [ChatTempMail](https://chat-tempmail.com/zh) API key。

安装依赖：

```bash
pip install -r requirements.txt
```

## 配置

运行前，打开 `openai_register.py`，将占位的 [ChatTempMail](https://chat-tempmail.com/zh) API key 替换为你的真实 key：

```python
API_KEY = "your_real_api_key_here"
```

提交到 GitHub 前请保留占位值。不要提交真实 API key、cookie 或 `sso.txt` 等运行产物。

## 使用方式

运行一轮注册：

```bash
python3 main.py --count 1
```

持续运行，直到手动中断：

```bash
python3 main.py
```

指定自定义输出文件：

```bash
python3 main.py --count 1 --output ./output-sso.txt
```

显示浏览器窗口用于调试：

```bash
DPE_HEADLESS=0 python3 main.py --count 1
```

## 命令行参数

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--count` | `0` | 执行轮数。`0` 表示无限循环。 |
| `--output` | `sso.txt` | 收集到的 `sso` 值输出路径。 |
| `--extract-numbers` | 关闭 | 注册完成后额外提取页面可见数字文本。 |

## 输出

默认情况下，脚本会将收集到的值追加写入：

```text
sso.txt
```

每行包含一个 `sso` 值。该文件包含会话 cookie，可能授予账号访问权限，请按敏感文件处理。

## 安全说明

- 不要提交 `sso.txt`、`.env`、API key、cookie 或其他凭据。
- 如果 API key 曾经被提交或公开分享，请立即轮换。
- 生成的 cookie 应妥善保管，不再需要时及时删除。
- 在真实账号或服务上运行前，请先审查代码。

## 项目结构

```text
main.py                  主浏览器自动化流程
openai_register.py       [ChatTempMail](https://chat-tempmail.com/zh) 邮箱与验证码辅助逻辑
turnstilePatch/          浏览器流程使用的 Chromium 扩展文件
requirements.txt         Python 依赖列表
```

## 免责声明

本项目与 xAI、Grok、OpenAI、[ChatTempMail](https://chat-tempmail.com/zh) 或 Cloudflare 无关联。请负责任地使用，并仅在获得授权的场景中运行。
