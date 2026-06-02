import base64
import json
import mimetypes
from pathlib import Path

import gradio as gr
from openai import OpenAI


APP_DIR = Path(__file__).resolve().parent
CONFIG_PATH = APP_DIR / "config.json"

DEFAULT_CONFIG = {
    "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    "api_key": "",
}

MODEL_OPTIONS = ["qwen3.5-flash", "qwen3.5-plus"]

APP_CSS = """
.app-shell {
    max-width: 1180px;
    margin: 0 auto;
}

.topbar {
    align-items: center;
    border-bottom: 1px solid #e5e7eb;
    padding-bottom: 12px;
}

.topbar h1 {
    margin: 0;
    font-size: 24px;
    line-height: 1.25;
}

.settings-button {
    min-width: 42px !important;
    width: 42px;
    height: 42px;
    padding: 0 !important;
    border-radius: 8px;
    font-size: 20px;
    line-height: 1;
}

.settings-button button {
    min-width: 42px !important;
    width: 42px;
    height: 42px;
    padding: 0 !important;
    border-radius: 8px;
    font-size: 20px;
    line-height: 1;
}

.settings-column {
    flex-grow: 0 !important;
}

.main-layout {
    align-items: stretch;
}

.control-panel {
    justify-content: flex-start;
    gap: 12px;
}

.settings-popup {
    position: fixed;
    top: 72px;
    right: max(24px, calc((100vw - 1180px) / 2));
    z-index: 1000;
    width: min(560px, calc(100vw - 32px));
}

.settings-panel {
    max-height: calc(100vh - 48px);
    overflow: auto;
    background: #ffffff;
    border: 1px solid #e5e7eb;
    border-radius: 8px;
    box-shadow: 0 18px 40px rgba(15, 23, 42, 0.18);
    padding: 20px;
}

.settings-panel h2 {
    margin-top: 0;
    font-size: 20px;
}

.action-row button {
    min-height: 44px;
}

.primary-action button {
    min-height: 48px;
    font-weight: 600;
}

@media (max-width: 760px) {
    .topbar h1 {
        font-size: 20px;
    }

    .settings-button,
    .settings-button button {
        min-width: 38px !important;
        width: 38px;
        height: 38px;
    }

    .settings-popup {
        top: 64px;
        right: 16px;
    }
}
"""


