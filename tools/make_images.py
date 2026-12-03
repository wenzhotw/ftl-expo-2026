#!/usr/bin/env python3
"""把一張海報 PDF 轉成展覽頁要用的兩張 JPG。

  img/f/<ID>.jpg  1500 px 寬：燈箱與放大閱讀用
  img/t/<ID>.jpg   480 px 寬：卡片與旋轉展台用

用法：
  python3 tools/make_images.py 海報.pdf P36
  python3 tools/make_images.py 海報_A1印刷.pdf P14 --bleed-mm 3

印刷版 PDF 常在四邊各多 3 mm 出血（A1 會是 600 x 847 mm，而不是 594 x 841 mm），
請加 --bleed-mm 3 先裁掉，圖的長寬比才會和其他海報一樣是 1:1.414。

需要：poppler-utils（pdfinfo、pdftoppm）與 Pillow（pip install pillow）。
"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
FULL_W, THUMB_W = 1500, 480
A_RATIO = 2 ** 0.5  # A 系列紙張的長寬比
A_SIZES = {'A0': (841, 1189), 'A1': (594, 841), 'A2': (420, 594), 'A3': (297, 420), 'A4': (210, 297)}  # mm


def page_size_mm(pdf: Path) -> tuple[float, float]:
    out = subprocess.run(['pdfinfo', '-f', '1', '-l', '1', str(pdf)], capture_output=True, text=True, check=True).stdout
    m = re.search(r'Page\s+1 size:\s+([\d.]+) x ([\d.]+) pts', out) or re.search(r'Page size:\s+([\d.]+) x ([\d.]+) pts', out)
    if not m:
        sys.exit('讀不到 PDF 的頁面尺寸：\n' + out)
    return float(m.group(1)) / 72 * 25.4, float(m.group(2)) / 72 * 25.4


def main() -> None:
    ap = argparse.ArgumentParser(description='把海報 PDF 轉成 img/f 與 img/t 兩種尺寸的 JPG')
    ap.add_argument('pdf', type=Path, help='海報 PDF（只取第 1 頁）')
    ap.add_argument('id', help='海報編號，例如 P36，要和 index.html 裡 D 陣列的第一欄一致')
    ap.add_argument('--bleed-mm', type=float, default=0, help='印刷出血寬度（mm），常見是 3；會先裁掉再縮圖')
    ap.add_argument('--out', type=Path, default=ROOT / 'img', help='輸出資料夾，預設是專案的 img/')
    a = ap.parse_args()
    if not re.fullmatch(r'P\d{2,3}', a.id):
        sys.exit('編號要像 P07、P36 這樣')

    w_mm, h_mm = page_size_mm(a.pdf)
    if not a.bleed_mm:
        for name, (sw, sh) in A_SIZES.items():
            for b in (2, 3, 5):
                if abs(w_mm - sw - 2 * b) < 1 and abs(h_mm - sh - 2 * b) < 1:
                    print(f'注意：這份 PDF 是 {name} 加上四邊各 {b} mm 出血（{w_mm:.0f} x {h_mm:.0f} mm），'
                          f'建議加 --bleed-mm {b} 重跑。', file=sys.stderr)
    trim_w_mm = w_mm - 2 * a.bleed_mm
    # 先渲染到裁切後約 3000 px 寬，再縮成 1500 px，小字比較銳利
    dpi = max(72, round(3000 / (trim_w_mm / 25.4)))
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp) / 'page'
        subprocess.run(['pdftoppm', '-f', '1', '-l', '1', '-r', str(dpi), '-png', '-singlefile', str(a.pdf), str(base)], check=True)
        im = Image.open(f'{base}.png').convert('RGB')

    if a.bleed_mm:
        bx, by = round(im.width / w_mm * a.bleed_mm), round(im.height / h_mm * a.bleed_mm)
        im = im.crop((bx, by, im.width - bx, im.height - by))
    ratio = im.height / im.width
    if abs(ratio - A_RATIO) > 0.006:
        print(f'注意：長寬比是 {ratio:.3f}，不是 A 系列的 1.414。如果是印刷版，請加 --bleed-mm 3；'
              '不然卡片會裁到海報的邊。', file=sys.stderr)

    (a.out / 'f').mkdir(parents=True, exist_ok=True)
    (a.out / 't').mkdir(parents=True, exist_ok=True)
    full = im.resize((FULL_W, round(FULL_W * ratio)), Image.LANCZOS)
    full.save(a.out / 'f' / f'{a.id}.jpg', 'JPEG', quality=82, optimize=True)
    thumb = full.resize((THUMB_W, round(THUMB_W * ratio)), Image.LANCZOS)
    thumb.save(a.out / 't' / f'{a.id}.jpg', 'JPEG', quality=80, optimize=True, progressive=True)
    print(f'{a.id}：img/f {full.width}x{full.height}，img/t {thumb.width}x{thumb.height}（以 {dpi} dpi 渲染）')


if __name__ == '__main__':
    main()
