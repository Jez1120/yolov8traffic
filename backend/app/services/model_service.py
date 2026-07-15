"""
AI模型服务层 v2.0
按照需求文档技术方案实现:
1. 车牌识别: YOLOv8(检测) + PaddleOCR(识别)
2. 拥堵热力图: 网格计数法 + 网格聚合热力图
3. 车辆跟踪: ByteTrack算法
4. 道路异常检测: YOLOv8目标检测 + MOG2背景建模融合

接入步骤:
1. 将训练好的 .pt 模型文件放到 backend/models/ 目录
2. 在 .env 中配置模型路径
3. 系统启动时自动加载模型
4. 视频流处理时自动调用模型推理
"""
import re
import time
import cv2
import numpy as np
import torch
from typing import List, Dict, Optional, Any, Tuple
from loguru import logger
from pathlib import Path
from datetime import datetime

from app.core.config import settings
from app.core import db_persistence


class DetectionResult:
    """单个检测结果"""
    def __init__(
        self,
        label: str,
        confidence: float,
        bbox: List[int],  # [x, y, w, h]
        class_id: int = -1,
        track_id: Optional[int] = None,
        plate_number: Optional[str] = None,
    ):
        self.label = label
        self.confidence = confidence
        self.bbox = bbox  # [x, y, w, h]
        self.class_id = class_id
        self.track_id = track_id
        self.plate_number = plate_number

    def to_dict(self) -> dict:
        result = {
            "label": self.label,
            "confidence": round(self.confidence, 4),
            "bbox": self.bbox,
            "class_id": self.class_id,
        }
        if self.track_id is not None:
            result["track_id"] = self.track_id
        if self.plate_number:
            result["plate_number"] = self.plate_number
        return result


# ==================== YOLOv8 模型封装 ====================

class YOLOModel:
    """YOLOv8模型封装
    
    支持ultralytics库加载.pt模型
    支持检测(det)、跟踪(track)两种推理模式
    """
    
    def __init__(self, model_path: str, model_type: str = "plate", device: str = "cpu"):
        self.model_path = model_path
        self.model_type = model_type  # plate / vehicle / anomaly
        self.device = device
        self.model = None
        self.loaded = False
        self.class_names = {}
        
    def load(self) -> bool:
        """加载模型"""
        try:
            from ultralytics import YOLO
            path = Path(self.model_path)
            
            if not path.exists():
                logger.warning(f"模型文件不存在: {self.model_path}，跳过加载")
                return False
            
            logger.info(f"加载模型: {self.model_path} (设备: {self.device})")
            self.model = YOLO(str(path))
            self.model.to(self.device)
            
            # 获取类别名称
            self.class_names = self.model.names
            self.loaded = True
            logger.info(f"模型加载成功: {self.model_type}, 类别数: {len(self.class_names)}")
            return True
            
        except ImportError:
            logger.error("ultralytics库未安装，请执行: pip install ultralytics")
            return False
        except Exception as e:
            logger.error(f"模型加载失败: {e}")
            return False
    
    def predict(self, frame: np.ndarray, conf: float = None, iou: float = None) -> List[DetectionResult]:
        """执行检测推理"""
        if not self.loaded or self.model is None:
            return []
        
        try:
            conf_threshold = conf or settings.MODEL_CONFIDENCE_THRESHOLD
            iou_threshold = iou or settings.MODEL_IOU_THRESHOLD
            
            results = self.model.predict(
                frame,
                conf=conf_threshold,
                iou=iou_threshold,
                verbose=False,
                device=self.device
            )
            
            return self._parse_results(results)
            
        except Exception as e:
            logger.error(f"模型推理失败: {e}")
            return []
    
    def _parse_results(self, results, with_track: bool = False) -> List[DetectionResult]:
        detections = []
        for result in results:
            boxes = result.boxes
            if boxes is None or len(boxes) == 0:
                continue
            xyxy_all = boxes.xyxy.cpu().numpy()
            cls_all = boxes.cls.cpu().numpy()
            conf_all = boxes.conf.cpu().numpy()
            track_ids = boxes.id.cpu().numpy() if (with_track and boxes.id is not None) else None
            for i in range(len(boxes)):
                x1, y1, x2, y2 = xyxy_all[i]
                bbox = [int(x1), int(y1), int(x2 - x1), int(y2 - y1)]
                class_id = int(cls_all[i])
                confidence = float(conf_all[i])
                label = self.class_names.get(class_id, f"class_{class_id}")
                track_id = int(track_ids[i]) if track_ids is not None else None
                detections.append(DetectionResult(
                    label=label, confidence=confidence, bbox=bbox,
                    class_id=class_id, track_id=track_id
                ))
        return detections
    
    def unload(self):
        """卸载模型释放显存"""
        if self.model is not None:
            del self.model
            self.model = None
        self.loaded = False
        logger.info(f"模型已卸载: {self.model_type}")


# ==================== 车牌识别: YOLOv8 + PaddleOCR ====================

class PlateRecognizer:
    """车牌识别器 - YOLOv8检测 + PaddleOCR识别
    
    流程:
    1. YOLOv8检测车牌位置
    2. 裁剪车牌区域
    3. PaddleOCR识别车牌号
    4. 后处理校验与纠错
    """
    
    # 标准车牌正则: 省份简称 + 字母 + 5位字母数字
    PLATE_PATTERN = re.compile(
        r'^[京津沪渝冀豫云辽黑湘皖鲁新苏浙赣鄂桂甘晋蒙陕吉闽贵粤川青藏琼宁]'
        r'[A-Z]'
        r'[A-Z0-9]{4,5}[A-Z0-9挂学警港澳]$'
    )
    
    # 常见OCR混淆字符纠错映射（第3位及之后适用）
    CHAR_CORRECT_MAP = {
        'O': '0', 'I': '1', 'Z': '2', 'S': '5',
        'B': '8', 'G': '6', 'q': '9',
    }
    
    def __init__(self):
        self.ocr = None
        self._ocr_initialized = False
    
    def _init_ocr(self):
        if self._ocr_initialized:
            return self.ocr is not None
        
        try:
            from paddleocr import PaddleOCR
            init_kwargs = {
                "use_angle_cls": True,
                "lang": "ch",
                "use_gpu": settings.MODEL_DEVICE == "cuda",
            }
            try:
                self.ocr = PaddleOCR(**init_kwargs)
            except TypeError:
                init_kwargs["show_log"] = False
                self.ocr = PaddleOCR(**init_kwargs)
            self._ocr_initialized = True
            logger.info("PaddleOCR初始化成功")
            return True
        except ImportError:
            logger.warning("PaddleOCR未安装，车牌识别将仅使用YOLOv8检测。请执行: pip install paddleocr")
            self._ocr_initialized = True
            return False
        except Exception as e:
            logger.error(f"PaddleOCR初始化失败: {e}")
            self._ocr_initialized = True
            return False
    
    def recognize_plate(self, frame: np.ndarray, plate_detections: List[DetectionResult]) -> List[DetectionResult]:
        if not self._init_ocr() or self.ocr is None:
            for det in plate_detections:
                if det.label.lower() in {"plate", "license_plate", "plate_number", "license", "licence"}:
                    det.plate_number = det.label
            return plate_detections
        
        for det in plate_detections:
            if det.label.lower() not in {"plate", "license_plate", "plate_number", "license", "licence"}:
                continue
            
            x, y, w, h = det.bbox
            x = max(0, x)
            y = max(0, y)
            h_frame, w_frame = frame.shape[:2]
            x2 = min(x + w, w_frame)
            y2 = min(y + h, h_frame)
            
            if x2 - x < 10 or y2 - y < 10:
                continue
            
            plate_img = frame[y:y2, x:x2]
            
            # PaddleOCR识别
            try:
                ocr_result = self.ocr.ocr(plate_img, cls=True)
                if ocr_result and ocr_result[0]:
                    text = ocr_result[0][0][1][0]
                    confidence = ocr_result[0][0][1][1]
                    # 后处理纠错
                    text = self._correct_plate(text)
                    if self._validate_plate(text):
                        det.plate_number = text
                        det.confidence = confidence
            except Exception as e:
                logger.debug(f"OCR识别失败: {e}")
        
        return plate_detections
    
    def _correct_plate(self, text: str) -> str:
        """车牌号纠错: 去除空格、常见混淆字符纠正"""
        text = text.replace(" ", "").replace("·", "").replace(".", "")
        if len(text) < 7:
            return text
        
        corrected = list(text)
        # 第3位及之后: O->0, I->1 等数字位纠错
        for i in range(2, min(len(corrected), 7)):
            if corrected[i] in self.CHAR_CORRECT_MAP:
                corrected[i] = self.CHAR_CORRECT_MAP[corrected[i]]
        
        return ''.join(corrected)
    
    def _validate_plate(self, text: str) -> bool:
        """校验车牌格式是否合法"""
        return bool(self.PLATE_PATTERN.match(text))


