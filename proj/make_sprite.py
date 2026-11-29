import cv2, numpy as np
im=cv2.imread('../assets/flying_character.png')
H,W=im.shape[:2]
b,g,r=[im[:,:,i].astype(int) for i in range(3)]
cyan=(b>130)&(g>105)&(r<115)&(b-r>70)
yellow=(r>190)&(g>110)&(b<175)&(r-b>70)
orange=(r>225)&(g>120)&(b<130)
reg=np.zeros((H,W),bool); reg[300:1320,110:1015]=True
eye=np.zeros((H,W),bool); eye[430:620,430:700]=True
noz=np.zeros((H,W),bool); noz[1040:1260,115:400]=True
body=((cyan&reg)|(orange&noz))
d=cv2.dilate(body.astype(np.uint8),cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(17,17)))
n,lab,stats,_=cv2.connectedComponentsWithStats(d)
big=1+np.argmax(stats[1:,cv2.CC_STAT_AREA])
body=body&(lab==big)
eyes0=(yellow&eye).astype(np.uint8)
n2,lab2,st2,_=cv2.connectedComponentsWithStats(eyes0)
eyes=np.zeros((H,W),bool)
for i in range(1,n2):
    if st2[i,cv2.CC_STAT_AREA]>=150: eyes|=(lab2==i)
print('eye comps',[tuple(st2[i]) for i in range(1,n2) if st2[i,cv2.CC_STAT_AREA]>=150])
lines=body|eyes
closed=cv2.morphologyEx(body.astype(np.uint8)*255,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(15,15)))
ff=closed.copy(); m=np.zeros((H+2,W+2),np.uint8)
cv2.floodFill(ff,m,(0,0),255)
sil=cv2.bitwise_or(closed,cv2.bitwise_not(ff))
# board hull
ys,xs=np.where(body&(np.arange(H)[:,None]>850))
pts=np.stack([xs,ys],1).astype(np.int32)
hull=cv2.convexHull(pts)
hm=np.zeros((H,W),np.uint8); cv2.fillPoly(hm,[hull],255)
sil=cv2.bitwise_or(sil,hm)
sil=cv2.erode(sil,np.ones((3,3),np.uint8))
navy=np.array([62,26,12],np.float32)
alpha=cv2.GaussianBlur(sil,(0,0),1.0).astype(np.float32)/255
lm=cv2.GaussianBlur(cv2.dilate(lines.astype(np.uint8),np.ones((3,3),np.uint8))*255,(0,0),0.8).astype(np.float32)/255
rgb=im.astype(np.float32)*lm[:,:,None]+navy*(1-lm[:,:,None])
a=np.maximum(alpha,lm)
ys,xs=np.where(a>0.04); x0,x1,y0,y1=xs.min()-3,xs.max()+3,ys.min()-3,ys.max()+3
out=np.dstack([rgb,a*255])[y0:y1,x0:x1].astype(np.uint8)
cv2.imwrite('hero.png',out)
print('bbox',x0,y0,x1,y1,out.shape)
bg=np.zeros((out.shape[0],out.shape[1],3),np.uint8); bg[:]=(120,30,120)
aa=out[:,:,3:4].astype(float)/255
cv2.imwrite('hero_prev.png',cv2.resize((out[:,:,:3]*aa+bg*(1-aa)).astype(np.uint8),None,fx=0.7,fy=0.7))
