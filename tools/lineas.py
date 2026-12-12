import cv2,numpy as np,json,sys,os,glob
root=sys.argv[1];out={}
def mejor(vals,ws,n,lo,hi):
    # agrupa posiciones (0..1) en cubetas de 2% y devuelve la de más longitud total, evitando bordes
    if not vals:return None,0
    h=np.zeros(51)
    for v,w in zip(vals,ws):
        if lo<=v<=hi:h[int(round(v*50))]+=w
    h=np.convolve(h,[.5,1,.5],'same');i=int(h.argmax());return i/50,float(h[i])
for f in sorted(glob.glob(os.path.join(root,'media/18-archivo/t/*.jpg'))):
    im=cv2.imread(f);H,W=im.shape[:2];g=cv2.cvtColor(im,cv2.COLOR_BGR2GRAY);g=cv2.GaussianBlur(g,(5,5),0)
    e=cv2.Canny(g,40,120);L=cv2.HoughLinesP(e,1,np.pi/360,60,minLineLength=int(min(W,H)*.22),maxLineGap=8)
    hy,hw,vx,vw=[],[],[],[]
    if L is not None:
        for x1,y1,x2,y2 in L.reshape(-1,4):
            dx,dy=x2-x1,y2-y1;ln=(dx*dx+dy*dy)**.5;a=abs(np.degrees(np.arctan2(dy,dx)))%180
            if a<7 or a>173:hy.append((y1+y2)/2/H);hw.append(ln/W)
            elif 84<a<96:vx.append((x1+x2)/2/W);vw.append(ln/H)
    y,cy=mejor(hy,hw,H,.12,.88);x,cx=mejor(vx,vw,W,.08,.92)
    if y is None or cy<.35:
        # sin líneas claras: frontera de luz más marcada (cielo/suelo)
        p=np.abs(np.diff(cv2.resize(g,(1,H),interpolation=cv2.INTER_AREA)[:,0].astype(float)));p=np.convolve(p,np.ones(5)/5,'same')
        a,b=int(H*.15),int(H*.85);i=a+int(p[a:b].argmax());y2,c2=i/H,float(p[i]/(p.mean()+1e-6))/8
        if y is None or c2>cy:y,cy=round(y2,3),min(c2,1)
    rel='media/18-archivo/'+os.path.basename(f)
    sm=cv2.resize(im,(48,int(48*H/W)),interpolation=cv2.INTER_AREA);lab=cv2.cvtColor(sm,cv2.COLOR_BGR2LAB).reshape(-1,3).astype(np.float32)
    _,lb,cen=cv2.kmeans(lab,4,None,(cv2.TERM_CRITERIA_EPS+cv2.TERM_CRITERIA_MAX_ITER,20,1),3,cv2.KMEANS_PP_CENTERS)
    cnt=np.bincount(lb.ravel(),minlength=4);cro=np.hypot(cen[:,1]-128,cen[:,2]-128);sc=cnt*(1+cro/25);k=int(sc.argmax())
    col=[int(round(cen[k][0]*100/255)),int(round(cen[k][1]-128)),int(round(cen[k][2]-128))];Lm=int(round(lab[:,0].mean()*100/255))
    out[rel]=[round(W/H,3),round(y,3),round(min(cy,2),2),round(x,3) if x is not None else .5,round(min(cx,2),2)]+col+[Lm]
open(os.path.join(root,'lineas.js'),'w').write('/* líneas de composición de cada foto del archivo: [proporción, horizonte y, fuerza, vertical x, fuerza, color dominante L a b, luz media] — se genera con tools/lineas.py */\nwindow.LINEAS='+json.dumps(out,separators=(',',':'))+';\n')
cs=[v for v in out.values()];print(len(out),'horiz fuertes',sum(v[2]>=.6 for v in cs),'vert fuertes',sum(v[4]>=.6 for v in cs))
