import sys, time, numpy as np, cv2
from core import *
import scenes as sc
def frame(env, t):
    cv=np.zeros((H,W,3),np.uint8)
    setcam(1.0)
    hero,riv=sc.race_actors(t)
    env(cv,t,hero,riv,kick(t))
    return post(cv, 0.9, t)
def sheet(env, times, name, cols=3):
    t0=time.time(); ims=[]
    for t in times:
        ims.append(cv2.resize(frame(env,t),(640,360),interpolation=cv2.INTER_AREA))
    print('per frame',(time.time()-t0)/len(times))
    rows=(len(ims)+cols-1)//cols
    s=np.zeros((360*rows,640*cols,3),np.uint8)
    for i,im in enumerate(ims): s[(i//cols)*360:(i//cols+1)*360,(i%cols)*640:(i%cols+1)*640]=im
    cv2.imwrite(name,s)
if __name__=='__main__':
    which=sys.argv[1]
    if which=='e1': sheet(sc.env_e1,[T(60)+0.3,T(62),T(66),T(72),T(76),T(79)],'sheet_e1.png')
    if which=='e2': sheet(sc.env_e2,[T(78.5),T(81),T(84),T(88),T(91),T(94)],'sheet_e2.png')
    if which=='e3': sheet(sc.env_e3,[T(97),T(100),T(103),T(106),T(108),T(110)],'sheet_e3.png')
    if which=='e4': sheet(sc.env_e4,[T(112),T(115),T(118),T(120),T(122),T(122.8)],'sheet_e4.png')
    if which=='e5': sheet(sc.env_e5,[T(123.5),T(125),T(128),T(131),T(133),T(135)],'sheet_e5.png')
    if which=='e6': sheet(sc.env_e6,[T(137),T(140),T(143),T(146),T(148),T(149.5)],'sheet_e6.png')
    if which=='e7': sheet(sc.env_e7,[T(151),T(154),T(157),T(159.5),T(161),T(162.2)],'sheet_e7.png')
