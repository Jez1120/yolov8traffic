# 云边端协同智慧交通视觉感知系统 (WisdomTrans)

基于云边端协同架构的智慧交通视觉感知系统，实现车牌识别、车辆跟踪、拥堵检测、违停检测、道路异常检测等功能。

## 技术方案

| 模块 | 技术方案 |
|------|---------|
| 车牌识别 | YOLOv8（检测）+ PaddleOCR（识别） |
| 车辆跟踪 | YOLOv8（检测）+ ByteTrack（跟踪） |
| 拥堵热力图 | 网格计数法 + 网格聚合热力图 |
| 道路异常检测 | YOLOv8（目标检测）+ MOG2（背景建模）融合，检测路面异物并标注位置与受影响车道 |

## 系统架构

```
[摄像头/手机] --RTMP推流--> [ZLMediaKit流媒体服务器] --RTSP--> [后端AI推理]
                                    |                              |
                                    |--HTTP-fMP4--> [前端FLV播放]   |--WebSocket-->
                                                                    (AI检测结果)
```

- **端（终端设备）**：摄像头/手机通过WebRTC推流到ZLMediaKit
- **边（边缘计算）**：后端服务从ZLMediaKit拉取RTSP流，本地执行YOLOv8推理
- **云（云端管理）**：MySQL数据库存储数据，统一告警管理、数据统计分析、模型版本管理

## 项目结构

```
demo/
├── backend/                  # 后端项目（FastAPI）
│   ├── app/
│   │   ├── api/              # API路由（10个模块）
│   │   │   ├── auth.py       #   认证（登录/登出/用户信息）
│   │   │   ├── devices.py    #   设备管理（CRUD）
│   │   │   ├── plates.py     #   车牌识别（记录查询/统计）
│   │   │   ├── alerts.py     #   告警管理（查询/确认/统计）
│   │   │   ├── configs.py    #   系统配置与监控
│   │   │   ├── streams.py    #   视频流控制（启动/停止）
│   │   │   ├── websocket.py  #   WebSocket视频传输
│   │   │   ├── whitelist.py  #   白名单管理
│   │   │   ├── statistics.py #   数据统计
│   │   │   └── models.py     #   AI模型管理
│   │   ├── core/             # 核心模块
│   │   │   ├── config.py     #   应用配置（pydantic-settings）
│   │   │   ├── database.py   #   数据库连接（SQLAlchemy）
│   │   │   ├── auth_utils.py #   JWT认证工具
│   │   │   └── db_persistence.py # 检测结果持久化
│   │   ├── models/           # 数据库模型（13张表）
│   │   ├── schemas/          # Pydantic数据模型
│   │   └── services/         # 业务服务层
│   │       ├── model_service.py  # AI模型服务（核心）
│   │       └── video_service.py  # 视频流处理服务
│   ├── models/               # AI模型文件目录（.pt文件）
│   ├── requirements.txt      # Python依赖
│   └── .env                  # 环境变量配置
├── frontend/                 # 前端项目（Vue3）
│   ├── src/
│   │   ├── api/              # API接口层
│   │   ├── components/       # 公共组件
│   │   │   ├── FlvPlayer.vue #   fMP4/FLV低延迟播放器
│   │   │   └── VideoStream.vue #  视频流统一组件（FLV+WS双模式）
│   │   ├── views/            # 页面视图
│   │   │   ├── Login.vue     #   登录页
│   │   │   ├── Layout.vue    #   主布局
│   │   │   ├── Devices.vue   #   设备管理
│   │   │   ├── Alerts.vue    #   告警管理
│   │   │   ├── Whitelist.vue #   白名单管理
│   │   │   ├── Statistics.vue #  数据统计
│   │   │   ├── System.vue    #   系统管理（配置/模型/状态）
│   │   │   └── monitor/      #   监控中心
│   │   │       ├── GateMonitor.vue      # 闸机监控（车牌识别）
│   │   │       ├── CongestionMonitor.vue # 拥堵热力图
│   │   │       ├── ParkingMonitor.vue    # 禁停区域监控
│   │   │       └── RoadMonitor.vue      # 道路监控（异常检测）
│   │   ├── router/           # 路由配置+JWT守卫
│   │   └── stores/           # Pinia状态管理
│   ├── package.json
│   └── vite.config.js        # Vite配置（代理）
├── scripts/
│   ├── init_database.sql     # 数据库初始化脚本（13张表+初始数据）
│   └── README.md             # 数据库初始化说明
└── docs/                     # 文档目录
```

