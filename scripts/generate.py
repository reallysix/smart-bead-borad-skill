"""Generate a square MARD pattern from prepared artwork on macOS."""
import argparse
import json
from pathlib import Path
from collections import Counter
from PIL import Image, ImageOps, ImageDraw, ImageFont
import numpy as np
from render_pdf import write_pdf

parser = argparse.ArgumentParser()
parser.add_argument('source', type=Path)
parser.add_argument('--size', required=True, type=int, choices=[78, 104])
parser.add_argument('--output', required=True, type=Path)
parser.add_argument('--margin', type=int, default=3, help='每边预留的空格数，默认 3')
args = parser.parse_args()
n = args.size
palette = {k: tuple(bytes.fromhex(v)) for k,v in json.loads(
    (Path(__file__).resolve().parents[1]/'assets/mard221.json').read_text()).items() if k!='H1'}
art = ImageOps.exif_transpose(Image.open(args.source)).convert('RGBA')
bounds = art.getchannel('A').getbbox()
if bounds is None:
    parser.error('图片全透明')
art = art.crop(bounds)
margin = args.margin
if not 0 <= margin < n // 2:
    parser.error(f'每边留白须为 0 到 {n//2-1} 之间的整数')
inner = n - 2 * margin
ratio = inner/max(art.size)
art = art.resize(tuple(max(1,round(v*ratio)) for v in art.size), Image.Resampling.LANCZOS)
canvas = Image.new('RGBA',(n,n))
canvas.paste(art,((n-art.width)//2,(n-art.height)//2))
data = np.array(canvas)
occupied = data[:,:,3]>=128
if not occupied.any():
    parser.error('缩小后图案消失，请加粗主体')
samples = data[occupied,:3].astype(float)
codes = np.array(list(palette))
colors = np.array(list(palette.values()))
distance = (((samples[:,None,:]-colors)**2)*[.30,.59,.11]).sum(axis=2)
closest = distance.argmin(axis=1)
used = [idx for idx,count in Counter(closest).most_common(24)]
indices = np.array(used)[distance[:,used].argmin(axis=1)]
out = np.full((n,n),'',dtype='<U3')
out[occupied] = codes[indices]
pixels = np.zeros((n,n,4),dtype='uint8')
pixels[occupied,:3] = colors[indices]
pixels[occupied,3] = 255
pixel = Image.fromarray(pixels)
assert occupied[margin:n-margin, margin:n-margin].sum() == occupied.sum()
dest = args.output
dest.mkdir(parents=True,exist_ok=True)
prefix = dest / f'{args.source.stem}-{n}x{n}-每边留{margin}格'
pixel.save(str(prefix)+'-智能板像素原图.png')
preview = pixel.resize((n*12,n*12),Image.Resampling.NEAREST)
preview.save(str(prefix)+'-预览.png')
cell = 36
chart = Image.new('RGB',(n*cell+1,n*cell+1),'white')
pen = ImageDraw.Draw(chart)
font = ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',17)
for r,c in zip(*np.nonzero(occupied)):
    code = out[r,c]
    color = palette[code]
    x,y = c*cell,r*cell
    pen.rectangle((x,y,x+cell-1,y+cell-1),fill=color)
    ink = 'black' if np.dot(color,[.2126,.7152,.0722])>=138 else 'white'
    pen.text((x+18,y+18),code,fill=ink,font=font,anchor='mm')
for i in range(0,n*cell+1,cell):
    pen.line((i,0,i,n*cell),fill='#8895A3')
    pen.line((0,i,n*cell,i),fill='#8895A3')
chart.save(str(prefix)+'-色号识别图.png')
write_pdf(out,palette,preview,str(prefix)+'-分区图纸.pdf',margin)
print(f'{n} × {n}，{len(np.unique(out[occupied]))} 色，{occupied.sum()} 颗')