# ==================== 车辆跟踪: ByteTrack ====================

class ByteTrackTracker:
    """车辆跟踪器 - 基于ByteTrack算法
    
    功能:
    1. 跟踪每辆车的位置和轨迹
    2. 检测违停（车辆在禁停区域多边形内停留超过阈值）
    3. 统计区域车辆数量（用于拥堵检测）
    """
    
    def __init__(self):
        # ByteTracker实例（延迟初始化）
        self._tracker = None
        self._tracker_initialized = False
        
        # 跟踪状态: track_id -> 跟踪信息
        self.tracks: Dict[int, dict] = {}
        # 违停检测: track_id -> {zone_id, enter_time}
        self.parking_timers: Dict[int, dict] = {}
        # 拥堵统计
        self.vehicle_count = 0
        self.zone_counts: Dict[str, int] = {}
        
        # 禁停区域配置: [{zone_id, polygon, threshold_seconds, ...}]
        self.parking_zones: List[dict] = []
    
    def set_parking_zones(self, zones: List[dict]):
        """设置禁停区域配置
        
        Args:
            zones: [{zone_id, polygon: [[x,y],...], threshold_seconds, ...}]
                   polygon坐标为0~1比例值
        """
        self.parking_zones = zones
        # 清除旧的违停计时（区域可能已变更）
        self.parking_timers.clear()
    
    @staticmethod
    def _point_in_polygon(px: float, py: float, polygon: List[List[float]]) -> bool:
        """判断点是否在多边形内（射线法）
        
        Args:
            px, py: 点坐标（0~1比例值）
            polygon: 多边形顶点列表 [[x1,y1],[x2,y2],...]
            
        Returns:
            True if point is inside polygon
        """
        n = len(polygon)
        if n < 3:
            return False
        
        inside = False
        j = n - 1
        for i in range(n):
            xi, yi = polygon[i]
            xj, yj = polygon[j]
            
            if ((yi > py) != (yj > py)) and \
               (px < (xj - xi) * (py - yi) / (yj - yi + 1e-10) + xi):
                inside = not inside
            j = i
        
        return inside
    
    def _find_zone_for_point(self, px_ratio: float, py_ratio: float) -> Optional[dict]:
        """查找点所在的禁停区域
        
        Args:
            px_ratio, py_ratio: 点坐标（0~1比例值）
            
        Returns:
            匹配的禁停区域配置，或None
        """
        for zone in self.parking_zones:
            if not zone.get("is_active", True):
                continue
            polygon = zone.get("polygon", [])
            if self._point_in_polygon(px_ratio, py_ratio, polygon):
                return zone
        return None
    
    def _init_tracker(self):
        """延迟初始化ByteTrack"""
        if self._tracker_initialized:
            return
        
        try:
            from bytetracker import BYTETracker
            self._tracker = BYTETracker(
                track_thresh=0.5,
                track_buffer=30,
                match_thresh=0.8,
                frame_rate=25,
            )
            self._tracker_initialized = True
            logger.info("ByteTrack跟踪器初始化成功")
        except ImportError:
            logger.warning("bytetracker未安装，回退到YOLOv8内置跟踪。请执行: pip install bytetracker")
            self._tracker_initialized = True
            self._tracker = None
    
    def update_with_yolo_track(self, detections: List[DetectionResult], frame_shape: tuple = None):
        current_time = time.time()
        active_track_ids = set()
        frame_h, frame_w = (frame_shape[:2] if frame_shape else (1, 1))
        
        tracked_count = 0
        in_zone_count = 0
        
        for det in detections:
            if det.track_id is None:
                continue
            
            track_id = det.track_id
            active_track_ids.add(track_id)
            tracked_count += 1
            
            cx = det.bbox[0] + det.bbox[2] // 2
            cy = det.bbox[1] + det.bbox[3] // 2
            
            if track_id not in self.tracks:
                self.tracks[track_id] = {
                    "first_seen": current_time,
                    "last_seen": current_time,
                    "positions": [(cx, cy)],
                    "label": det.label,
                    "track_id": track_id
                }
            else:
                self.tracks[track_id]["last_seen"] = current_time
                self.tracks[track_id]["positions"].append((cx, cy))
                if len(self.tracks[track_id]["positions"]) > 100:
                    self.tracks[track_id]["positions"] = self.tracks[track_id]["positions"][-100:]
            
            cx_ratio = cx / frame_w if frame_w > 0 else 0
            cy_ratio = cy / frame_h if frame_h > 0 else 0
            zone = self._find_zone_for_point(cx_ratio, cy_ratio)
            
            if zone:
                # 车辆在禁停区域内
                zone_id = zone["zone_id"]
                if track_id not in self.parking_timers or self.parking_timers[track_id].get("zone_id") != zone_id:
                    # 新进入该区域，或从其他区域转入
                    self.parking_timers[track_id] = {
                        "zone_id": zone_id,
                        "enter_time": current_time,
                        "threshold": zone.get("threshold_seconds", 30)
                    }
            else:
                # 车辆不在任何禁停区域内，清除计时
                if track_id in self.parking_timers:
                    del self.parking_timers[track_id]
        
        # 清理不活跃的跟踪
        expired = [tid for tid in self.tracks if tid not in active_track_ids]
        for tid in expired:
            if current_time - self.tracks[tid]["last_seen"] > 30:
                del self.tracks[tid]
                self.parking_timers.pop(tid, None)
        
        self.vehicle_count = len(active_track_ids)
        
        if frame_shape:
            self._update_zone_counts(detections, frame_shape)
        
        if tracked_count > 0 and int(current_time) % 5 == 0:
            logger.debug(f"跟踪统计: 跟踪{tracked_count}辆, 禁停区内{in_zone_count}辆, "
                        f"禁停区域{len(self.parking_zones)}个, 计时器{len(self.parking_timers)}个")
    
    def update_with_bytetrack(self, detections: List[DetectionResult], frame_shape: tuple = None):
        """使用ByteTrack算法更新跟踪状态
        
        Args:
            detections: YOLOv8检测模式输出的检测结果（无track_id）
            frame_shape: 帧尺寸 (h, w, c)
        """
        self._init_tracker()
        
        if self._tracker is None:
            # ByteTrack不可用，回退到YOLOv8内置跟踪
            self.update_with_yolo_track(detections, frame_shape)
            return
        
        current_time = time.time()
        active_track_ids = set()
        frame_h, frame_w = (frame_shape[:2] if frame_shape else (1, 1))
        
        # 转换为ByteTrack所需格式 [x1, y1, x2, y2, score, cls]
        if len(detections) > 0:
            dets = np.array([
                [det.bbox[0], det.bbox[1], det.bbox[0] + det.bbox[2], det.bbox[1] + det.bbox[3], det.confidence, 0]
                for det in detections
            ], dtype=np.float32)
            dets_tensor = torch.from_numpy(dets)
            tracks = self._tracker.update(dets_tensor, 0)
        else:
            dets_tensor = torch.zeros((0, 6), dtype=torch.float32)
            tracks = self._tracker.update(dets_tensor, 0)
        
        # tracks是numpy数组，每行 [x1, y1, x2, y2, track_id, cls, score]
        for track in tracks:
            x1, y1, x2, y2, track_id, cls, score = track[:7]
            track_id = int(track_id)
            x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
            active_track_ids.add(track_id)
            
            cx = (x1 + x2) // 2
            cy = (y1 + y2) // 2
            
            if track_id not in self.tracks:
                self.tracks[track_id] = {
                    "first_seen": current_time,
                    "last_seen": current_time,
                    "positions": [(cx, cy)],
                    "label": "vehicle",
                    "track_id": track_id
                }
            else:
                self.tracks[track_id]["last_seen"] = current_time
                self.tracks[track_id]["positions"].append((cx, cy))
                if len(self.tracks[track_id]["positions"]) > 100:
                    self.tracks[track_id]["positions"] = self.tracks[track_id]["positions"][-100:]
            
            # 违停区域判断：只有车辆在禁停区域多边形内才开始计时
            cx_ratio = cx / frame_w if frame_w > 0 else 0
            cy_ratio = cy / frame_h if frame_h > 0 else 0
            zone = self._find_zone_for_point(cx_ratio, cy_ratio)
            
            if zone:
                in_zone_count += 1
                zone_id = zone["zone_id"]
                if track_id not in self.parking_timers or self.parking_timers[track_id].get("zone_id") != zone_id:
                    self.parking_timers[track_id] = {
                        "zone_id": zone_id,
                        "enter_time": current_time,
                        "threshold": zone.get("threshold_seconds", 30)
                    }
            else:
                if track_id in self.parking_timers:
                    del self.parking_timers[track_id]
        
        # 清理不活跃的跟踪
        expired = [tid for tid in self.tracks if tid not in active_track_ids]
        for tid in expired:
            if current_time - self.tracks[tid]["last_seen"] > 30:
                del self.tracks[tid]
                self.parking_timers.pop(tid, None)
        
        self.vehicle_count = len(active_track_ids)
        
        if frame_shape:
            self._update_zone_counts_from_tracks(frame_shape)
    
    def _update_zone_counts(self, detections: List[DetectionResult], frame_shape: tuple):
        """更新网格区域车辆计数（拥堵检测用）"""
        h, w = frame_shape[:2]
        grid_rows = settings.CONGESTION_GRID_ROWS
        grid_cols = settings.CONGESTION_GRID_COLS
        
        zone_h = h / grid_rows
        zone_w = w / grid_cols
        
        self.zone_counts = {}
        for det in detections:
            if det.track_id is None:
                continue
            cx = det.bbox[0] + det.bbox[2] // 2
            cy = det.bbox[1] + det.bbox[3] // 2
            
            row = min(int(cy / zone_h), grid_rows - 1)
            col = min(int(cx / zone_w), grid_cols - 1)
            zone_key = f"{row}_{col}"
            self.zone_counts[zone_key] = self.zone_counts.get(zone_key, 0) + 1
    
    def _update_zone_counts_from_tracks(self, frame_shape: tuple):
        """从跟踪状态更新网格区域车辆计数"""
        h, w = frame_shape[:2]
        grid_rows = settings.CONGESTION_GRID_ROWS
        grid_cols = settings.CONGESTION_GRID_COLS
        
        zone_h = h / grid_rows
        zone_w = w / grid_cols
        
        self.zone_counts = {}
        for track_id, track in self.tracks.items():
            if track["positions"]:
                cx, cy = track["positions"][-1]
                row = min(int(cy / zone_h), grid_rows - 1)
                col = min(int(cx / zone_w), grid_cols - 1)
                zone_key = f"{row}_{col}"
                self.zone_counts[zone_key] = self.zone_counts.get(zone_key, 0) + 1
    
    def get_parking_violations(self, threshold_seconds: int = None) -> List[dict]:
        current_time = time.time()
        violations = []
        
        if not self.parking_zones:
            return violations
        
        if not self.parking_timers:
            return violations
        
        for track_id, timer_info in self.parking_timers.items():
            if not isinstance(timer_info, dict):
                continue
            
            enter_time = timer_info.get("enter_time", 0)
            zone_id = timer_info.get("zone_id", "")
            zone_threshold = timer_info.get("threshold", 30)
            threshold = threshold_seconds or zone_threshold
            
            duration = current_time - enter_time
            if duration >= threshold and track_id in self.tracks:
                track = self.tracks[track_id]
                positions = track["positions"]
                last_pos = positions[-1] if positions else (0, 0)
                
                violations.append({
                    "track_id": str(track_id),
                    "zone_id": zone_id,
                    "duration_seconds": int(duration),
                    "threshold_seconds": threshold,
                    "is_violation": True,
                    "position_x": last_pos[0],
                    "position_y": last_pos[1],
                    "label": track["label"]
                })
        
        return violations
    
    def get_congestion_data(self) -> dict:
        """获取拥堵数据"""
        grid_rows = settings.CONGESTION_GRID_ROWS
        grid_cols = settings.CONGESTION_GRID_COLS
        
        heatmap = []
        for row in range(grid_rows):
            for col in range(grid_cols):
                zone_key = f"{row}_{col}"
                count = self.zone_counts.get(zone_key, 0)
                level = 0
                thresholds = settings.CONGESTION_LEVEL_THRESHOLDS
                max_vehicles = settings.CONGESTION_MAX_VEHICLES_PER_ZONE
                density = count / max_vehicles if max_vehicles > 0 else 0
                for i, t in enumerate(thresholds[1:], 1):
                    if density >= t:
                        level = i
                heatmap.append({
                    "row": row,
                    "col": col,
                    "vehicle_count": count,
                    "density": round(density, 2),
                    "level": level
                })
        
        return {
            "total_vehicles": self.vehicle_count,
            "heatmap": heatmap,
            "grid_rows": grid_rows,
            "grid_cols": grid_cols
        }
    
    def get_track_list(self) -> List[dict]:
        """获取所有跟踪目标列表"""
        return [
            {
                "track_id": track["track_id"],
                "label": track["label"],
                "position": track["positions"][-1] if track["positions"] else (0, 0),
                "duration": int(time.time() - track["first_seen"])
            }
            for track in self.tracks.values()
        ]


