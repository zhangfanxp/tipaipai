# 数学题拍照解题助手

这是一个基于 Gradio 的本地 Web 应用。上传数学题照片后，可以调用百炼平台 OpenAI 兼容接口，让大模型给出解题思路、解题步骤、最终答案或完整解题过程。

## 功能

- 图片上传，上传组件会直接展示当前图片
- 模型下拉选择，默认 `qwen3.5-flash`
- 支持 `qwen3.5-flash` 和 `qwen3.5-plus`
- 「解题思路」：只展示当前题目的解题思路
- 「解题步骤」：展示解题思路和步骤，不给最终答案
- 「展示答案」：只展示最终答案
- 「一键解题」：展示详细思路、详细步骤和最终答案
- 调用百炼 OpenAI 兼容接口时启用 `enable_thinking`，并以流式方式展示模型回复
- 右上角设置图标弹窗，可保存百炼平台地址和 API Key
- 配置自动存储到当前项目目录下的 `config.json`
- 默认监听 `0.0.0.0`，支持局域网其他电脑访问

## 安装

你已经安装了 `uv` 的话，可以在项目目录运行：

```bash
uv venv
source .venv/bin/activate
uv pip install -r requirements.txt
```

## 启动

```bash
uv run python app.py
```

启动后，本机访问：

```text
http://127.0.0.1:7860
```

局域网其他电脑访问时，把地址中的 IP 换成本机 Mac 的局域网 IP，例如：

```text
http://192.168.1.23:7860
```

## 配置

首次启动会自动生成 `config.json`：

```json
{
  "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
  "api_key": ""
}
```

也可以在页面右上角点击设置图标，填写百炼平台地址和 API Key 后保存。

## 注意

- API Key 默认留空，需要你在页面中自行设置。
- 请确认选择的模型支持图片理解能力。
- 如果局域网无法访问，请检查 Mac 防火墙或路由器网络策略。
