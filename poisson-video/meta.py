import cv2,glob,json,os
for p in sorted(glob.glob('clips/*')):
 if not p.endswith(('.avi','.webm','.mp4')):continue
 cap=cv2.VideoCapture(p)
 w,h,n,f=[cap.get(k) for k in (3,4,7,5)]
 if f<=0:continue
 four=int(cap.get(6)).to_bytes(4,'little').decode('ascii','replace')
 print(os.path.basename(p),int(w),int(h),round(n/f,3),int(w*h*3*max(4,int(n/f*2))),four)
 cap.release()
