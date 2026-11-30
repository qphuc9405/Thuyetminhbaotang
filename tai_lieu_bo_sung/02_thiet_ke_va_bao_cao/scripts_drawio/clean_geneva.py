"""Biến ảnh mockup trang Hiệp định thành ảnh cảnh nền (bỏ giao diện vẽ sẵn: thanh trên, danh sách trái, panel phải, thanh chủ đề)."""
import sys
import cv2
import numpy as np

src, out = sys.argv[1], sys.argv[2]
im = cv2.imread(src)
H, W = im.shape[:2]
m = np.zeros((H, W), np.uint8)
# thanh thương hiệu + breadcrumb, thanh công cụ
cv2.rectangle(m, (30, 0), (680, 82), 255, -1)
cv2.rectangle(m, (1250, 0), (1660, 62), 255, -1)
# danh sách trái
cv2.rectangle(m, (12, 120), (225, 352), 255, -1)
# thanh chủ đề dưới
cv2.rectangle(m, (95, 832), (1575, 935), 255, -1)
small = cv2.inpaint(im, m, 9, cv2.INPAINT_TELEA)

# panel phải: vùng lớn → inpaint ở độ phân giải thấp rồi làm mờ, tối nhẹ (bị panel HTML che trên desktop)
m2 = np.zeros((H, W), np.uint8)
cv2.rectangle(m2, (1178, 168), (1672, 760), 255, -1)
f = 4
lo = cv2.resize(small, (W // f, H // f), interpolation=cv2.INTER_AREA)
lom = cv2.resize(m2, (W // f, H // f), interpolation=cv2.INTER_NEAREST)
lo = cv2.inpaint(lo, lom, 15, cv2.INPAINT_TELEA)
up = cv2.resize(lo, (W, H), interpolation=cv2.INTER_CUBIC)
up = cv2.GaussianBlur(up, (0, 0), 6)
up = (up * 0.82).astype(np.uint8)
alpha = cv2.GaussianBlur(m2.astype(np.float32) / 255, (0, 0), 14)[..., None]
res = (small * (1 - alpha) + up * alpha).astype(np.uint8)
cv2.imwrite(out, res)
cv2.imwrite(out.rsplit(".", 1)[0] + ".webp", res, [cv2.IMWRITE_WEBP_QUALITY, 86])
print("ok", res.shape)