## 快速开始

### 前置条件

- Python 3.8+
- Node.js 16+
- MySQL 5.7+
- ZLMediaKit 流媒体服务器（已部署）
- NVIDIA GPU（推荐，CPU也可运行但较慢）

### 1. 数据库初始化

```bash
mysql -u root -p
source scripts/init_database.sql
```

初始化后默认管理员账号：`admin` / `admin123`

### 2. AI模型文件

将训练好的模型文件放入 `backend/models/` 目录：

| 文件名 | 用途 | 最低训练标准 |
|--------|------|-------------|
| `plate_detection.pt` | YOLOv8车牌检测 | 1类(license_plate), mAP@0.5 >= 95% |
| `vehicle_detection.pt` | YOLOv8车辆检测 | car/truck/bus类, mAP@0.5 >= 90% |
| `anomaly_detection.pt` | YOLOv8异常检测 | 至少2种异常类, mAP@0.5 >= 70% |

**快速方案**：`vehicle_detection.pt` 可直接使用 YOLOv8 官方预训练权重：

```bash
cd backend/models
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt'); import shutil; shutil.copy('yolov8n.pt', 'vehicle_detection.pt')"
```

### 3. 后端启动

```bash
cd backend

# 创建并激活虚拟环境
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量（修改 .env 中的数据库连接等信息）

# 启动服务
python -m app.main
```

后端服务：http://localhost:8000  
API文档：http://localhost:8000/docs

### 4. 前端启动

```bash
cd frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

前端服务：http://localhost:5173

## AI模型训练指南

### 车牌检测模型 (plate_detection.pt)

- **框架**：YOLOv8
- **数据集**：CCPD 或自建车牌数据集，建议 >= 10000张
- **标注格式**：YOLO格式，1类 (license_plate)
- **训练参数**：epochs 100-300, batch_size 16-32, imgsz 640
- **精度目标**：mAP@0.5 >= 95%, mAP@0.5:0.95 >= 80%
- **数据增强**：Mosaic, MixUp, 随机旋转, 亮度/对比度调整
- **难点覆盖**：模糊车牌、倾斜车牌、夜间车牌、部分遮挡

### 车辆检测模型 (vehicle_detection.pt)

- **框架**：YOLOv8
- **数据集**：COCO车辆类别或自建交通场景数据集
- **类别**：car, truck, bus, motorcycle（COCO 2,5,7类）
- **精度目标**：mAP@0.5 >= 90%
- **最简方案**：直接使用 YOLOv8 官方预训练 `yolov8n.pt`

### 异常检测模型 (anomaly_detection.pt)

- **框架**：YOLOv8
- **定位**：检测路面上本不应存在的异常物体，发现后即时告警并标注位置与受影响车道
- **数据集**：自建道路异常场景数据集，建议 >= 5000张
- **类别标签**（需与代码中 `ANOMALY_LABELS` 一致）：
  - `pedestrian` - 行人闯入
  - `non_vehicle` - 非机动车闯入
  - `obstacle` - 路面障碍物
  - `animal` - 动物闯入
  - `debris` - 散落物
  - `stalled_vehicle` - 故障/停滞车辆
  - `fallen_object` - 掉落物品
  - `unknown_object` - 不明物体
- **COCO兼容**：代码已内置COCO类别映射（person→行人闯入, bicycle/motorcycle→非机动车闯入, bird/cat/dog/horse→动物闯入），使用官方预训练 `yolov8n.pt` 即可基本运行
- **精度目标**：常见类 mAP@0.5 >= 85%, 罕见类 >= 70%
- **最低要求**：至少支持2-3种异常类型即可用于演示

## 环境配置

### 后端配置 (.env)

```ini
# 数据库
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_password
DB_NAME=wisdom_transport

# ZLMediaKit流媒体服务器
ZLMEDIA_HOST=your_zlmedia_host
ZLMEDIA_HTTP_PORT=8080
ZLMEDIA_RTSP_PORT=554

