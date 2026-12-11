"""Tone-map renderer output: exposure, filmic curve, soft bloom, vignette -> PNG.
python3 post.py in.raw out.png [exposure] [--noisy]"""
import sys, numpy as np, cv2
src = sys.argv[1] + (".noisy" if "--noisy" in sys.argv else "")
raw = np.fromfile(src, np.float32)
w, h = raw[:2].view(np.int32)
img = raw[2:].reshape(h, w, 3)
# firefly suppression: clamp isolated outliers to the local median
lum = img @ np.array([.2126, .7152, .0722], np.float32)
med = cv2.medianBlur(lum.astype(np.float32), 5)
ratio = np.where(lum > 2.2 * med + .03, (2.2 * med + .03) / np.maximum(lum, 1e-6), 1.0)
img = img * ratio[..., None]
exp = float(sys.argv[3]) if len(sys.argv) > 3 and not sys.argv[3].startswith("--") else 1.0
x = img * exp
# soft bloom from highlights (quarter size)
hi = np.maximum(x - 1.2, 0)
small = cv2.resize(hi, (w // 4, h // 4), interpolation=cv2.INTER_AREA)
bl = cv2.GaussianBlur(small, (0, 0), 6) * .5 + cv2.GaussianBlur(small, (0, 0), 18) * .5
x = x + cv2.resize(bl, (w, h)) * .08
# filmic (ACES fitted, Narkowicz) with slight desaturation of highlights
a, b, c, d, e = 2.51, .03, 2.43, .59, .14
y = np.clip((x * (a * x + b)) / (x * (c * x + d) + e), 0, 1)
# vignette
yy, xx = np.mgrid[0:h, 0:w]
r = np.hypot((xx - w / 2) / (w / 2), (yy - h / 2) / (h / 2))
y *= (1 - .16 * np.clip(r - .35, 0, None) ** 1.6)[..., None]
y = np.power(np.clip(y, 0, 1), 1 / 2.2)
out = (y * 255 + .5).astype(np.uint8)[..., ::-1]
cv2.imwrite(sys.argv[2], out)
print(sys.argv[2], w, h, "mean", round(float(y.mean()), 3))
