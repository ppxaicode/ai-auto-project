# apiprobe

一个超轻量的 CLI 小工具，用来快速探测 HTTP 接口是否可用，并输出对响应内容的摘要。

## 功能

- 检查 URL 是否可访问
- 输出状态码、延迟、内容类型、服务器信息
- 自动识别 JSON / HTML / 文本响应
- JSON 响应会提取顶层 key
- 支持机器可读 JSON 输出
- 无第三方依赖，单文件可运行

## 安装

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

实际上本项目没有外部依赖，直接运行也可以。

## 使用方法

```bash
python3 main.py https://api.github.com
python3 main.py https://httpbin.org/json --timeout 5
python3 main.py https://api.github.com --json
python3 main.py --self-test
```

## 示例输出

```text
URL: https://api.github.com
Status: 200 OK
Latency: 142.6 ms
Content-Type: application/json; charset=utf-8
Server: GitHub.com
Sampled bytes: 2262
Body kind: json
Body summary:
  - body_type: dict
  - top_level_keys: ['current_user_url', 'current_user_authorizations_html_url']
```

## 为什么有用

做接口联调、排查第三方 API、确认线上 endpoint 是否活着时，这种“小而快”的探针工具比打开 Postman 更顺手。
