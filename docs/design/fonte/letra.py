# instancia.py archivo.woff2 saida.ttf wdth wght : uma Archivo fixa, só com as letras do português
import sys
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from fontTools import subset
entra, sai, wdth, wght, nome = sys.argv[1:6]
f = TTFont(entra)
f = instantiateVariableFont(f, {"wdth": float(wdth), "wght": float(wght)})
op = subset.Options(); op.layout_features = ["kern", "mark", "mkmk", "ccmp"]; op.name_IDs = [0, 1, 2, 4, 6, 13, 14]; op.hinting = False
s = subset.Subsetter(op)
s.populate(unicodes=[*range(0x20, 0x7F), *range(0xA0, 0x180), *range(0x2010, 0x2027), 0x20AC, 0x2116, 0x2122])
s.subset(f)
for r in f["name"].names:
    if r.nameID in (1, 4, 6): r.string = nome
    if r.nameID == 2: r.string = "Regular"
f.flavor = None
f.save(sai)
print(sai, len(f.getGlyphOrder()))