# AI模型
MODEL_DEVICE=cuda          # cuda 或 cpu
MODEL_CONFIDENCE_THRESHOLD=0.5
MODEL_IOU_THRESHOLD=0.45

# 模型路径
PLATE_MODEL_PATH=models/plate_detection.pt
VEHICLE_MODEL_PATH=models/vehicle_detection.pt
ANOMALY_MODEL_PATH=models/anomaly_detection.pt

# 拥堵检测
CONGESTION_GRID_ROWS=4
CONGESTION_GRID_COLS=4
CONGESTION_MAX_VEHICLES_PER_ZONE=10

# 告警
PARKING_THRESHOLD_SECONDS=30
MUTE_WINDOW_SECONDS=30
```

### 前端配置 (.env)

```ini
VITE_ZLMEDIA_HOST=your_zlmedia_host
VITE_ZLMEDIA_HTTP_PORT=8080
VITE_DEFAULT_GATE_DEVICE=camera_001
VITE_DEFAULT_ROAD_DEVICE=camera_002
VITE_DEFAULT_PARKING_DEVICE=camera_003
VITE_DEFAULT_ANOMALY_DEVICE=camera_004
```

## 依赖说明

### 核心依赖（必须安装）

| 包名 | 用途 |
|------|------|
| fastapi | Web框架 |
| uvicorn | ASGI服务器 |
| sqlalchemy | ORM |
| pymysql | MySQL驱动 |
| opencv-python | 视频处理 |
| ultralytics | YOLOv8模型框架 |
| paddleocr | 车牌OCR识别 |
| paddlepaddle | PaddleOCR运行时（GPU版用 paddlepaddle-gpu） |
| bytetracker | ByteTrack车辆跟踪 |
| scipy | 热力图高斯模糊 |

### 优雅降级

| 依赖缺失 | 回退行为 |
|----------|---------|
| paddleocr 未安装 | 车牌识别仅检测位置，无法输出车牌号文本 |
| bytetracker 未安装 | 回退到 YOLOv8 内置 BoT-SORT 跟踪 |
| scipy 未安装 | 热力图高斯模糊回退到 OpenCV GaussianBlur |

**最简启动**：仅安装 `ultralytics` + 放入 `vehicle_detection.pt`，即可运行车辆检测+跟踪+拥堵热力图。

## 数据库设计

共13张表：

| 表名 | 说明 |
|------|------|
| system_users | 系统用户 |
| edge_devices | 边缘设备 |
| plate_records | 车牌识别记录 |
| whitelist_vehicles | 白名单车辆 |
| congestion_stats | 拥堵统计 |
| congestion_stats_hourly | 拥堵小时聚合 |
| parking_events | 违停事件 |
| anomaly_events | 异常事件 |
| alerts | 统一告警 |
| system_monitors | 系统监控日志 |
| operation_audits | 操作审计日志 |
| system_configs | 系统配置 |
| model_versions | 模型版本 |

## API概览

| 模块 | 路径前缀 | 主要接口 |
|------|---------|---------|
| 认证 | /api/auth | POST /login, GET /info |
| 设备 | /api/devices | GET /, POST /, PUT /{id}, DELETE /{id} |
| 车牌 | /api/plates | GET /records, GET /today-stats |
| 告警 | /api/alerts | GET /, PUT /{id}/confirm, GET /stats |
| 配置 | /api/configs | GET /, PUT /, GET /system/status |
| 流控制 | /api/streams | POST /{id}/start, POST /{id}/stop |
| 白名单 | /api/whitelist | GET /, POST /, PUT /{id}, DELETE /{id} |
| 统计 | /api/statistics | GET /overview, GET /plate/trend, GET /alert/trend |
| 模型 | /api/models | GET /list, POST /{type}/activate, POST /{type}/deactivate |
| WebSocket | /ws | /ws/video/{id}, /ws/detection/{id}, /ws/status |

## 技术栈

### 后端
- FastAPI + Uvicorn
- SQLAlchemy + PyMySQL
- OpenCV + Ultralytics (YOLOv8)
- PaddleOCR
- ByteTrack
- ZLMediaKit (流媒体)
- Loguru (日志)

### 前端
- Vue 3 + Vue Router + Pinia
- Element Plus
- ECharts
- flv.js / hls.js
- Axios
