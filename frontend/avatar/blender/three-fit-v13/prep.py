from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np,cv2,json
P=Path(__file__).parent
r=np.array(Image.open(P/'reference-three-arms-down.png').convert('RGB').resize((768,1152)))
# Coarse foreground seeds, expanded uncertainty band; floor shadow is excluded.
poly=np.array([(101,253),(116,246),(146,171),(200,110),(271,70),(342,53),(412,47),(475,70),(528,117),(568,180),(605,232),(620,258),(603,275),(604,292),(591,312),(566,329),(556,365),(539,406),(490,448),(465,464),(497,485),(497,525),(507,561),(525,607),(550,639),(559,673),(574,702),(568,731),(570,747),(576,776),(574,803),(559,823),(547,824),(554,856),(568,898),(568,937),(554,969),(550,993),(552,1049),(536,1069),(434,1068),(420,1052),(412,1037),(400,1018),(388,1010),(378,1030),(372,1051),(372,1069),(339,1080),(259,1074),(239,1059),(239,1022),(216,1008),(199,973),(184,938),(192,898),(202,861),(211,827),(208,809),(205,777),(207,749),(197,731),(198,701),(196,681),(203,653),(214,618),(225,577),(237,546),(235,518),(228,496),(237,472),(249,460),(221,453),(202,439),(187,421),(167,416),(163,396),(163,371),(150,346),(146,325),(119,315),(114,304),(115,289),(101,276)],np.int32)
m=np.zeros(r.shape[:2],np.uint8);cv2.fillPoly(m,[poly],3);inside=cv2.erode((m>0).astype(np.uint8),np.ones((19,19),np.uint8));m[inside>0]=1;expanded=cv2.dilate((m>0).astype(np.uint8),np.ones((23,23),np.uint8));m[(expanded>0)&(m==0)]=2;m[:44]=0;m[1084:]=0
cv2.grabCut(r,m,None,np.zeros((1,65),np.float64),np.zeros((1,65),np.float64),5,cv2.GC_INIT_WITH_MASK);mask=np.isin(m,[1,3]).astype(np.uint8)
c=max(cv2.findContours(mask,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE)[0],key=cv2.contourArea);check=r.copy();cv2.drawContours(check,[c],-1,(219,35,101),2);Image.fromarray(check).save(P/'mask-check.jpg');Image.fromarray(mask*255).save(P/'reference-mask.png');Image.fromarray(r).save(P/'reference-768.png')
ys,xs=np.where(mask);print('reference bounds',xs.min(),xs.max(),ys.min(),ys.max())
(P/'reference-contour.json').write_text(json.dumps({'contour':c[:,0,:].tolist(),'bounds':[int(xs.min()),int(ys.min()),int(xs.max()),int(ys.max())]}))
