"""Estrae controlli testuali e crea provini delle pagine già renderizzate."""
import json
import argparse
import re
from pathlib import Path
from PIL import Image, ImageDraw
from pypdf import PdfReader

root=Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser()
parser.add_argument('--out', type=Path, default=root/'tmp'/'pdfs')
args = parser.parse_args()
out=args.out.resolve()
out.mkdir(parents=True,exist_ok=True)
reader=PdfReader(root/'Tesi'/'main.pdf')
pages=[]
for i,page in enumerate(reader.pages,1):
    text=page.extract_text()
    pages.append({'page':i,'chars':len(text),'tables':bool(re.search(r'Tabella\s+\w+\.\d+:',text)),
                  'figure':bool(re.search(r'Figura\s+\w+\.\d+:',text)),'unknown':'??' in text})
(out/'qa_pagine.json').write_text(json.dumps(pages,indent=2),encoding='utf-8')
images=sorted(out.glob('tesi-*.png'))
for start in range(0,len(images),12):
    sheet=Image.new('RGB',(1200,1760),'#d0d0d0')
    draw=ImageDraw.Draw(sheet)
    for j,path in enumerate(images[start:start+12]):
        im=Image.open(path).convert('RGB')
        im.thumbnail((380,540))
        x=(j%3)*400+(400-im.width)//2
        y=(j//3)*440+22
        # 3 columns, 4 rows: use portrait thumbnail within each cell.
        im.thumbnail((290,405))
        x=(j%3)*400+(400-im.width)//2
        sheet.paste(im,(x,y))
        draw.text(((j%3)*400+15,(j//3)*440+5),f'Pagina PDF {start+j+1}',fill='black')
    sheet.save(out/f'provino-{start//12+1:02d}.png')
print(json.dumps({'pages':len(pages),'unknown':[p['page'] for p in pages if p['unknown']],'table_pages':[p['page'] for p in pages if p['tables']],'figure_pages':[p['page'] for p in pages if p['figure']]},indent=2))
