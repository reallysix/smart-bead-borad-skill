"""Portable MARD bead-grid interchange. The checksum covers geometry, swatches and codes."""
import hashlib
import json
from pathlib import Path
import numpy as np

def digest(data):
    encoded = json.dumps(data, sort_keys=True, ensure_ascii=False, separators=(',', ':'))
    return hashlib.sha256(encoded.encode('utf-8')).hexdigest()

def save(path, grid, palette, margin):
    swatches = {code: bytes(palette[code]).hex() for code in sorted(set(grid.ravel())-{''})}
    data = dict(format='mard-grid-v1', size=len(grid), margin=margin,
                colors=swatches, rows=grid.tolist())
    data['sha256'] = digest(data)
    Path(path).write_text(json.dumps(data, ensure_ascii=False,separators=(',', ':')),encoding='utf-8')

def load(path):
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    checksum = data.pop('sha256')
    if digest(data)!=checksum or data['format']!='mard-grid-v1':
        raise ValueError('色号定稿校验失败')
    n, margin = data['size'],data['margin']
    if n not in (78,104) or type(margin)!=int or not 0<=margin<n//2:
        raise ValueError('定稿尺寸或留白无效')
    grid = np.asarray(data['rows'])
    if grid.shape!=(n,n) or set(grid.ravel())-{''}!=set(data['colors']):
        raise ValueError('色号表与网格不匹配')
    palette = {c:tuple(bytes.fromhex(v)) for c,v in data['colors'].items()}
    if not 1<=len(palette)<=24 or any(len(v)!=3 for v in palette.values()):
        raise ValueError('色卡格式无效')
    return grid,palette,margin
