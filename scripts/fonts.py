from pathlib import Path
import os
import reportlab
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.cidfonts import UnicodeCIDFont
from reportlab.pdfbase.ttfonts import TTFont

system = Path('/System/Library/Fonts/Supplemental')
bundled = Path(reportlab.__file__).parent / 'fonts'
bold = system / 'Arial Bold.ttf' if (system / 'Arial Bold.ttf').exists() else bundled / 'VeraBd.ttf'

def register_fonts():
    regular = system / 'Arial.ttf' if (system / 'Arial.ttf').exists() else bundled / 'Vera.ttf'
    pdfmetrics.registerFont(TTFont('Latin', str(regular)))
    pdfmetrics.registerFont(TTFont('Latin-Bold', str(bold)))
    chinese = Path(os.environ.get('BEAD_CJK_FONT', system / 'Arial Unicode.ttf'))
    if chinese.is_file():
        pdfmetrics.registerFont(TTFont('Chinese', str(chinese)))
        return 'Chinese'
    pdfmetrics.registerFont(UnicodeCIDFont('STSong-Light'))
    return 'STSong-Light'
