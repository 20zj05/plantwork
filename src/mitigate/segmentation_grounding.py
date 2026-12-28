"""核心创新模块：分割接地（segmentation grounding）。
用病斑掩码/面积比例作为 VLM 的视觉/文本接地信号。

接地模式（视觉）：
- overlay : 半透明填充叠加（会遮挡病害颜色特征，分类可能下降）
- contour : 仅画病斑轮廓线（不遮挡内部纹理/颜色，推荐）
- bbox    : 仅画病斑外接框（最轻量）
- crop    : 裁剪病斑区域（聚焦但丢上下文）
文本证据：
- ratio_text : 把病斑面积比例写入 prompt
组合：
- combo         : overlay + ratio_text
- combo_contour : contour + ratio_text（推荐：视觉提示不遮挡 + 定量证据）

掩码约定：二值 PNG（病斑非0），与图像同尺寸；兼容 0/255 与 0/类别ID。
"""
from PIL import Image
import numpy as np


def load_mask(mask_path, size=None):
    m = Image.open(mask_path).convert("L")
    if size is not None and m.size != size:
        m = m.resize(size, Image.NEAREST)
    return (np.asarray(m) != 0).astype(np.uint8)


def overlay_mask(image, mask, color=(255, 0, 0), alpha=0.45):
    base = np.asarray(image.convert("RGB")).astype(np.float32)
    out = base.copy()
    region = mask == 1
    highlight = np.array(color, dtype=np.float32)
    out[region] = (1 - alpha) * base[region] + alpha * highlight
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


def contour_mask(image, mask, color=(255, 0, 0), thickness=2):
    import cv2
    img = np.asarray(image.convert("RGB")).copy()
    contours, _ = cv2.findContours((mask * 255).astype(np.uint8),
                                   cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(img, contours, -1, color, thickness)
    return Image.fromarray(img)


def bbox_mask(image, mask, color=(0, 255, 0), thickness=2):
    import cv2
    img = np.asarray(image.convert("RGB")).copy()
    ys, xs = np.where(mask == 1)
    if len(xs):
        cv2.rectangle(img, (int(xs.min()), int(ys.min())),
                      (int(xs.max()), int(ys.max())), color, thickness)
    return Image.fromarray(img)


def crop_lesion(image, mask, padding=20):
    ys, xs = np.where(mask == 1)
    if len(xs) == 0:
        return image
    w, h = image.size
    x0 = max(0, xs.min() - padding); x1 = min(w, xs.max() + padding)
    y0 = max(0, ys.min() - padding); y1 = min(h, ys.max() + padding)
    return image.crop((x0, y0, x1, y1))


def ratio_text(lesion_ratio):
    return (f"Evidence: the lesion area ratio computed by segmentation is "
            f"{lesion_ratio * 100:.1f}% of the leaf area.")


# 模式 -> 视觉处理；是否加文本证据
_VISUAL = {"overlay": "overlay", "contour": "contour", "bbox": "bbox",
           "crop": "crop", "combo": "overlay", "combo_contour": "contour"}
_RATIO = {"ratio_text", "combo", "combo_contour"}


def build_grounded_messages(image_path, question, mode, mask_path=None,
                            lesion_ratio=None):
    """mode in {overlay,contour,bbox,crop,ratio_text,combo,combo_contour,none}。"""
    image = Image.open(image_path).convert("RGB")
    text = question
    vis = _VISUAL.get(mode)
    mask = load_mask(mask_path, size=image.size) if (vis and mask_path) else None
    if mask is not None:
        if vis == "overlay":
            image = overlay_mask(image, mask)
        elif vis == "contour":
            image = contour_mask(image, mask)
        elif vis == "bbox":
            image = bbox_mask(image, mask)
        elif vis == "crop":
            image = crop_lesion(image, mask)
    if mode in _RATIO and lesion_ratio is not None:
        text = ratio_text(lesion_ratio) + "\n" + question
    return [
        {"role": "system", "content": [{"type": "text", "text":
            "You are a plant pathologist. Answer based only on visible evidence."}]},
        {"role": "user", "content": [
            {"type": "image", "image": image},
            {"type": "text", "text": text},
        ]},
    ]