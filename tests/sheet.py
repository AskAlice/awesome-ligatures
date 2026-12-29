"""Contact sheet of the shared skeletons (design proof)."""
import sys; sys.path.insert(0,'src')
from common import *
from fontTools.pens.svgPathPen import SVGPathPen
G=skeletons(); x=60;y=0;o=''
for c,(w,s) in G.items():
    p=SVGPathPen(None); stroke_path(s,62).draw(p)
    if x+w>5600: x=60;y+=1050
    o+=f'<path transform="translate({x+65},{y+750}) scale(1,-1)" d="{p.getCommands()}"/>'; x+=w+190
open('dist/_sk.html','w').write(f'<body style="margin:0"><svg width="1400" viewBox="0 0 5800 {y+1100}">{o}</svg>')
