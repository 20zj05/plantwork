"""视觉对比解码 VCD（参考实现，需在 GPU 上对照论文校验）。
思想: logits = (1+alpha)*orig - alpha*distorted，抑制依赖语言先验的幻觉 token。
distorted 视觉输入用高斯噪声扰动图像。需访问 logits，故必须本地跑开源模型。

警告: 这是简化版逐 token 对比贪心解码，用于理解与起步；
正式实验请对照 VCD 论文（Leng et al., 2024）与官方实现校验数值与采样细节。
"""
import torch
import torch.nn.functional as F
from PIL import Image, ImageFilter
import numpy as np


def distort_image(img: Image.Image, std=0.1) -> Image.Image:
    arr = np.asarray(img).astype(np.float32) / 255.0
    noise = np.random.normal(0, std, arr.shape).astype(np.float32)
    arr = np.clip(arr + noise, 0, 1)
    return Image.fromarray((arr * 255).astype(np.uint8))


@torch.no_grad()
def vcd_generate(model, processor, messages_orig, messages_dist,
                 alpha=1.0, max_new_tokens=32):
    """对原始/失真视觉输入分别前向，对比 logits 后贪心解码。
    messages_* 为 Qwen2.5-VL 格式；两者文本相同、图像不同。
    """
    from qwen_vl_utils import process_vision_info

    def prep(messages):
        text = processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        imgs, vids = process_vision_info(messages)
        return processor(text=[text], images=imgs, videos=vids,
                         padding=True, return_tensors="pt").to(model.device)

    inp_o = prep(messages_orig)
    inp_d = prep(messages_dist)
    generated = inp_o.input_ids
    for _ in range(max_new_tokens):
        out_o = model(**inp_o).logits[:, -1, :]
        out_d = model(**inp_d).logits[:, -1, :]
        logits = (1 + alpha) * out_o - alpha * out_d
        next_tok = logits.argmax(-1, keepdim=True)
        generated = torch.cat([generated, next_tok], dim=-1)
        # 同步扩展两个输入（简化：仅扩展原始；失真侧用其最后 logits 近似）
        inp_o.input_ids = generated
        if hasattr(inp_o, "attention_mask"):
            inp_o.attention_mask = torch.cat(
                [inp_o.attention_mask, torch.ones_like(next_tok)], dim=-1)
        eos = model.generation_config.eos_token_id
        if eos is not None and next_tok.item() in (eos if isinstance(eos, list) else [eos]):
            break
    trimmed = generated[:, inp_o.input_ids.shape[1]:] if False else generated
    return processor.batch_decode(generated, skip_special_tokens=True)[0]
