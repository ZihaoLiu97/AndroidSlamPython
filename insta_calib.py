import os
from datetime import datetime
import cv2

# 读取H.264视频文件
cap = cv2.VideoCapture("/home/liu/project/AndroidSlamPython/VID_20250901_224321_00_020.insv")   # 也可以是 .mp4
out_dir = "out"
os.makedirs(out_dir, exist_ok=True)
index = 0
while cap.isOpened():
    ret, frame = cap.read()
    if not ret:
        break

    index += 1
    if index % 10 != 0:
        continue


    h, w = frame.shape[:2]
    right_half = frame[:, w // 2:]

    cv2.imshow("H264 Video", frame)

    if cv2.waitKey(1) & 0xFF == ord(" "):
        save_path = os.path.join(out_dir, datetime.now().strftime("%Y-%m-%d %H:%M:%S") + '.jpg')
        print(save_path)
        cv2.imwrite(save_path, right_half)

cap.release()
cv2.destroyAllWindows()