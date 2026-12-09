"""Artist-traced paths and bead glyphs for A11 half-body brand artwork."""
import numpy as np
from PIL import Image, ImageDraw

SOURCE_SHA256 = "06ed0d57b148512ba155a2989b39c1f6a7ebfc2e825803467a7caea58e20fef4"

def render(image,palette,side):
    im = image.convert('RGB').resize((3200,3200), Image.Resampling.LANCZOS)
    box = (374,282,2833,2909)
    shape = (side,side)

    def path_points(commands):
        points = []
        for command in commands:
            if len(command) == 2:
                points.append(command)
            else:
                start = points[-1]
                control = [start,command[:2],command[2:4],command[4:]]
                for step in range(1,51):
                    t = step / 50
                    weights = ((1-t)**3, 3*t*(1-t)**2, 3*t*t*(1-t), t**3)
                    points.append(tuple(sum(p[axis]*w for p,w in zip(control,weights)) for axis in range(2)))
        return points

    def mask(commands):
        image = Image.new('L', im.size)
        ImageDraw.Draw(image).polygon(path_points(commands), fill=255)
        return image

    back = mask([
        (661,300),(690,284),(1810,284),
        (2330,282,2758,692,2778,1200),
        (2798,1640,2650,1990,2405,2176),
        (2440,2260,2455,2380,2418,2465),
        (399,2465), (393,2410), (661,300),
    ])
    plate = mask([
        (590,2433),(2628,2433),(2755,2433,2840,2537,2827,2655),
        (2815,2797,2734,2907,2612,2907),(577,2907),
        (455,2907,373,2823,381,2696),(396,2555,450,2433,590,2433),
    ])
    hood = mask([
        (1338,1347),(1275,1358,1164,1350,1126,1410),
        (1099,1467,1118,1480,1090,1511),(1045,1558,1022,1582,1030,1624),
        (906,1668,853,1741,840,1850),(821,2040,857,2265,970,2450),
        (2415,2450),(2467,2300,2405,2060,2346,1913),
        (2300,1750,2227,1689,2026,1617),(2044,1542,1978,1554,1978,1502),
        (1989,1437,1923,1403,1851,1391),(1695,1340)
    ])

    head = mask([
        (1207,913),(1196,734,1315,546,1499,486),
        (1740,409,1997,553,2034,790),(2048,862,2041,949,2030,1024),
        (2135,998,2161,1110,2089,1237),(2033,1298,1999,1301,1948,1275),
        (1880,1400,1783,1461,1608,1460),(1432,1462,1310,1370,1248,1225),
        (1140,1267,1051,1126,1112,1007),(1139,959,1160,968,1196,980)
    ])
    def grid(image, resample=Image.Resampling.LANCZOS):
        return np.array(image.crop(box).resize(shape, resample))

    rgb = grid(im).astype(float)
    valid = (grid(back,Image.Resampling.BOX)>112) | (grid(plate,Image.Resampling.BOX)>112)
    hood_pixels = (grid(hood,Image.Resampling.BOX)>122)
    r,g,b = rgb.transpose(2,0,1)
    maximum = rgb.max(2)
    light = rgb.mean(2)
    rows,cols=np.indices(valid.shape)
    plate_row = (box[1]+(rows+.5)*(box[3]-box[1])/shape[1]) > 2441

    out = np.full(valid.shape,'',dtype='<U3')

    def assign(region, color):
        out[region & valid] = color

    # Dark substrate and blue/violet lighting use discrete bands so large regions stay clean.
    assign(valid,'H7')
    blue = (b-r>13) & (b-g>7) & (b>33)
    neutral_blue = blue & (b<82) & (~hood_pixels | (b-r>30))
    assign(neutral_blue & ~plate_row,'C12')
    assign(neutral_blue & (b>67),'D4')
    assign(blue & (b>=82),'D4')
    assign(blue & (b>=117),'C8')
    assign(blue & (b>=175) & (g>76),'C7')
    assign(blue & (b>=193) & (g>135),'C5')
    assign(blue & (b>=213) & (g>165),'C4')
    assign(blue & (b>=220) & (g>214),'C3')
    purple = (b-r>11) & (r>g+8) & (b>112)
    assign(purple,'D22')
    assign(purple & (r>68),'D25')
    assign(purple & (r>106),'D24')
    assign(purple & (r>146),'D6')
    assign(purple & (r>188),'D9')
    # Restore the charcoal folds and keep blacks in glasses and cloth distinct.
    cloth = hood_pixels & ~plate_row & ~((b-r>23) & (b>82)) & (r-g<14)
    assign(cloth & (light<15),'H7')
    assign(cloth & (light>=15),'H6')
    assign(cloth & (light>=27),'H5')
    assign(cloth & (light>=55),'H4')
    assign(cloth & (light>=101),'H3')
    # Approximate warm source tones against a hand-picked group of opaque flesh colors.
    skin = ~plate_row & (r>b+13) & (r>45) & (r>=g+5)
    skin_codes = 'G1 G2 G3 F17 G13 G7 G8'.split()
    targets = np.array([palette[c] for c in skin_codes])
    delta = rgb[:,:,None,:]-targets[None,None,:,:]
    dist = ((delta**2)*[1.1,1.3,.65]).sum(3)
    out[skin & valid] = np.array(skin_codes)[dist.argmin(2)][skin & valid]
    assign(~plate_row & ~skin & ~blue & ~cloth & (light>34) & (maximum<125),'H6')
    # Deliberately use a single opaque white in the lettering.
    assign(plate_row & (light>150) & (abs(r-b)<36) & (r>g-6),'H2')
    assign(plate_row & (light>88) & (abs(r-b)<36) & (r>g-6) & (out!='H2'),'H5')
    assign(plate_row & (g>94) & (b>g+18) & (g>r+50),'C5')
    assign(plate_row & (g>172) & (b>g+18) & (g>r+48),'C4')
    # Fill the D backdrop evenly while keeping the blue circuitry and the face outline.
    head_pixels = grid(head,Image.Resampling.BOX)>36
    background = ~hood_pixels & ~head_pixels & ~plate_row
    assign(background & (out=='H7'),'C12')
    assign(valid & (out==''),'H7')
    # Draw pupils' near-white glints after reducing the source to the bead grid.
    def cell(x,y):
        return (int((y-box[1])*shape[1]/(box[3]-box[1])),
                int((x-box[0])*shape[0]/(box[2]-box[0])))
    def stroke(points,width,code):
        drawing = Image.new('L', im.size)
        ImageDraw.Draw(drawing).line(path_points(points),fill=255,width=width)
        assign(grid(drawing,Image.Resampling.BOX)>84,code)

    stroke([(1210,932),(1268,894,1439,892,1503,923),(1578,942,1565,1003,1549,1060),
            (1536,1123,1498,1162,1427,1161),(1363,1169,1302,1147,1281,1113),
            (1255,1074,1252,974,1236,944)],35,'H7')
    stroke([(1555,955),(1604,941,1642,948,1676,961)],38,'H7')
    stroke([(1672,968),(1697,905,1893,920,2007,954),(2029,970,2025,989,2008,1008)],33,'H7')
    stroke([(1992,958),(1965,987,1963,1077,1941,1120),(1921,1168,1884,1194,1814,1183),
            (1765,1185,1728,1164,1700,1123),(1676,1091,1655,1010,1672,968)],33,'H7')
    stroke([(1495,1210),(1541,1245,1661,1246,1723,1212)],24,'G7')
    for xy in [(1474,979),(1782,997)]:
        out[cell(*xy)] = 'H2'

    # Restore separation between the eyebrows and frame in the smaller grid.
    if side == 68:
        out[15,30:33] = 'G2'
        out[16,37:40] = 'G2'
    else:
        out[16,32:35] = 'G2'
        out[17,39:42] = 'G2'

    # Redraw circuits as connected traces behind the character.
    circuit = Image.new('1',shape)
    pen = ImageDraw.Draw(circuit)
    traces = [
        [(15,9),(24,9),(27,6),(31,6)],
        [(11,14),(19,14),(22,17),(28,17)],
        [(9,24),(16,24),(20,28),(23,28)],
        [(7,45),(13,45),(17,41),(21,41)],
        [(6,56),(12,56),(16,52)],
        [(60,10),(65,10),(68,13),(72,13)],
        [(66,20),(70,20),(74,24),(77,24)],
        [(71,29),(75,29),(79,33),(82,33)],
        [(69,42),(75,42),(78,39),(82,39)],
        [(73,50),(75,50),(78,47),(81,47)],
        [(70,61),(73,61),(76,58),(79,58)],
    ]
    traces = [[(int(x*side/86),int(y*side/93)) for x,y in trace] for trace in traces]
    for trace in traces:
        pen.line(trace,fill=1)
    behind = background & (out=='C12')
    assign(np.asarray(circuit) & behind, 'D4')
    for trace in traces:
        x,y=trace[-1]
        if behind[y,x]:
            out[y,x]='C8'

    # Use the available nine rows for the wordmark and keep a gap before the edge.
    glyphs = [
        ["......####", "#####.....", "..#..#####", "#####.#.#.",
         "..#...#.#.", "..#.#.#.#.", ".###..#.#.", "##...#..#.", ".....#..##"],
        [".#.#...#..", "..#....#..", "#####.####", ".###..#.#.",
         "#.#.##..#.", "#####..#..", "..##...#..", "...#..#.#.", "###.##...#"],
        ["####.####", ".#......#", ".#...#..#", "####.####",
         "##.#....#", ".#.#.####", ".###....#", ".......##", "......##."],
    ]
    start, top = (35,57) if side == 68 else (38,61)
    old_letters = plate_row & (cols>=start-1) & ((out=='H2') | (out=='H5'))
    out[old_letters] = 'H7'
    for col,glyph in zip([start,start+11,start+22],glyphs):
        selection = np.array([list(row) for row in glyph])=='#'
        width = len(glyph[0])
        layer = out[top:top+9,col:col+width]
        assert np.all(valid[top:top+9,col:col+width][selection])
        layer[selection] = 'H2'
    out[top:top+9,start-1] = 'H7'

    pixels = np.zeros((*shape,4),dtype=np.uint8)
    for code in np.unique(out[valid]):
        pixels[out==code] = (*palette[code],255)
    return Image.fromarray(pixels)