# ==================== 拥堵热力图: 网格聚合热力图 ====================

class GridHeatmapRenderer:
    """网格聚合热力图渲染器
    
    基于网格计数法，将车辆密度映射为颜色热力图
    支持时间滑动平均平滑 + 空间高斯模糊
    """
    
    def __init__(self, frame_width: int = 1920, frame_height: int = 1080):
        self.frame_width = frame_width
        self.frame_height = frame_height
        self.grid_rows = settings.CONGESTION_GRID_ROWS
        self.grid_cols = settings.CONGESTION_GRID_COLS
        self.alpha = 0.55
        
        self._history: List[np.ndarray] = []
        self._history_len = 5
    
    def update_frame_size(self, frame_width: int, frame_height: int):
        self.frame_width = frame_width
        self.frame_height = frame_height
    
    def compute_heatmap(self, zone_counts: Dict[str, int]) -> np.ndarray:
        grid = np.zeros((self.grid_rows, self.grid_cols), dtype=np.float32)
        for row in range(self.grid_rows):
            for col in range(self.grid_cols):
                zone_key = f"{row}_{col}"
                grid[row, col] = zone_counts.get(zone_key, 0)
        
        self._history.append(grid.copy())
        if len(self._history) > self._history_len:
            self._history.pop(0)
        smoothed = np.mean(self._history, axis=0)
        
        try:
            from scipy.ndimage import gaussian_filter
            smoothed = gaussian_filter(smoothed, sigma=1.2)
        except ImportError:
            smoothed_uint8 = np.uint8(smoothed * 10)
            smoothed_uint8 = cv2.GaussianBlur(smoothed_uint8, (5, 5), 0)
            smoothed = smoothed_uint8.astype(np.float32) / 10.0
        
        return smoothed
    
    def render(self, frame: np.ndarray, smoothed_grid: np.ndarray) -> np.ndarray:
        if smoothed_grid.max() < 0.01:
            return frame
        
        heatmap = cv2.resize(
            smoothed_grid,
            (self.frame_width, self.frame_height),
            interpolation=cv2.INTER_CUBIC
        )
        
        max_val = heatmap.max()
        if max_val > 0:
            heatmap_normalized = np.uint8(255 * heatmap / max_val)
        else:
            return frame
        
        heatmap_colored = cv2.applyColorMap(heatmap_normalized, cv2.COLORMAP_JET)
        
        mask = heatmap_normalized > 10
        overlay = frame.copy()
        overlay[mask] = heatmap_colored[mask]
        
        zone_h = self.frame_height / self.grid_rows
        zone_w = self.frame_width / self.grid_cols
        for i in range(self.grid_rows + 1):
            y = int(i * zone_h)
            cv2.line(overlay, (0, y), (self.frame_width, y), (200, 200, 200), 1)
        for j in range(self.grid_cols + 1):
            x = int(j * zone_w)
            cv2.line(overlay, (x, 0), (x, self.frame_height), (200, 200, 200), 1)
        
        for row in range(self.grid_rows):
            for col in range(self.grid_cols):
                zone_key = f"{row}_{col}"
                count = int(smoothed_grid[row, col])
                if count > 0:
                    cx = int((col + 0.5) * zone_w)
                    cy = int((row + 0.5) * zone_h)
                    cv2.putText(overlay, str(count), (cx - 8, cy + 6),
                               cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
        
        result = cv2.addWeighted(overlay, self.alpha, frame, 1 - self.alpha, 0)
        return result
    
    def get_congestion_level(self, smoothed_grid: np.ndarray) -> Tuple[str, Tuple[int, int, int]]:
        """获取拥堵等级和对应颜色
        
        Returns:
            (等级文本, BGR颜色)
        """
        nonzero = smoothed_grid[smoothed_grid > 0]
        avg_count = nonzero.mean() if len(nonzero) > 0 else 0
        
        if avg_count < 2:
            return "畅通", (0, 255, 0)
        elif avg_count < 4:
            return "缓行", (0, 255, 255)
        elif avg_count < 7:
            return "拥堵", (0, 165, 255)
        else:
            return "严重拥堵", (0, 0, 255)


# ==================== 道路异常检测: YOLOv8 + MOG2 ====================

class AnomalyDetector:
    """道路异常检测器 - YOLOv8目标检测 + MOG2背景建模融合
    
    核心定位: 检测路面上本不应存在的异常物体，发现后即时告警并标注位置与受影响车道
    
    检测策略:
    1. YOLOv8: 检测路面上的异物（行人、非机动车、散落物、动物等）
    2. MOG2: 检测背景变化（路面突然出现的静止物体，如散落物、故障车等）
    3. 融合: 任一检测器触发即视为异常，连续异常帧超过阈值才报警（减少误报）
    4. 车道判定: 根据异常物体位置估算受影响车道
    """
    
    # 异常类型标签映射 - 聚焦路面异物
    ANOMALY_LABELS = {
        "pedestrian": "行人闯入",
        "non_vehicle": "非机动车闯入",
        "obstacle": "路面障碍物",
        "animal": "动物闯入",
        "debris": "散落物",
        "stalled_vehicle": "故障/停滞车辆",
        "fallen_object": "掉落物品",
        "unknown_object": "不明物体",
        "illegal_obj": "路面异物",
    }
    
    # YOLOv8中COCO类别到异常类型的映射
    # person(0), bicycle(1), motorcycle(3), bird(14), cat(15), dog(16), horse(17)
    COCO_TO_ANOMALY = {
        0: "pedestrian",       # person
        1: "non_vehicle",      # bicycle
        3: "non_vehicle",      # motorcycle
        14: "animal",          # bird
        15: "animal",          # cat
        16: "animal",          # dog
        17: "animal",          # horse
    }
    
    # 标签名到异常类型的映射（兼容不同模型输出）
    LABEL_TO_ANOMALY = {
        "person": "pedestrian",
        "bicycle": "non_vehicle",
        "motorcycle": "non_vehicle",
        "bird": "animal",
        "cat": "animal",
        "dog": "animal",
        "horse": "animal",
        "obstacle": "obstacle",
        "debris": "debris",
        "stalled_vehicle": "stalled_vehicle",
        "fallen_object": "fallen_object",
        "illegal_obj": "illegal_obj",
    }
    
    # 车道判定参数（假设标准3车道，从左到右编号1-3）
    DEFAULT_LANE_COUNT = 3
    
    def __init__(self):
        # 告警去重: (camera_id, anomaly_type, position) -> last_alert_time
        self.alert_cache: Dict[tuple, float] = {}
        
        # MOG2背景建模（每个摄像头一个）
        self._bg_subtractors: Dict[str, cv2.BackgroundSubtractorMOG2] = {}
        
        # 连续异常帧计数
        self._anomaly_frame_counts: Dict[str, int] = {}
        self._anomaly_frame_threshold = 3
        
        # 每个摄像头的车道配置（可动态设置）
        self._lane_configs: Dict[str, dict] = {}
    
    def set_lane_config(self, camera_id: str, lane_count: int = 3, 
                        lane_boundaries: List[float] = None):
        """设置车道配置
        
        Args:
            camera_id: 摄像头ID
            lane_count: 车道数量
            lane_boundaries: 车道分界线X坐标比例列表(0~1)，如[0.33, 0.67]表示3车道
        """
        self._lane_configs[camera_id] = {
            "lane_count": lane_count,
            "lane_boundaries": lane_boundaries
        }
    
    def _get_affected_lane(self, bbox_x: int, bbox_w: int, frame_width: int, 
                           camera_id: str) -> dict:
        """根据物体位置估算受影响车道
        
        Args:
            bbox_x: 边界框左上角X坐标
            bbox_w: 边界框宽度
            frame_width: 帧宽度
            camera_id: 摄像头ID
            
        Returns:
            {"lane": 车道编号(1-based), "lane_desc": 车道描述}
        """
        config = self._lane_configs.get(camera_id, {})
        lane_count = config.get("lane_count", self.DEFAULT_LANE_COUNT)
        lane_boundaries = config.get("lane_boundaries")
        
        # 计算物体中心X坐标的比例位置
        center_x_ratio = (bbox_x + bbox_w / 2) / frame_width if frame_width > 0 else 0.5
        
        if lane_boundaries and len(lane_boundaries) > 0:
            # 使用自定义车道分界线
            lane = 1
            for boundary in lane_boundaries:
                if center_x_ratio > boundary:
                    lane += 1
        else:
            # 均匀划分车道
            lane_width = 1.0 / lane_count
            lane = min(int(center_x_ratio / lane_width) + 1, lane_count)
        
        lane = max(1, lane)
        
        # 生成车道描述
        lane_names = {1: "第1车道(左)", 2: "第2车道(中)", 3: "第3车道(右)"}
        if lane_count > 3:
            lane_names = {i: f"第{i}车道" for i in range(1, lane_count + 1)}
        elif lane_count == 2:
            lane_names = {1: "第1车道(左)", 2: "第2车道(右)"}
        elif lane_count == 1:
            lane_names = {1: "唯一车道"}
        
        return {
            "lane": lane,
            "lane_desc": lane_names.get(lane, f"第{lane}车道")
        }
    
    def _get_bg_subtractor(self, camera_id: str) -> cv2.BackgroundSubtractorMOG2:
        if camera_id not in self._bg_subtractors:
            self._bg_subtractors[camera_id] = cv2.createBackgroundSubtractorMOG2(
                history=500,
                varThreshold=16,
                detectShadows=True
            )
        return self._bg_subtractors[camera_id]
    
    _mog2_kernel = None
    
    @classmethod
    def _get_mog2_kernel(cls):
        if cls._mog2_kernel is None:
            cls._mog2_kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        return cls._mog2_kernel
    
    def detect_yolo_anomaly(self, detections: List[DetectionResult], camera_id: str,
                            frame_width: int = 1920) -> List[dict]:
        """从YOLOv8检测结果中提取路面异物异常事件
        
        Args:
            detections: YOLOv8检测结果
            camera_id: 摄像头ID
            frame_width: 帧宽度（用于车道判定）
        """
        current_time = time.time()
        anomalies = []
        
        for det in detections:
            # 判定异常类型
            anomaly_type = None
            
            # 1. 优先匹配自定义异常标签
            if det.label in self.ANOMALY_LABELS:
                anomaly_type = det.label
            # 2. 匹配COCO类别ID
            elif det.class_id in self.COCO_TO_ANOMALY:
                anomaly_type = self.COCO_TO_ANOMALY[det.class_id]
            # 3. 匹配标签名
            elif det.label in self.LABEL_TO_ANOMALY:
                anomaly_type = self.LABEL_TO_ANOMALY[det.label]
            # 4. person/bicycle的常见变体
            elif det.label in ["person", "people"]:
                anomaly_type = "pedestrian"
            elif det.label in ["bicycle", "bike", "motorcycle", "motorbike"]:
                anomaly_type = "non_vehicle"
            
            if anomaly_type is None:
                continue
            
            anomaly_label = self.ANOMALY_LABELS.get(anomaly_type, "路面异物")
            cx = det.bbox[0] + det.bbox[2] // 2
            cy = det.bbox[1] + det.bbox[3] // 2
            
            # 估算受影响车道
            lane_info = self._get_affected_lane(det.bbox[0], det.bbox[2], frame_width, camera_id)
            
            # 告警去重（同位置同类型在静默窗口内不重复告警）
            cache_key = (camera_id, anomaly_type, f"{cx//50}_{cy//50}")
            last_alert = self.alert_cache.get(cache_key, 0)
            if current_time - last_alert < settings.MUTE_WINDOW_SECONDS:
                continue
            
            self.alert_cache[cache_key] = current_time
            
            anomalies.append({
                "anomaly_type": anomaly_type,
                "anomaly_type_label": anomaly_label,
                "camera_id": camera_id,
                "confidence": det.confidence,
                "bbox": det.bbox,
                "position_x": cx,
                "position_y": cy,
                "affected_lane": lane_info["lane"],
                "affected_lane_desc": lane_info["lane_desc"],
                "detect_time": datetime.now().isoformat(),
                "source": "yolo"
            })
        
        return anomalies
    
    def detect_mog2_anomaly(self, frame: np.ndarray, camera_id: str,
                            area_threshold: float = 0.08) -> Optional[dict]:
        """MOG2背景建模检测路面异物
        
        检测路面突然出现的物体（散落物、故障车等），通过背景变化发现
        
        Args:
            frame: BGR图像
            camera_id: 摄像头ID
            area_threshold: 前景面积占比阈值
            
        Returns:
            MOG2检测结果，或None
        """
        bg_subtractor = self._get_bg_subtractor(camera_id)
        
        # 前景提取
        fg_mask = bg_subtractor.apply(frame)
        
        # 阴影去除（阴影像素值为127）
        _, fg_mask = cv2.threshold(fg_mask, 200, 255, cv2.THRESH_BINARY)
        
        kernel = self._get_mog2_kernel()
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
        fg_mask = cv2.morphologyEx(fg_mask, cv2.MORPH_CLOSE, kernel)
        
        # 计算前景面积占比
        fg_ratio = np.sum(fg_mask > 0) / (fg_mask.size + 1e-6)
        
        # 轮廓提取（过滤小面积噪声）
        contours, _ = cv2.findContours(fg_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        large_contours = [c for c in contours if cv2.contourArea(c) > 500]
        
        is_anomaly = fg_ratio > area_threshold
        
        # 估算受影响车道（取最大轮廓的中心位置）
        affected_lane = None
        affected_lane_desc = None
        if large_contours:
            largest = max(large_contours, key=cv2.contourArea)
            M = cv2.moments(largest)
            if M["m00"] > 0:
                cx = int(M["m10"] / M["m00"])
                lane_info = self._get_affected_lane(cx, 0, frame.shape[1], camera_id)
                affected_lane = lane_info["lane"]
                affected_lane_desc = lane_info["lane_desc"]
        
        return {
            "anomaly_type": "background_anomaly",
            "anomaly_type_label": "路面异常物体",
            "camera_id": camera_id,
            "confidence": min(fg_ratio / area_threshold, 1.0),
            "fg_ratio": round(fg_ratio, 4),
            "is_anomaly": is_anomaly,
            "contour_count": len(large_contours),
            "affected_lane": affected_lane,
            "affected_lane_desc": affected_lane_desc,
            "source": "mog2"
        }
    
    def detect(self, frame: np.ndarray, detections: List[DetectionResult], 
               camera_id: str) -> List[dict]:
        """融合检测: YOLOv8 + MOG2
        
        Args:
            frame: BGR图像
            detections: YOLOv8检测结果
            camera_id: 摄像头ID
            
        Returns:
            异常事件列表（每个事件包含位置和受影响车道信息）
        """
        current_time = time.time()
        anomalies = []
        
        # 1. YOLOv8异常检测（路面异物）
        yolo_anomalies = self.detect_yolo_anomaly(detections, camera_id, frame.shape[1])
        anomalies.extend(yolo_anomalies)
        
        # 2. MOG2背景异常检测（路面突然出现的物体）
        mog2_result = self.detect_mog2_anomaly(frame, camera_id)
        if mog2_result and mog2_result["is_anomaly"]:
            anomalies.append(mog2_result)
        
        # 3. 连续异常帧计数（减少误报）
        has_anomaly = len(yolo_anomalies) > 0 or (mog2_result and mog2_result["is_anomaly"])
        if has_anomaly:
            self._anomaly_frame_counts[camera_id] = self._anomaly_frame_counts.get(camera_id, 0) + 1
        else:
            self._anomaly_frame_counts[camera_id] = max(0, self._anomaly_frame_counts.get(camera_id, 0) - 1)
        
        # 只有连续异常帧超过阈值才保留告警
        if self._anomaly_frame_counts.get(camera_id, 0) < self._anomaly_frame_threshold:
            anomalies = []
        
        # 清理过期缓存
        expired = [k for k, v in self.alert_cache.items() if current_time - v > 300]
        for k in expired:
            del self.alert_cache[k]
        
        return anomalies


# ==================== 模型管理器 ====================

class ModelManager:
    """模型管理器 - 管理所有AI模型
    
    激活机制:
    - 模型启动时扫描models/目录，注册所有可用模型（不加载到显存）
    - 只有激活的模型才会加载到显存并参与推理
    - 停用模型会卸载释放显存
    - 推理时只使用已激活的模型
    """
    
    # 模型注册表：所有可用的模型配置
    MODEL_REGISTRY = {
        "plate": {
            "model_id": "yolov8n_plate",
            "model_name": "YOLOv8 - 车牌检测",
            "model_type": "plate",
            "description": "车牌检测模型(YOLOv8)，配合PaddleOCR识别车牌号",
            "file_pattern": "plate_detection.pt",
        },
        "vehicle": {
            "model_id": "yolov8n_vehicle",
            "model_name": "YOLOv8 - 车辆检测",
            "model_type": "vehicle",
            "description": "车辆检测模型，配合ByteTrack跟踪，用于拥堵/违停检测",
            "file_pattern": "vehicle_detection.pt",
        },
        "anomaly": {
            "model_id": "yolov8n_anomaly",
            "model_name": "YOLOv8 - 路面异物检测",
            "model_type": "anomaly",
            "description": "道路异常检测模型(YOLOv8+MOG2)，检测路面异物并标注位置与受影响车道",
            "file_pattern": "anomaly_detection.pt",
        },
    }
    
    # 数据库写入节流间隔（秒）
    PLATE_SAVE_INTERVAL = 5.0
    CONGESTION_SAVE_INTERVAL = 30.0
    PARKING_SAVE_INTERVAL = 10.0
    
    def __init__(self):
        self.models: Dict[str, YOLOModel] = {}
        self.active_models: Dict[str, bool] = {}
        self.model_info: Dict[str, dict] = {}
        self.trackers: Dict[str, ByteTrackTracker] = {}  # 每个设备一个ByteTrack跟踪器
        self.anomaly_detector = AnomalyDetector()
        self.plate_recognizer = PlateRecognizer()  # PaddleOCR车牌识别器
        self.heatmap_renderers: Dict[str, GridHeatmapRenderer] = {}  # 每个设备一个热力图渲染器
        self._initialized = False
        
        # 节流缓存
        self._plate_save_cache: Dict[str, float] = {}
        self._congestion_save_cache: Dict[str, float] = {}
        self._parking_save_cache: Dict[str, float] = {}
    
    def initialize(self):
        """初始化模型管理器"""
        if self._initialized:
            return
            
        logger.info("初始化AI模型管理器...")
        
        models_dir = Path("models")
        if not models_dir.exists():
            models_dir.mkdir(parents=True, exist_ok=True)
            logger.info(f"创建模型目录: {models_dir}")
        
        for model_type, config in self.MODEL_REGISTRY.items():
            model_path = models_dir / config["file_pattern"]
            env_path = {
                "plate": settings.PLATE_MODEL_PATH,
                "vehicle": settings.VEHICLE_MODEL_PATH,
                "anomaly": settings.ANOMALY_MODEL_PATH,
            }.get(model_type, "")
            
            actual_path = env_path if Path(env_path).exists() else str(model_path)
            file_exists = Path(actual_path).exists()
            file_size_mb = round(Path(actual_path).stat().st_size / 1024 / 1024, 1) if file_exists else 0
            
            self.model_info[model_type] = {
                **config,
                "model_path": actual_path,
                "file_exists": file_exists,
                "file_size_mb": file_size_mb,
                "status": "available" if file_exists else "not_found",
                "version": "v2.0",
            }
            
            self.active_models[model_type] = False
            
            status_text = "可用" if file_exists else "文件不存在"
            logger.info(f"模型注册: {config['model_name']} -> {status_text} ({actual_path})")
        
        self._initialized = True
        available = sum(1 for v in self.model_info.values() if v["file_exists"])
        logger.info(f"AI模型管理器初始化完成: {available}个模型可用, 0个已激活")
    
    def activate_model(self, model_type: str) -> bool:
        """激活模型"""
        if not self._initialized:
            self.initialize()
        
        if model_type not in self.MODEL_REGISTRY:
            logger.error(f"未知模型类型: {model_type}")
            return False
        
        if self.active_models.get(model_type, False):
            logger.warning(f"模型已激活: {model_type}")
            return True
        
        info = self.model_info.get(model_type, {})
        if not info.get("file_exists", False):
            logger.error(f"模型文件不存在，无法激活: {model_type}")
            return False
        
        model = YOLOModel(
            model_path=info["model_path"],
            model_type=model_type,
            device=settings.MODEL_DEVICE
        )
        
        if model.load():
            self.models[model_type] = model
            self.active_models[model_type] = True
            self.model_info[model_type]["status"] = "active"
            logger.info(f"模型已激活: {info['model_name']} (设备: {settings.MODEL_DEVICE})")
            return True
        else:
            self.model_info[model_type]["status"] = "load_failed"
            logger.error(f"模型激活失败: {model_type}")
            return False
    
    def deactivate_model(self, model_type: str) -> bool:
        """停用模型"""
        if model_type not in self.active_models or not self.active_models[model_type]:
            logger.warning(f"模型未激活，无需停用: {model_type}")
            return True
        
        if model_type in self.models:
            self.models[model_type].unload()
            del self.models[model_type]
        
        self.active_models[model_type] = False
        info = self.model_info.get(model_type, {})
        if info.get("file_exists", False):
            self.model_info[model_type]["status"] = "available"
        else:
            self.model_info[model_type]["status"] = "not_found"
        
        logger.info(f"模型已停用: {model_type}")
        return True
    
    def is_active(self, model_type: str) -> bool:
        """检查模型是否已激活"""
        if not self._initialized:
            self.initialize()
        return self.active_models.get(model_type, False)
    
    def get_model(self, model_type: str) -> Optional[YOLOModel]:
        """获取指定类型的模型"""
        if not self._initialized:
            self.initialize()
        if not self.is_active(model_type):
            return None
        return self.models.get(model_type)
    
    def get_tracker(self, device_id: str) -> ByteTrackTracker:
        """获取指定设备的ByteTrack跟踪器"""
        if device_id not in self.trackers:
            self.trackers[device_id] = ByteTrackTracker()
            # 自动加载该设备的禁停区域配置
            self._load_parking_zones_for_device(device_id)
        return self.trackers[device_id]
    
    def _load_parking_zones_for_device(self, device_id: str):
        """从数据库加载指定设备的禁停区域配置到跟踪器"""
        try:
            from app.core.database import SessionLocal
            from app.models.models import ParkingZone
            import json as _json
            
            db = SessionLocal()
            try:
                zones = db.query(ParkingZone).filter(
                    ParkingZone.camera_id == device_id,
                    ParkingZone.is_active == True
                ).all()
                
                zone_list = []
                for z in zones:
                    polygon = _json.loads(z.polygon) if z.polygon else []
                    zone_list.append({
                        "zone_id": z.zone_id,
                        "zone_name": z.zone_name,
                        "polygon": polygon,
                        "threshold_seconds": z.threshold_seconds or 30,
                        "color": z.color or "#FF0000",
                        "is_active": z.is_active,
                    })
                
                tracker = self.trackers.get(device_id)
                if tracker:
                    tracker.set_parking_zones(zone_list)
                    logger.debug(f"加载设备 {device_id} 的禁停区域: {len(zone_list)}个")
            finally:
                db.close()
        except Exception as e:
            logger.error(f"加载禁停区域配置失败 [{device_id}]: {e}")
    
    def reload_parking_zones(self, device_id: str = None):
        """重新加载禁停区域配置
        
        Args:
            device_id: 指定设备ID，为None时重载所有设备
        """
        if device_id:
            if device_id in self.trackers:
                self._load_parking_zones_for_device(device_id)
        else:
            for did in list(self.trackers.keys()):
                self._load_parking_zones_for_device(did)
    
    def get_heatmap_renderer(self, device_id: str, frame_shape: tuple = None) -> GridHeatmapRenderer:
        """获取指定设备的热力图渲染器"""
        if device_id not in self.heatmap_renderers:
            h, w = frame_shape[:2] if frame_shape else (1080, 1920)
            self.heatmap_renderers[device_id] = GridHeatmapRenderer(w, h)
        elif frame_shape:
            h, w = frame_shape[:2]
            self.heatmap_renderers[device_id].update_frame_size(w, h)
        return self.heatmap_renderers[device_id]
    
    # ==================== 车牌识别: YOLOv8 + PaddleOCR ====================
    
    def predict_plate(self, frame: np.ndarray, conf: float = None) -> List[DetectionResult]:
        """车牌识别: YOLOv8检测 + PaddleOCR识别"""
        model = self.get_model("plate")
        if not model:
            return []
        
        # Step 1: YOLOv8检测车牌位置
        plate_detections = model.predict(frame, conf=conf)
        
        # Step 2: PaddleOCR识别车牌号
        plate_detections = self.plate_recognizer.recognize_plate(frame, plate_detections)
        
        return plate_detections
    
    # ==================== 车辆跟踪: ByteTrack ====================
    
    def track_vehicles(self, frame: np.ndarray, device_id: str, conf: float = None) -> List[DetectionResult]:
        """车辆跟踪: YOLOv8检测 + ByteTrack跟踪
        
        优先使用ByteTrack，不可用时回退到YOLOv8内置track模式
        """
        model = self.get_model("vehicle")
        if not model:
            return []
        
        tracker = self.get_tracker(device_id)
        
        # 确保ByteTrack已尝试初始化
        tracker._init_tracker()
        
        if tracker._tracker is not None:
            detections = model.predict(frame, conf=conf)
            tracker.update_with_bytetrack(detections, frame.shape)
            track_positions = {}
            for track_id, track in tracker.tracks.items():
                if track["positions"]:
                    track_positions[track_id] = track["positions"][-1]
            for det in detections:
                det_cx = det.bbox[0] + det.bbox[2] // 2
                det_cy = det.bbox[1] + det.bbox[3] // 2
                best_track_id = None
                best_dist = float('inf')
                threshold = max(det.bbox[2], det.bbox[3])
                for track_id, (tx, ty) in track_positions.items():
                    dist = abs(det_cx - tx) + abs(det_cy - ty)
                    if dist < best_dist and dist < threshold:
                        best_dist = dist
                        best_track_id = track_id
                if best_track_id is not None:
                    det.track_id = best_track_id
            return detections
        else:
            detections = self._yolo_track(model, frame, conf)
            tracker.update_with_yolo_track(detections, frame.shape)
            return detections
    
    def _yolo_track(self, model: YOLOModel, frame: np.ndarray, conf: float = None, iou: float = None) -> List[DetectionResult]:
        """使用YOLOv8内置track模式进行跟踪（回退方案）"""
        if not model.loaded or model.model is None:
            return []
        
        try:
            conf_threshold = conf or settings.MODEL_CONFIDENCE_THRESHOLD
            iou_threshold = iou or settings.MODEL_IOU_THRESHOLD
            
            results = model.model.track(
                frame,
                conf=conf_threshold,
                iou=iou_threshold,
                persist=True,
                verbose=False,
                device=model.device
            )
            
            return model._parse_results(results, with_track=True)
            
        except Exception as e:
            logger.error(f"YOLOv8跟踪失败: {e}")
            return model.predict(frame, conf=conf)
    
    # ==================== 违停检测 ====================
    
    def detect_parking_violations(self, device_id: str, threshold_seconds: int = None) -> List[dict]:
        """检测违停车辆"""
        tracker = self.get_tracker(device_id)
        return tracker.get_parking_violations(threshold_seconds)
    
    # ==================== 拥堵检测: 网格聚合热力图 ====================
    
    def detect_congestion(self, device_id: str, frame: np.ndarray = None) -> dict:
        tracker = self.get_tracker(device_id)
        congestion_data = tracker.get_congestion_data()
        if frame is not None:
            renderer = self.get_heatmap_renderer(device_id, frame.shape)
            smoothed_grid = renderer.compute_heatmap(tracker.zone_counts)
            level_text, level_color = renderer.get_congestion_level(smoothed_grid)
            congestion_data["level_text"] = level_text
            congestion_data["smoothed_grid"] = smoothed_grid.ravel().tolist()
        return congestion_data
    
    def render_heatmap(self, device_id: str, frame: np.ndarray) -> np.ndarray:
        """渲染热力图叠加到帧上"""
        tracker = self.get_tracker(device_id)
        renderer = self.get_heatmap_renderer(device_id, frame.shape)
        smoothed_grid = renderer.compute_heatmap(tracker.zone_counts)
        return renderer.render(frame, smoothed_grid)
    
    # ==================== 道路异常检测: YOLOv8 + MOG2 ====================
    
    def detect_anomaly(self, frame: np.ndarray, camera_id: str, conf: float = None) -> List[dict]:
        """道路异常检测: YOLOv8 + MOG2融合"""
        model = self.get_model("anomaly")
        if not model:
            return []
        
        # YOLOv8检测异常目标
        detections = model.predict(frame, conf=conf)
        
        # YOLOv8 + MOG2融合检测
        return self.anomaly_detector.detect(frame, detections, camera_id)
    
    # ==================== 综合推理 ====================
    
    # 设备类型与所需模型的映射
    DEVICE_MODEL_MAP = {
        "gate": ["plate"],           # 闸机 -> 车牌检测
        "road": ["vehicle"],         # 道路 -> 车辆检测(拥堵热力图)
        "parking": ["vehicle"],      # 禁停 -> 车辆检测(违停)
        "anomaly": ["vehicle", "anomaly"],  # 异常 -> 车辆检测 + 异常检测
        "default": ["vehicle"],      # 默认 -> 车辆检测
    }
    
    def _get_required_models(self, device_type: str) -> list:
        """根据设备类型获取所需模型列表"""
        return self.DEVICE_MODEL_MAP.get(device_type, ["vehicle"])
    
    def process_frame(self, frame: np.ndarray, device_id: str, device_type: str = None) -> dict:
        """综合处理一帧"""
        result = {
            "detections": [],
            "parking_violations": [],
            "congestion": None,
            "anomalies": []
        }
        
        valid_types = {"gate", "road", "parking", "anomaly"}
        dtype = device_type if device_type in valid_types else None
        if not dtype:
            if "gate" in device_id:
                dtype = "gate"
            elif "road" in device_id:
                dtype = "road"
            elif "parking" in device_id:
                dtype = "parking"
            elif "anomaly" in device_id:
                dtype = "anomaly"
            else:
                dtype = "default"
        
        # 根据设备类型自动激活所需模型（无需手动激活）
        required_models = self._get_required_models(dtype)
        for model_type in required_models:
            if not self.is_active(model_type):
                logger.info(f"自动激活模型: {model_type} (设备类型: {dtype})")
                self.activate_model(model_type)
        
        current_time = time.time()

        # 闸机摄像头 -> 车牌识别 (YOLOv8 + PaddleOCR)
        if dtype == "gate":
            result["detections"] = self.predict_plate(frame)
            for det in result["detections"]:
                if det.plate_number:
                    cache_key = f"{device_id}:{det.plate_number}"
                    last_save = self._plate_save_cache.get(cache_key, 0)
                    if current_time - last_save < self.PLATE_SAVE_INTERVAL:
                        continue
                    self._plate_save_cache[cache_key] = current_time
                    is_in_whitelist = db_persistence.check_whitelist(det.plate_number)
                    db_persistence.save_plate_record(
                        plate_number=det.plate_number,
                        confidence=det.confidence,
                        camera_id=device_id,
                        bbox_x=det.bbox[0],
                        bbox_y=det.bbox[1],
                        bbox_w=det.bbox[2],
                        bbox_h=det.bbox[3],
                        is_in_whitelist=is_in_whitelist
                    )
            expired_keys = [k for k, v in self._plate_save_cache.items() if current_time - v > 60]
            for k in expired_keys:
                del self._plate_save_cache[k]
        
        # 道路摄像头 -> 车辆跟踪(ByteTrack) + 拥堵热力图(网格聚合)
        elif dtype == "road":
            result["detections"] = self.track_vehicles(frame, device_id)
            result["congestion"] = self.detect_congestion(device_id, frame)
            if result["congestion"]:
                last_save = self._congestion_save_cache.get(device_id, 0)
                if current_time - last_save >= self.CONGESTION_SAVE_INTERVAL:
                    self._congestion_save_cache[device_id] = current_time
                    congestion = result["congestion"]
                    db_persistence.save_congestion_stat(
                        camera_id=device_id,
                        total_vehicles=congestion.get("total_vehicles", 0),
                        avg_density=0.0,
                        congestion_level=max(
                            (z.get("level", 0) for z in congestion.get("heatmap", [])),
                            default=0
                        )
                    )
        
        # 禁停摄像头 -> 车辆跟踪(ByteTrack) + 违停检测
        elif dtype == "parking":
            result["detections"] = self.track_vehicles(frame, device_id)
            result["parking_violations"] = self.detect_parking_violations(device_id)
            # 获取当前设备的禁停区域信息（用于前端叠加显示）
            tracker = self.get_tracker(device_id)
            result["parking_zones"] = tracker.parking_zones
            for violation in result["parking_violations"]:
                cache_key = f"{device_id}:{violation['track_id']}"
                last_save = self._parking_save_cache.get(cache_key, 0)
                if current_time - last_save < self.PARKING_SAVE_INTERVAL:
                    continue
                self._parking_save_cache[cache_key] = current_time
                db_persistence.save_parking_event(
                    track_id=violation["track_id"],
                    camera_id=device_id,
                    duration_seconds=violation["duration_seconds"],
                    threshold_seconds=violation["threshold_seconds"],
                    is_violation=violation["is_violation"],
                    position_x=violation.get("position_x"),
                    position_y=violation.get("position_y"),
                    zone_id=violation.get("zone_id")
                )
                db_persistence.save_alert(
                    alert_type="parking",
                    alert_type_label="违停",
                    camera_id=device_id,
                    alert_level=2,
                    track_id=violation["track_id"],
                    position_x=violation.get("position_x"),
                    position_y=violation.get("position_y"),
                    description=f"车辆违停 {violation['duration_seconds']}秒" +
                                (f"，区域: {violation.get('zone_id', '')}" if violation.get("zone_id") else ""),
                    source_type="parking_event"
                )
            expired_keys = [k for k, v in self._parking_save_cache.items() if current_time - v > 120]
            for k in expired_keys:
                del self._parking_save_cache[k]
        
        # 异常摄像头 -> 道路异常检测 (YOLOv8 + MOG2)
        elif dtype == "anomaly":
            result["detections"] = self.track_vehicles(frame, device_id)
            result["anomalies"] = self.detect_anomaly(frame, device_id)
            for anomaly in result["anomalies"]:
                db_persistence.save_anomaly_event(
                    anomaly_type=anomaly["anomaly_type"],
                    camera_id=device_id,
                    confidence=anomaly["confidence"],
                    anomaly_type_label=anomaly.get("anomaly_type_label"),
                    bbox_x=anomaly["bbox"][0] if anomaly.get("bbox") else None,
                    bbox_y=anomaly["bbox"][1] if anomaly.get("bbox") else None,
                    bbox_w=anomaly["bbox"][2] if anomaly.get("bbox") else None,
                    bbox_h=anomaly["bbox"][3] if anomaly.get("bbox") else None,
                    position_x=anomaly.get("position_x"),
                    position_y=anomaly.get("position_y"),
                    affected_lane=anomaly.get("affected_lane"),
                    affected_lane_desc=anomaly.get("affected_lane_desc")
                )
                db_persistence.save_alert(
                    alert_type=anomaly["anomaly_type"],
                    alert_type_label=anomaly.get("anomaly_type_label", anomaly["anomaly_type"]),
                    camera_id=device_id,
                    alert_level=3,
                    position_x=anomaly.get("position_x"),
                    position_y=anomaly.get("position_y"),
                    description=f"检测到{anomaly.get('anomaly_type_label', anomaly['anomaly_type'])}" + 
                                (f"，影响{anomaly.get('affected_lane_desc', '')}" if anomaly.get("affected_lane_desc") else ""),
                    source_type="anomaly_event"
                )
        
        else:
            result["detections"] = self.track_vehicles(frame, device_id)
        
        return result
    
    # ==================== 模型管理 ====================
    
    def get_all_models_info(self) -> List[dict]:
        """获取所有模型的详细信息"""
        if not self._initialized:
            self.initialize()
        
        result = []
        for model_type, info in self.model_info.items():
            model = self.models.get(model_type)
            result.append({
                "model_id": info["model_id"],
                "model_name": info["model_name"],
                "model_type": info["model_type"],
                "version": info.get("version", "v2.0"),
                "file_size_mb": info.get("file_size_mb", 0),
                "is_active": self.active_models.get(model_type, False),
                "status": info.get("status", "not_found"),
                "description": info.get("description", ""),
                "model_path": info.get("model_path", ""),
                "class_count": len(model.class_names) if model and model.loaded else 0,
                "class_names": dict(model.class_names) if model and model.loaded else {},
                "device": settings.MODEL_DEVICE,
            })
        return result
    
    def get_status(self) -> dict:
        """获取所有模型状态"""
        if not self._initialized:
            self.initialize()
        
        status = {}
        for model_type in self.MODEL_REGISTRY:
            model = self.models.get(model_type)
            status[model_type] = {
                "loaded": model.loaded if model else False,
                "active": self.active_models.get(model_type, False),
                "model_path": self.model_info.get(model_type, {}).get("model_path", ""),
                "device": settings.MODEL_DEVICE,
                "class_count": len(model.class_names) if model and model.loaded else 0,
                "class_names": dict(model.class_names) if model and model.loaded else {}
            }
        return status


# 全局模型管理器
model_manager = ModelManager()
