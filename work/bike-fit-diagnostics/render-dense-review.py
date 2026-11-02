"""Render raw recorded MediaPipe points for visual review, without inference."""
import json
from pathlib import Path
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parent / "user-video" / "dense"
records=json.loads((ROOT / "candidate-poses.json").read_text())
panels=[]
for frame_id in ["dense_0194", "dense_0196"]:
    record=next(r for r in records if r["frameId"]==frame_id)
    image=cv2.imread(record["imagePath"])
    # Crop only for review; point pixels still originate in full1080x1920.
    x0,y0,x1,y1=250,800,800,1550
    row=[]
    for side in [None,"left","right"]:
        panel=image.copy()
        if side:
            points={n:(round(record["landmarks"][f"{side}_{n}"]["x"]*1080),
                       round(record["landmarks"][f"{side}_{n}"]["y"]*1920))
                    for n in ["hip","knee","ankle"]}
            color=(25,150,25) if side=="left" else (40,40,220)
            cv2.line(panel,points["hip"],points["knee"],color,4,cv2.LINE_AA)
            cv2.line(panel,points["knee"],points["ankle"],color,4,cv2.LINE_AA)
            for name,point in points.items():
                cv2.circle(panel,point,7,(255,255,255),-1,cv2.LINE_AA)
                cv2.circle(panel,point,7,color,2,cv2.LINE_AA)
                cv2.putText(panel,name,(point[0]+10,point[1]),cv2.FONT_HERSHEY_SIMPLEX,0.7,color,2,cv2.LINE_AA)
        cropped=panel[y0:y1,x0:x1].copy()
        header=np.full((60,x1-x0,3),248,np.uint8)
        label=f"{frame_id} {record['timestampSeconds']:.3f}s {side or 'original'}"
        cv2.putText(header,label,(10,25),cv2.FONT_HERSHEY_SIMPLEX,0.6,(20,20,20),1,cv2.LINE_AA)
        if side:
            label=f"knee={record['anglesBySide'][side]['kneeAngleBottom']:.3f}deg"
            cv2.putText(header,label,(10,49),cv2.FONT_HERSHEY_SIMPLEX,0.6,(20,20,20),1,cv2.LINE_AA)
        row.append(np.vstack([header,cropped]))
    panels.append(np.hstack(row))
cv2.imwrite(str(ROOT / "neighbor-joint-review.jpg"),np.vstack(panels))
