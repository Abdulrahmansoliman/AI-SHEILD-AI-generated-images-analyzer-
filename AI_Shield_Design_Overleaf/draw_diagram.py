from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / '.local/backend/site-packages'))
from PIL import Image, ImageDraw, ImageFont
root=Path(__file__).parent
im=Image.new('RGB',(1440,670),'white'); d=ImageDraw.Draw(im)
f=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',25)
b=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',28)
def box(rect,title,sub):
 d.rounded_rectangle(rect,12,fill='#eff6f8',outline='#17334d',width=2)
 x=(rect[0]+rect[2])/2; y=(rect[1]+rect[3])/2
 d.text((x,y-18),title,font=b,anchor='mm',fill='#17334d')
 d.text((x,y+22),sub,font=f,anchor='mm',fill='#17334d')
def arrow(points):
 d.line(points,fill='#087f8c',width=3)
 x,y=points[-1]; d.polygon([(x,y),(x-8,y-12),(x+8,y-12)],fill='#087f8c')
box((330,15,1110,100),'Browser: upload and results','Frontend proposed')
box((330,150,1110,235),'Python / FastAPI','Works locally; public host unresolved')
arrow([(720,100),(720,150)])
names=[('Fine-tuned CF','Primary detector'),('Adapted full pipeline','Next integration'),('ExifTool + C2PA','Recorded provenance'),('Context + references','Later phase')]
for i,(a,b1) in enumerate(names):
 x=20+i*355
 box((x,310,x+335,410),a,b1)
 arrow([(720,235),(720,270),(x+167,270),(x+167,310)])
 arrow([(x+167,410),(x+167,460),(720,460),(720,505)])
box((180,505,1260,605),'One report: separate scores and evidence','Flag disagreement; no automatic averaging')
d.text((720,645),'CF and provenance work locally; dual detection and context are planned.',font=f,anchor='mm',fill='#17334d')
im.save(root/'architecture.png')
