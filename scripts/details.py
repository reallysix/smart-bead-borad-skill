"""Foreground selection in source coordinates and semantic corrections on the bead grid."""
import numpy as np
from PIL import Image, ImageDraw, ImageChops

def prepare_outline(image, recipe, background):
    polygon = recipe.get('outline')
    alpha = image.getchannel('A')
    if polygon:
        mask = Image.new('L',image.size)
        ImageDraw.Draw(mask).polygon([tuple(p) for p in polygon],fill=255)
        image.putalpha(ImageChops.multiply(alpha,mask))
        return image
    if background == 'keep' or alpha.getextrema()[0] < 255:
        return image
    small = image.copy()
    small.thumbnail((512,512))
    rgb = np.asarray(small)[:,:,:3].astype(int)
    corners = rgb[[0,0,-1,-1],[0,-1,0,-1]]
    color = np.median(corners,axis=0)
    if np.max(abs(corners-color))>20:
        return image
    near = np.max(abs(rgb-color),axis=2)<=24
    mask = Image.fromarray(np.where(near,128,255).astype('uint8'))
    for point in [(0,0),(mask.width-1,0),(0,mask.height-1),(mask.width-1,mask.height-1)]:
        if mask.getpixel(point)==128:
            ImageDraw.floodfill(mask,point,0)
    if mask.getextrema()[1]==255:
        image.putalpha(mask.point(lambda value: 255 if value else 0).resize(image.size,Image.Resampling.NEAREST))
    return image

def draw_details(out,recipe,palette,size,margin):
    marks=recipe.get('marks',[])
    if not marks:
        return
    if (recipe.get('size'),recipe.get('margin'))!=(size,margin):
        raise ValueError('修整坐标必须匹配当前板面尺寸和留白')
    for mark in marks:
        code=mark['code']
        if code not in palette:
            raise ValueError(f'未知色号 {code}')
        mask=Image.new('1',(size,size))
        pen=ImageDraw.Draw(mask)
        x,y=mark['at']
        if 'glyph' in mark:
            for dy,row in enumerate(mark['glyph']):
                for dx,ch in enumerate(row):
                    if ch=='#':
                        pen.point((x+dx,y+dy),fill=1)
        else:
            points=[(x,y)]+[tuple(p) for p in mark.get('through',[])]
            if len(points)==1:
                pen.point(points[0],fill=1)
            else:
                pen.line(points,fill=1,width=mark.get('width',1))
        selected=np.asarray(mask)
        if np.any(selected & (out=='')):
            raise ValueError('修整笔画越出主体，请检查坐标')
        out[selected]=code