def ensure_config() -> dict:
    if not CONFIG_PATH.exists():
        CONFIG_PATH.write_text(
            json.dumps(DEFAULT_CONFIG, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        return DEFAULT_CONFIG.copy()

    try:
        loaded = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        loaded = {}

    config = DEFAULT_CONFIG.copy()
    config.update({key: value for key, value in loaded.items() if key in config})

    if config != loaded:
        CONFIG_PATH.write_text(
            json.dumps(config, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    return config


def save_config(base_url: str, api_key: str):
    base_url = (base_url or "").strip() or DEFAULT_CONFIG["base_url"]
    api_key = (api_key or "").strip()

    config = {
        "base_url": base_url,
        "api_key": api_key,
    }
    CONFIG_PATH.write_text(
        json.dumps(config, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    gr.Info("LLM 设置已保存。")
    return gr.update(visible=False)


def open_settings():
    return gr.update(visible=True)


def close_settings():
    return gr.update(visible=False), ""


def image_to_data_url(image_path: str) -> str:
    path = Path(image_path)
    mime_type = mimetypes.guess_type(path.name)[0] or "image/png"
    encoded = base64.b64encode(path.read_bytes()).decode("utf-8")
    return f"data:{mime_type};base64,{encoded}"


def call_llm(image_path: str, model: str, mode: str):
    if not image_path:
        yield "请先上传数学题照片。"
        return

    config = ensure_config()
    if not config.get("api_key"):
        yield "请先点击右上角设置图标，填写并保存百炼平台 API Key。"
        return

    if model not in MODEL_OPTIONS:
        model = MODEL_OPTIONS[0]

    mode_prompts = {
        "idea": (
            "你是一名耐心的数学老师。请根据图片中的数学题，只给出解题思路，"
            "用于启发学生继续思考。不要给出完整解题步骤，不要透露最终答案。"
        ),
        "steps": (
            "你是一名耐心的数学老师。请根据图片中的数学题，给出解题思路和必要的解题步骤，"
            "用于启发学生解题。不要给出最终答案。"
        ),
        "answer": (
            "你是一名严谨的数学老师。请根据图片中的数学题，只给出最终答案。"
            "不要展示解题思路，不要展示解题步骤。"
        ),
        "full": (
            "你是一名耐心且严谨的数学老师。请根据图片中的数学题，展示详细解题思路、"
            "详细解题步骤和最终答案。请用清晰的 Markdown 排版。"
        ),
    }

    user_prompt = mode_prompts[mode]
    image_url = image_to_data_url(image_path)

    client = OpenAI(
        api_key=config["api_key"],
        base_url=config["base_url"],
    )

    try:
        completion = client.chat.completions.create(
            model=model,
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你擅长识别图片中的数学题并进行数学推理。"
                        "如果图片不清晰或题目不完整，请直接说明需要重新上传更清晰的图片。"
                    ),
                },
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": user_prompt},
                        {"type": "image_url", "image_url": {"url": image_url}},
                    ],
                },
            ],
            temperature=0.2,
            extra_body={"enable_thinking": True},
            stream=True,
        )

        answer = ""
        is_answering = False
        yield "模型正在思考，请稍候..."

        for chunk in completion:
            delta = chunk.choices[0].delta

            # 百炼深度思考模型可能返回 reasoning_content；这里消费但不直接展示。
            if (
                hasattr(delta, "reasoning_content")
                and delta.reasoning_content is not None
                and not is_answering
            ):
                continue

            if hasattr(delta, "content") and delta.content:
                is_answering = True
                answer += delta.content
                yield answer
    except Exception as exc:
        yield f"调用大模型失败：{exc}"
        return

    if not answer:
        yield "模型没有返回内容，请重试。"


def show_idea(image_path: str, model: str):
    yield from call_llm(image_path, model, "idea")


def show_steps(image_path: str, model: str):
    yield from call_llm(image_path, model, "steps")


def show_answer(image_path: str, model: str):
    yield from call_llm(image_path, model, "answer")


def solve_full(image_path: str, model: str):
    yield from call_llm(image_path, model, "full")


def build_app():
    config = ensure_config()

    with gr.Blocks(title="数学题拍照解题助手") as demo:
        with gr.Column(elem_classes=["app-shell"]):
            with gr.Row(elem_classes=["topbar"]):
                gr.HTML("<h1>数学题拍照解题助手</h1>")
                with gr.Column(scale=0, min_width=48, elem_classes=["settings-column"]):
                    settings_button = gr.Button(
                        "⚙",
                        variant="secondary",
                        elem_classes=["settings-button"],
                    )

            with gr.Row(elem_classes=["main-layout"]):
                with gr.Column(scale=3):
                    upload_image = gr.Image(
                        label="图片上传",
                        type="filepath",
                        sources=["upload", "clipboard"],
                    )

                with gr.Column(scale=2, elem_classes=["control-panel"]):
                    model_choice = gr.Dropdown(
                        label="模型选择",
                        choices=MODEL_OPTIONS,
                        value=MODEL_OPTIONS[0],
                    )

                    with gr.Row(elem_classes=["action-row"]):
                        idea_button = gr.Button("解题思路", variant="secondary")
                        steps_button = gr.Button("解题步骤", variant="secondary")
                    with gr.Row(elem_classes=["action-row"]):
                        answer_button = gr.Button("展示答案", variant="secondary")
                    with gr.Row(elem_classes=["primary-action"]):
                        full_button = gr.Button("一键解题", variant="primary")

            result = gr.Markdown(label="模型输出", value="上传题目图片后，选择需要的解题方式。")

        with gr.Column(visible=False, elem_classes=["settings-popup"]) as settings_modal:
            with gr.Column(elem_classes=["settings-panel"]):
                gr.HTML("<h2>模型设置</h2>")
                base_url_input = gr.Textbox(
                    label="百炼平台地址",
                    value=config["base_url"],
                    placeholder=DEFAULT_CONFIG["base_url"],
                )
                api_key_input = gr.Textbox(
                    label="API Key",
                    value=config["api_key"],
                    type="password",
                    placeholder="请输入百炼平台 API Key",
                )
                settings_status = gr.Markdown()
                with gr.Row():
                    save_button = gr.Button("保存", variant="primary")
                    cancel_button = gr.Button("取消", variant="secondary")

        settings_button.click(
            fn=open_settings,
            inputs=None,
            outputs=settings_modal,
            show_progress="hidden",
            queue=False,
        )
        cancel_button.click(
            fn=close_settings,
            inputs=None,
            outputs=[settings_modal, settings_status],
            show_progress="hidden",
            queue=False,
        )
        save_button.click(
            fn=save_config,
            inputs=[base_url_input, api_key_input],
            outputs=settings_modal,
            show_progress="hidden",
            queue=False,
        )

        idea_button.click(
            fn=show_idea,
            inputs=[upload_image, model_choice],
            outputs=result,
        )
        steps_button.click(
            fn=show_steps,
            inputs=[upload_image, model_choice],
            outputs=result,
        )
        answer_button.click(
            fn=show_answer,
            inputs=[upload_image, model_choice],
            outputs=result,
        )
        full_button.click(
            fn=solve_full,
            inputs=[upload_image, model_choice],
            outputs=result,
        )

    return demo


if __name__ == "__main__":
    app = build_app()
    app.queue().launch(server_name="0.0.0.0", server_port=7861, css=APP_CSS)
