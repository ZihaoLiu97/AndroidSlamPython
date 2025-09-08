import cv2
import numpy as np
import glob
import os

# ========== 参数设置 ==========
# 圆点标定板参数（对称圆阵）
pattern_size = (10, 14)  # 圆点阵的列数x行数，根据你的标定板修改
circle_spacing = 30.0   # 圆心间距（单位：mm，根据你的标定板实际大小）

# 是否是对称圆阵 (Symmetric) 或 非对称圆阵 (Asymmetric)
flags = cv2.CALIB_CB_SYMMETRIC_GRID  # 或 cv2.CALIB_CB_ASYMMETRIC_GRID

# 图像文件夹
img_folder = "./out"
images = glob.glob(os.path.join(img_folder, "*.jpg"))

# ========== 收集角点 ==========
obj_points = []  # 3D 点 (世界坐标系)
img_points = []  # 2D 点 (像素坐标)

# 构建世界坐标 (z=0 的平面)
objp = np.zeros((np.prod(pattern_size), 3), np.float32)
objp[:, :2] = np.indices(pattern_size).T.reshape(-1, 2) * circle_spacing

for fname in images:
    img = cv2.imread(fname)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)

    # 查找圆形标定板
    ret, centers = cv2.findCirclesGrid(gray, pattern_size, flags=flags)

    if ret:
        img_points.append(centers.astype(np.float32))  # (N,1,2)
        obj_points.append(objp.reshape(-1, 1, 3).astype(np.float32))  # (N,1,3)

        # 可视化
        cv2.drawChessboardCorners(img, pattern_size, centers, ret)
        cv2.imshow("Corners", img)
        cv2.waitKey(100)

cv2.destroyAllWindows()

# 标定
if len(obj_points) > 0:
    h, w = gray.shape[:2]

    # 输出矩阵
    K = np.zeros((3, 3))       # 内参
    xi = np.zeros((1, 1))      # 鱼眼参数 ξ
    D = np.zeros((1, 4))       # 畸变参数
    rvecs, tvecs = [], []

    # Omnidirectional 标定
    subpixel_criteria = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 50, 0.0001)
    rms, K, xi, D, rvecs, tvecs, _ = cv2.omnidir.calibrate(obj_points, img_points, gray.shape[::-1], None,
                                                           None, None, flags=cv2.omnidir.CALIB_FIX_SKEW,
                                                           criteria=subpixel_criteria)

    print("RMS 误差:", rms)
    print("内参 K:\n", K)
    print("畸变 D:\n", D)
    print("xi (镜头模型参数):\n", xi)

    # ========== 去畸变 ==========
    for fname in images:
        img = cv2.imread(fname)

        # 生成去畸变映射
        R = np.eye(3, dtype=np.float32)  # 单位矩阵，不做旋转

        map1, map2 = cv2.omnidir.initUndistortRectifyMap(
            K, D, xi,
            R,  # rectification rotation
            K,  # new camera matrix
            (w, h),  # 输出图像大小
            cv2.CV_32FC1,  # map 类型
            cv2.omnidir.RECTIFY_PERSPECTIVE  # 展开模式
        )

        undistorted = cv2.remap(img, map1, map2, interpolation=cv2.INTER_LINEAR)

        cv2.imshow("undistorted", undistorted)
        cv2.waitKey(500)

    cv2.destroyAllWindows()

else:
    print("没有检测到标定点！")