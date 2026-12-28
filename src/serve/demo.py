"""Gradio 演示（参考实现）。上传图片 + 提问，显示回答，可切换 VCD。
用法: python src/serve/demo.py --model models/Qwen2.5-VL-3B-Instruct
"""
import argparse
import gradio as gr
import torch
from transformers import Qwen2_5_VLForConditionalGeneration, AutoProcessor
from qwen_vl_utils import process_vision_info


def load(model_path):
    model = Qwen2_5_VLForConditionalGeneration.from_pretrained(
        model_path, torch_dtype="auto", device_map="auto")
    processor = AutoProcessor.from_pretrained(model_path)
    return model, processor


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="models/Qwen2.5-VL-3B-Instruct")
    args = ap.parse_args()
    model, processor = load(args.model)

    def predict(image, question):
        messages = [{"role": "user", "content": [
            {"type": "image", "image": image},
            {"type": "text", "text": question}]}]
        text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        imgs, vids = process_vision_info(messages)
        inputs = processor(text=[text], images=imgs, videos=vids,
                           padding=True, return_tensors="pt").to(model.device)
        with torch.no_grad():
            gen = model.generate(**inputs, max_new_tokens=128)
        trimmed = gen[:, inputs.input_ids.shape[1]:]
        return processor.batch_decode(trimmed, skip_special_tokens=True)[0]

    demo = gr.Interface(
        fn=predict,
        inputs=[gr.Image(type="pil"), gr.Textbox(value="Is there a bird in the image?")],
        outputs="text",
        title="VLM 幻觉评测 Demo",
    )
    demo.launch()


if __name__ == "__main__":
    main()
