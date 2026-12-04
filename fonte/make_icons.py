"""Gera os ícones do app: pasta azul-marinho com linhas ouro sobre fundo ouro."""
from PIL import Image, ImageDraw
import sys
out = sys.argv[1]
HI=(246,185,59); BRAND=(10,27,77)
def make(size, maskable=False, rounded=True, fundo=True, escala=None):
    S=1024; im=Image.new('RGBA',(S,S),(0,0,0,0)); d=ImageDraw.Draw(im)
    if not fundo: pass
    elif maskable or not rounded: d.rectangle([0,0,S,S],fill=HI)
    else: d.rounded_rectangle([0,0,S-1,S-1],radius=int(S*0.24),fill=HI)
    k = (escala or (0.62 if maskable else 0.80)) * S / 34.0   # mesmo desenho do selo do app (grade 34x34)
    o = S/2 - 17*k
    P=lambda x,y:(o+x*k,o+y*k)
    # aba e corpo da pasta
    d.rounded_rectangle([*P(7.5,9.4),*P(15.5,14)],radius=1.8*k,fill=BRAND)
    d.polygon([P(13.4,9.4),P(16,11.6),P(13.4,13)],fill=BRAND)
    d.rounded_rectangle([*P(7.5,11.6),*P(26.5,24.6)],radius=1.8*k,fill=BRAND)
    d.rounded_rectangle([*P(11,15.4),*P(23,17.6)],radius=1.1*k,fill=HI)
    d.rounded_rectangle([*P(11,19.4),*P(18.5,21.6)],radius=1.1*k,fill=HI)
    return im.resize((size,size),Image.LANCZOS)
make(192).save(out+'/icon-192.png'); make(512).save(out+'/icon-512.png')
make(512,maskable=True).save(out+'/icon-maskable-512.png')
make(180,rounded=False).convert('RGB').save(out+'/apple-touch-icon.png')
make(32).save(out+'/favicon-32.png')
# ícones dos apps de Android (Kotlin) e iPhone (Swift), quando as pastas existem
import os
raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
res = os.path.join(raiz, 'android', 'app', 'src', 'main', 'res')
if os.path.isdir(res):
    for nome, px in [('mdpi', 48), ('hdpi', 72), ('xhdpi', 96), ('xxhdpi', 144), ('xxxhdpi', 192)]:
        pasta = os.path.join(res, 'mipmap-' + nome); os.makedirs(pasta, exist_ok=True)
        make(px).save(os.path.join(pasta, 'ic_launcher.png'))                                      # Android 7
        make(px * 108 // 48, fundo=False, escala=0.52).save(os.path.join(pasta, 'ic_launcher_foreground.png'))  # Android 8+
ios = os.path.join(raiz, 'ios', 'Terminologia', 'Assets.xcassets', 'AppIcon.appiconset')
if os.path.isdir(ios):
    make(1024, rounded=False).convert('RGB').save(os.path.join(ios, 'icone-1024.png'))
print('ícones ok')
