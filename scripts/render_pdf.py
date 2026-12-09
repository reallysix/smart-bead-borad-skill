from collections import Counter, deque
from PIL import Image
import numpy as np
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import ImageReader
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen.canvas import Canvas

def write_pdf(out,palette,preview,path,margin):
    rows,cols = out.shape
    counts = Counter(out[out!=''])
    pdfmetrics.registerFont(TTFont('Chinese', '/System/Library/Fonts/Supplemental/Arial Unicode.ttf'))
    for name,file in [('Latin','Arial.ttf'),('Latin-Bold','Arial Bold.ttf')]:
        pdfmetrics.registerFont(TTFont(name, '/System/Library/Fonts/Supplemental/'+file))
    pdf = Canvas(path,pagesize=A4, pageCompression=1,initialFontName='Latin')
    pdf.setTitle('智能板 | MARD 221 拼豆图纸')
    page_width,page_height = A4
    ink = colors.HexColor('#121C29')
    muted = colors.HexColor('#4B5A6B')
    blue = colors.HexColor('#174096')
    rule = colors.HexColor('#CFD9E5')
    paper = colors.HexColor('#F4F7FA')
    source_url = 'https://www.bitbead.app/zh/colors/mard'

    def label(x,y,text,size=10,col=ink,font='Chinese',align='left'):
        pdf.setFillColor(col)
        pdf.setFont(font,size)
        if align=='center':
            pdf.drawCentredString(x,y,text)
        elif align=='right':
            pdf.drawRightString(x,y,text)
        else:
            pdf.drawString(x,y,text)

    def line(x,y,right,end,col=rule,width=.6):
        pdf.setStrokeColor(col)
        pdf.setLineWidth(width)
        pdf.line(x,y,right,end)

    def rect(x,y,w,h,fill,stroke=None):
        pdf.setFillColor(fill)
        if stroke:
            pdf.setStrokeColor(stroke)
            pdf.setLineWidth(.7)
        pdf.rect(x,y,w,h,fill=1,stroke=bool(stroke))

    def footer(page):
        line(35,46,page_width-35,46)
        label(35,30,'智能板  /  MARD 221',9,muted)
        label(page_width-35,30,f'{page} / 5',9,muted,'Latin','right')

    def bead_color(code):
        return colors.Color(*(v/255 for v in palette[code]))

    def map_pages(x,y,size,active=None):
        for i,letter in enumerate('ABCD'):
            dx,dy = i%2,(1-i//2)
            this_x,this_y = x+dx*size,y+dy*size
            fill = blue if letter==active else paper
            rect(this_x,this_y,size,size,fill,rule)
            label(this_x+size/2,this_y+size/2-3,letter,9,colors.white if letter==active else ink,'Latin-Bold','center')

    label(35,792,'智能板  /  拼豆图纸',27)
    label(35,767,f'{cols} × {rows} 板     四边至少留 {margin} 格     {sum(counts.values()):,} 颗     MARD 221 / {len(counts)} 色',12,blue)
    label(35,748,'图案居中，每格一颗豆。',9,muted)
    line(35,735,page_width-35,735)

    art_x,art_y,art_w,art_h = 82,279,431,431
    rect(35,268,page_width-70,455,paper)
    pdf.drawImage(ImageReader(preview),art_x,art_y,art_w,art_h,mask='auto')
    map_pages(516,284,18)

    label(35,247,'用豆清单',14)
    label(page_width-35,247,'表内为图纸净用量',9,muted,align='right')
    ordered = sorted(counts, key=lambda code: (code[0],int(code[1:])))
    for i,code in enumerate(ordered):
        x = 35+(i//7)*133
        y = 223-(i%7)*17
        rect(x,y-3,15,11,bead_color(code),rule)
        label(x+22,y-1,code,9,ink,'Latin-Bold')
        label(x+105,y-1,f'{counts[code]:,} 颗',9,muted,align='right')

    line(35,104,page_width-35,104)
    label(35,88,'第 2–5 页依 A、B、C、D 分区摆豆。空白格都不放豆。',9)
    label(35,71,'色号参考 比特拼豆 MARD 221 色卡。色块为屏幕近似色，备豆时请核对实物色卡。',8,muted)
    pdf.linkURL(source_url,(35,67,205,81),relative=0)
    footer(1)
    pdf.showPage()

    half = cols//2
    panels = [(letter,where,x,y,x+half,y+half) for letter,where,x,y in
              [('A','左上',0,0),('B','右上',half,0),('C','左下',0,half),('D','右下',half,half)]]
    coverage = np.zeros(out.shape,dtype=int)
    size = 503 / half
    for page,(letter,where,x0,y0,x1,y1) in enumerate(panels,2):
        label(35,791,f'{letter} 区  /  {where}',25)
        local_count = int(np.count_nonzero(out[y0:y1,x0:x1]!=''))
        label(35,765,f'第 {x0+1}–{x1} 列   ·   第 {y0+1}–{y1} 行   ·   {local_count:,} 颗',11,blue)
        label(35,745,'按格内色号摆豆，空白格留空。图纸为放大示意。',9,muted)
        map_pages(512,752,23,letter)
        line(35,732,page_width-35,732)

        grid_width = (x1-x0)*size
        grid_height = (y1-y0)*size
        left,top = (page_width-grid_width)/2, 700
        right,bottom = left+grid_width,top-grid_height
        for r in range(y0,y1):
            for c in range(x0,x1):
                coverage[r,c] += 1
                code = out[r,c]
                if not code:
                    continue
                x = left+(c-x0)*size
                y = top-(r-y0+1)*size
                shade = bead_color(code)
                rect(x,y,size+.03,size+.03,shade)

        for c in range(x0,x1+1):
            x = left+(c-x0)*size
            emph = c in (x0,x1) or c%5==0
            line(x,bottom,x,top,colors.HexColor('#8191A3') if emph else rule,.56 if emph else .22)
        for r in range(y0,y1+1):
            y = top-(r-y0)*size
            emph = r in (y0,y1) or r%5==0
            line(left,y,right,y,colors.HexColor('#8191A3') if emph else rule,.56 if emph else .22)

        for c in range(x0,x1):
            x = left+(c-x0+.5)*size
            for y in (top+5,bottom-9):
                label(x,y,str(c+1),5.9,ink,'Latin-Bold' if (c+1)%5==0 else 'Latin','center')
        for r in range(y0,y1):
            y = top-(r-y0+.5)*size-2
            for x,align in [(left-4,'right'),(right+4,'left')]:
                label(x,y,str(r+1),6.3,ink,'Latin-Bold' if (r+1)%5==0 else 'Latin',align)

        for r in range(y0,y1):
            for c in range(x0,x1):
                code = out[r,c]
                if not code:
                    continue
                luminance = sum(weight*channel for weight, channel in zip((.2126,.7152,.0722),palette[code]))
                text_color = ink if luminance>=138 else colors.white
                assert pdfmetrics.stringWidth(code,'Latin-Bold',min(5.65,size*0.48))<size
                x = left+(c-x0+.5)*size
                y = top-(r-y0+.5)*size-1.95
                label(x,y,code,min(5.65,size*0.48),text_color,'Latin-Bold','center')

        footer(page)
        pdf.showPage()
    assert np.all(coverage==1), 'Missing or duplicate chart cells'
    pdf.save()
