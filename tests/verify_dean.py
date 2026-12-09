"""Run with the original A11 4K PNG as the sole argument."""
import hashlib
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from PIL import Image

expected = {3: 'cdaa4a124ade441b38d3e8ab17eaaba1701c252a343e8cdc317f9377162072cf', 5: '2f4ea505ffb5d0feb9a04d3c65cd37bb7c599fe3f515d959804383638f0c1643'}
generator = Path(__file__).resolve().parents[1]/'scripts/generate.py'
with TemporaryDirectory() as directory:
    for margin, digest in expected.items():
        subprocess.run([sys.executable,str(generator),sys.argv[1],'--size','78',
                        '--margin',str(margin),'--output',directory],check=True)
        file = next(Path(directory).glob(f'*留{margin}格-智能板像素原图.png'))
        image = Image.open(file).convert('RGBA')
        assert image.size == (78,78)
        assert hashlib.sha256(image.tobytes()).hexdigest() == digest
