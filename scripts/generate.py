"""Generate a square MARD pattern from original or prepared artwork."""
import hashlib
from details import prepare_outline, draw_details
from dean_artwork import SOURCE_SHA256, render
import argparse
import json
from pathlib import Path
from collections import Counter
from PIL import Image, ImageOps, ImageDraw, ImageFont
import numpy as np
from render_pdf import write_pdf
from fonts import bold
import color_lock

parser = argparse.ArgumentParser()
parser.add_argument('source', type=Path)
parser.add_argument('--size', type=int, choices=[78, 104])
parser.add_argument('--output', required=True, type=Path)
parser.add_argument('--margin', type=int, help='每边预留的空格数，默认 3')
parser.add_argument('--details', type=Path, help='作品轮廓、保留色与逐格修整 JSON')
parser.add_argument('--background', choices=['auto','keep'])
args = parser.parse_args()
locked = args.source.name.endswith('.beads.json')
if locked:
    if args.details or args.background or args.size is not None or args.margin is not None:
        parser.error('定稿自带尺寸、留白与颜色，直接指定文件和 --output 即可')
    out,palette,margin = color_lock.load(args.source)
    n = len(out)
else:
    if args.size is None:
        parser.error('原图需要指定 --size 78 或 104')
    if args.margin is None:
        args.margin = 3
    if args.background is None:
        args.background = 'auto'
    recipe = json.loads(args.details.read_text()) if args.details else {}

    n = args.size
    palette = {k: tuple(bytes.fromhex(v)) for k,v in json.loads(
        (Path(__file__).resolve().parents[1]/'assets/mard221.json').read_text()).items() if k!='H1'}
    art = ImageOps.exif_transpose(Image.open(args.source)).convert('RGBA')
    margin = args.margin
    if not 0 <= margin < n // 2:
        parser.error(f'每边留白须为 0 到 {n//2-1} 之间的整数')
    inner = n - 2 * margin
    known_art = not recipe and args.background == 'auto' and hashlib.sha256(args.source.read_bytes()).hexdigest() == SOURCE_SHA256
    if known_art:
        art = render(art,palette,68 if inner==68 else 72)
    else:
        art = prepare_outline(art,recipe,args.background)
    bounds = art.getchannel('A').getbbox()
    if bounds is None:
        parser.error('图片全透明')
    art = art.crop(bounds)
    ratio = inner/max(art.size)
    art = art.resize(tuple(max(1,round(v*ratio)) for v in art.size), Image.Resampling.NEAREST if known_art else Image.Resampling.LANCZOS)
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
    protected = list(recipe.get('protect', []))
    for code in ('H2','H7'):
        if np.any(np.all(samples == palette[code],axis=1)):
            protected.append(code)
    protected += [mark['code'] for mark in recipe.get('marks',[])]
    reserved = [list(palette).index(code) for code in dict.fromkeys(protected)]
    if len(reserved)>24:
        parser.error('保留色超过 24 色')
    used = (reserved+[idx for idx in used if idx not in reserved])[:24]
    indices = np.array(used)[distance[:,used].argmin(axis=1)]
    out = np.full((n,n),'',dtype='<U3')
    out[occupied] = codes[indices]
    draw_details(out, recipe, palette, n, margin)
occupied = out!=''
pixels = np.zeros((n,n,4),dtype='uint8')
for code in np.unique(out[occupied]):
    pixels[out==code,:3] = palette[code]
pixels[occupied,3] = 255
pixel = Image.fromarray(pixels)
assert occupied[margin:n-margin, margin:n-margin].sum() == occupied.sum()
dest = args.output
dest.mkdir(parents=True,exist_ok=True)
prefix = (dest / args.source.name[:-len('.beads.json')] if locked else
          dest / f'{args.source.stem}-{n}x{n}-每边留{margin}格')
color_lock.save(str(prefix)+'.beads.json',out,palette,margin)
pixel.save(str(prefix)+'-智能板像素原图.png')
preview = pixel.resize((n*12,n*12),Image.Resampling.NEAREST)
preview.save(str(prefix)+'-预览.png')
cell = 36
chart = Image.new('RGB',(n*cell+1,n*cell+1),'white')
pen = ImageDraw.Draw(chart)
font = ImageFont.truetype(str(bold),17)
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
