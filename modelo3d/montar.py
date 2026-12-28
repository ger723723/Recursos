import json,os,subprocess,sys
from PIL import Image,ImageDraw,ImageFont
B=os.environ.get('TRABAJO','.')+'/'; W,H=1280,720; SS=2
lab={int(k):v for k,v in json.load(open(B+'vid/labels.json')).items()}
for v in lab.values(): v['L']=[l for l in v['L'] if l[0]!='Escalera' or v['t']<6]   # arriba la tapa el placard: el rótulo caía sobre él
F=lambda w,s: ImageFont.truetype(f'{B}archivo{w}.ttf',s*SS)
f1,f2,f3=F(500,17),F(700,30),F(500,18)
def pill(d,cx,cy,t,al):
    w=d.textlength(t,font=f1); x,y=cx*SS,cy*SS
    d.line((x,y-34*SS,x,y),fill=(255,255,255,int(230*al)),width=2*SS); d.ellipse((x-4*SS,y-4*SS,x+4*SS,y+4*SS),fill=(255,255,255,int(255*al)))
    d.rounded_rectangle((x-w/2-11*SS,y-62*SS,x+w/2+11*SS,y-33*SS),6*SS,fill=(20,28,36,int(225*al))); d.text((x,y-47.5*SS),t,font=f1,fill=(255,255,255,int(255*al)),anchor='mm')
# (escena, desde, hasta, titulo, sub)
T=[('armado',.2,2.0,'Lo que hay hoy','la cocina y el patio'),('armado',2.9,5.7,'Planta baja','living comedor, toilette y escalera'),('armado',6.9,9.8,'Planta alta','dos dormitorios, un baño y el deck'),('armado',10.9,12.8,'Terminado','81,7 m² nuevos entre las dos plantas'),
('paseo',.3,3.6,'Entrada',''),('paseo',5,9.2,'Living comedor','25,4 m²'),('paseo',10.4,13.6,'La escalera nace acá','tres escalones y un descanso en la esquina'),('paseo',13.9,16.6,'Tramo recto','sube contra la medianera'),('paseo',18.8,22.4,'Llega al pasillo','baño y dormitorio 2 a la derecha, principal a la izquierda'),('paseo',23.9,26.2,'Deck','sobre el techo de la cocina'),
('principal',.2,3.8,'Dormitorio principal','13,9 m²'),('dormi2',.2,3.8,'Dormitorio 2','8,4 m²'),('bano',.2,2.8,'Baño','3,00 × 2,00'),('cocina',.2,2.8,'Cocina, desde el living','vano nuevo de 2,40'),('cocina2',.2,2.8,'Cocina, desde el patio','la que ya tenés, con el pasaplatos cerrado'),('patio',.2,2.8,'Patio','las lajas que ya están, mesa y cantero')]
fade=lambda t,a,b: max(0,min(1,(t-a)/.3,(b-t)/.3))
def spans():   # rótulos: ventana en que aparece cada uno, para el fundido
    s={}
    for k,v in lab.items():
        for t,_,_ in v['L']: s.setdefault((t,'x' if t!='Escalera' else v['t']<6),[]).append(v['t'])
    return {k:(min(v),max(v)) for k,v in s.items()}
SP=spans()
def frame(k):
    v=lab[k]; im=Image.open(f'{B}vid/{k:05d}.png').convert('RGB').resize((W,H),Image.LANCZOS)
    o=Image.new('RGBA',(W*SS,H*SS)); d=ImageDraw.Draw(o)
    for t,x,y in v['L']:
        a,b=SP[(t,'x' if t!='Escalera' else v['t']<6)]; pill(d,x*W,y*H,t,fade(v['t'],a-.02,b+.05))
    for e,a,b,t,s in T:
        if e==v['esc'] and a<=v['t']<=b:
            al=fade(v['t'],a,b); w=max(d.textlength(t,font=f2),d.textlength(s,font=f3)); h=(78 if s else 52)
            d.rounded_rectangle((36*SS,(H-36-h)*SS,72*SS+w,(H-36)*SS),8*SS,fill=(20,28,36,int(215*al)))
            d.text((54*SS,(H-36-h+26)*SS),t,font=f2,fill=(255,255,255,int(255*al)),anchor='lm')
            if s: d.text((54*SS,(H-36-20)*SS),s,font=f3,fill=(205,214,222,int(255*al)),anchor='lm')
    o=o.resize((W,H),Image.LANCZOS); im.paste(o,(0,0),o); return im
if __name__=='__main__':
    if len(sys.argv)>2: frame(int(sys.argv[2])).save(sys.argv[1]); sys.exit()
    p=subprocess.Popen(['ffmpeg','-y','-loglevel','error','-f','image2pipe','-c:v','mjpeg','-framerate','20','-i','-','-c:v','libx264','-crf','19','-preset','slow','-pix_fmt','yuv420p','-movflags','+faststart',sys.argv[1]],stdin=subprocess.PIPE)
    ks=sorted(lab); prev=None
    for i,k in enumerate(ks):
        im=frame(k); v=lab[k]
        if i and lab[ks[i-1]]['esc']!=v['esc']: prev=frame(ks[i-1]); n=0
        if prev is not None:
            n+=1; im=Image.blend(prev,im,n/8)
            if n==8: prev=None
        im.save(p.stdin,'JPEG',quality=96,subsampling=0)
    im0=im
    for n in range(24): Image.blend(im0,Image.new('RGB',(W,H)),n/23).save(p.stdin,'JPEG',quality=95)
    p.stdin.close(); sys.exit(p.wait())
