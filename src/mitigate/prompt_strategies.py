"""免训练缓解 M1：prompt 策略。返回 Qwen2.5-VL messages。"""

SYSTEM = {
    "baseline": "You are a helpful assistant. Answer strictly with 'yes' or 'no'.",
    "grounding": (
        "You are a careful visual inspector. First locate the relevant region in the "
        "image, then decide. Answer strictly with 'yes' or 'no'."
    ),
    "observe_then_answer": (
        "Describe only what is actually visible in the image, do not guess. "
        "Then answer the question strictly with 'yes' or 'no'."
    ),
    "cot": (
        "Think step by step about the visual evidence, then give a final answer "
        "strictly as 'yes' or 'no'."
    ),
}


def build_messages(image_path, question, strategy="baseline"):
    sys = SYSTEM.get(strategy, SYSTEM["baseline"])
    return [
        {"role": "system", "content": [{"type": "text", "text": sys}]},
        {"role": "user", "content": [
            {"type": "image", "image": image_path},
            {"type": "text", "text": question},
        ]},
    ]
