"""
视频流处理服务
负责从ZLMediaKit拉取RTSP流、处理帧、推送到前端
架构: 手机RTMP推流 → ZLMediaKit → 后端RTSP拉流 → WebSocket → 前端展示
"""

import cv2
import os
import threading
import time
import base64
import json
from queue import Queue, Full, Empty
from typing import Dict, Optional, List
from loguru import logger
from app.core import db_persistence

_cv_capture_lock = Lock = threading.Lock()


class VideoProcessor:
    """单个设备的视频处理器"""

    def __init__(self, device_id: str, stream_url: str, target_fps: int = 10, device_type: str = None):
        self.device_id = device_id
        self.stream_url = stream_url
        self.target_fps = target_fps
        self.device_type = device_type

        self.is_local_file = not (
            stream_url.startswith("rtsp://")
            or stream_url.startswith("rtmp://")
            or stream_url.startswith("http://")
            or stream_url.startswith("https://")
        )
        self.cap = None
        self.running = False
        self.current_frame = None
        self.current_frame_lock = threading.Lock()
        self.frame_queue = Queue(maxsize=5)
        self.process_thread = None
        self.pull_thread = None

        self._cached_frame_base64 = None
        self._cached_frame_id = -1

        self.detection_results = []
        self.parking_violations = []
        self.congestion_data = None
        self.anomaly_events = []
        self.parking_zones = []
        self.detection_lock = threading.Lock()

        self.status = "stopped"
        self.fps_actual = 0.0
        self.frame_count = 0
        self.error_message = ""
        self.start_time = None
        self.reconnect_count = 0

    def start(self):
        if self.running:
            return

        logger.info(f"启动视频流处理: {self.device_id} - {self.stream_url}")
        self.running = True
        self.status = "connecting"
        self.start_time = time.time()

        self.pull_thread = threading.Thread(
            target=self._pull_stream, daemon=True
        )
        self.pull_thread.start()

        self.process_thread = threading.Thread(
            target=self._process_frames, daemon=True
        )
        self.process_thread.start()

    def stop(self):
        logger.info(f"停止视频流处理: {self.device_id}")
        self.running = False
        self.status = "stopped"

        if self.pull_thread and self.pull_thread.is_alive():
            self.pull_thread.join(timeout=3)

        if self.process_thread and self.process_thread.is_alive():
            self.process_thread.join(timeout=3)

        try:
            if self.cap and self.cap.isOpened():
                self.cap.release()
        except Exception:
            pass
        self.cap = None

        with self.current_frame_lock:
            self.current_frame = None

        db_persistence.sync_device_status(self.device_id, "offline")

    def _pull_stream(self):
        """拉流线程 - 从ZLMediaKit拉取RTSP流或读取本地视频文件"""
        while self.running:
            try:
                self.status = "connecting"
                logger.info(f"尝试连接视频流: {self.stream_url}")

                if self.is_local_file:
                    self.cap = cv2.VideoCapture(self.stream_url)
                else:
                    with _cv_capture_lock:
                        os.environ["OPENCV_FFMPEG_CAPTURE_OPTIONS"] = (
                            "rtsp_transport;tcp|fflags;nobuffer|flags;low_delay"
                            "|max_delay;500000|analyzeduration;500000|probesize;32768"
                        )
                        self.cap = cv2.VideoCapture(
                            self.stream_url, cv2.CAP_FFMPEG
                        )

                self.cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

                if not self.cap.isOpened():
                    logger.error(f"无法打开视频流: {self.stream_url}")
                    self.status = "error"
                    self.error_message = "无法打开视频流"
                    if not self.is_local_file:
                        db_persistence.sync_device_status(
                            self.device_id, "error", self.error_message
                        )
                    time.sleep(3)
                    continue

                logger.info(
                    f"成功连接视频流: {self.device_id}"
                    + (" (本地文件)" if self.is_local_file else "")
                )
                self.status = "connected"
                self.error_message = ""
                self.reconnect_count = 0

                if not self.is_local_file:
                    db_persistence.sync_device_status(self.device_id, "online")

                video_fps = 30
                if self.is_local_file:
                    video_fps = self.cap.get(cv2.CAP_PROP_FPS)
                    if video_fps <= 0 or video_fps > 120:
                        video_fps = 30
                    logger.info(
                        f"本地视频帧率: {video_fps:.1f}fps, 目标处理帧率: {self.target_fps}fps"
                    )

                frame_interval = (1.0 / video_fps) if self.is_local_file else 0
                last_read_time = time.time()
                skip_count = 0

                while self.running:
                    if self.is_local_file:
                        skip_ratio = max(1, int(video_fps / self.target_fps))
                        skip_count += 1
                        if skip_count < skip_ratio:
                            ret, _ = self.cap.read()
                            if not ret:
                                self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                                skip_count = 0
                                continue

                            elapsed = time.time() - last_read_time
                            sleep_time = frame_interval - elapsed
                            if sleep_time > 0:
                                time.sleep(sleep_time)
                            last_read_time = time.time()
                            continue
                        else:
                            skip_count = 0

                    ret, frame = self.cap.read()
                    if not ret:
                        if self.is_local_file:
                            self.cap.set(cv2.CAP_PROP_POS_FRAMES, 0)
                            ret, frame = self.cap.read()
                            if not ret:
                                logger.warning(f"本地视频循环播放失败: {self.device_id}")
                                break
                            continue
                        else:
                            logger.warning(f"读取帧失败: {self.device_id}")
                            self.status = "error"
                            self.error_message = "读取帧失败"
                            db_persistence.sync_device_status(
                                self.device_id, "error", self.error_message
                            )
                            break

                    if not self.is_local_file:
                        if not self.frame_queue.empty():
                            try:
                                self.frame_queue.get_nowait()
                            except Empty:
                                pass
                            while not self.frame_queue.empty():
                                try:
                                    self.frame_queue.get_nowait()
                                except Empty:
                                    break

                    try:
                        self.frame_queue.put(frame, block=False)
                    except Full:
                        pass

                    if self.is_local_file:
                        target_interval = 1.0 / self.target_fps
                        elapsed = time.time() - last_read_time
                        sleep_time = target_interval - elapsed
                        if sleep_time > 0:
                            time.sleep(sleep_time)
                        last_read_time = time.time()

            except Exception as e:
                logger.error(f"拉流异常: {e}")
                self.status = "error"
                self.error_message = str(e)
                self.reconnect_count += 1
                db_persistence.sync_device_status(
                    self.device_id, "error", str(e)
                )

            if self.running and not self.is_local_file:
                if self.cap and self.cap.isOpened():
                    self.cap.release()
                self.cap = None
                logger.info(
                    f"3秒后重连: {self.device_id} (重连次数: {self.reconnect_count})"
                )
                time.sleep(3)

        logger.info(f"拉流线程退出: {self.device_id}")

    def _process_frames(self):
        """处理帧线程 - 尽快处理最新帧 + 编码

        对于本地视频文件，AI推理可能较慢（CPU上约100-200ms/帧），
        但帧更新不应被阻塞——先更新帧让前端看到画面，再异步做AI推理
        """
        fps_counter = 0
        fps_last_time = time.time()
        last_detection_time = 0
        detection_interval = 1.0 / max(self.target_fps, 1)
        last_rendered_frame = None

        while self.running:
            try:
                frame = self.frame_queue.get(timeout=1)

                current_time = time.time()
                if current_time - last_detection_time >= detection_interval:
                    self._run_detection(frame)
                    last_detection_time = current_time
                    if self.device_type == "road" or "road" in self.device_id:
                        try:
                            from app.services.model_service import model_manager
                            rendered = model_manager.render_heatmap(self.device_id, frame)
                            last_rendered_frame = rendered
                        except Exception:
                            last_rendered_frame = None

                display_frame = last_rendered_frame if last_rendered_frame is not None else frame

                with self.current_frame_lock:
                    self.current_frame = display_frame
                    self._cached_frame_base64 = None
                    self.frame_count += 1
                    self._cached_frame_id = self.frame_count

                fps_counter += 1

                if current_time - fps_last_time >= 1.0:
                    self.fps_actual = fps_counter / (current_time - fps_last_time)
                    fps_counter = 0
                    fps_last_time = current_time

            except Empty:
                continue
            except Exception as e:
                if "Empty" not in str(e):
                    logger.error(f"处理帧异常: {e}")

        logger.info(f"处理线程退出: {self.device_id}")

    def get_frame_base64(self) -> Optional[str]:
        with self.current_frame_lock:
            if self.current_frame is None:
                return None

            if self._cached_frame_base64 is not None and self._cached_frame_id == self.frame_count:
                return self._cached_frame_base64

            try:
                ret, buffer = cv2.imencode(
                    ".jpg", self.current_frame, [cv2.IMWRITE_JPEG_QUALITY, 50]
                )
                if ret:
                    self._cached_frame_base64 = base64.b64encode(buffer).decode("utf-8")
                    self._cached_frame_id = self.frame_count
                    return self._cached_frame_base64
            except Exception as e:
                logger.error(f"编码帧失败: {e}")

            return None

    def get_frame_id(self):
        return self.frame_count

    def _run_detection(self, frame):
        """执行AI模型推理 - 根据设备类型自动选择模型"""
        try:
            from app.services.model_service import model_manager

            result = model_manager.process_frame(
                frame, self.device_id, self.device_type
            )

            with self.detection_lock:
                self.detection_results = [r.to_dict() for r in result.get("detections", [])]
                self.parking_violations = result.get("parking_violations", [])
                self.congestion_data = result.get("congestion")
                self.anomaly_events = result.get("anomalies", [])
                self.parking_zones = result.get("parking_zones", [])


        except ImportError as e:
            logger.warning(f"AI模型模块未安装: {e}")
        except Exception as e:
            logger.error(f"AI推理失败 [{self.device_id}]: {e}")

    def get_detection_results(self):
        """获取最新的检测结果"""
        with self.detection_lock:
            return self.detection_results.copy()

    def get_parking_violations(self):
        """获取最新的违停事件"""
        with self.detection_lock:
            return self.parking_violations.copy()

    def get_congestion_data(self):
        """获取最新的拥堵数据"""
        with self.detection_lock:
            return self.congestion_data

    def get_anomaly_events(self):
        """获取最新的异常事件"""
        with self.detection_lock:
            return self.anomaly_events.copy()

    def get_parking_zones(self):
        """获取禁停区域配置"""
        with self.detection_lock:
            return self.parking_zones.copy()

    def get_status(self):
        """获取处理器状态"""
        uptime = 0
        if self.start_time and self.running:
            uptime = int(time.time() - self.start_time)

        return {
            "device_id": self.device_id,
            "stream_url": self.stream_url,
            "status": self.status,
            "fps_actual": round(self.fps_actual, 1),
            "frame_count": self.frame_count,
            "reconnect_count": self.reconnect_count,
            "error_message": self.error_message,
            "uptime": uptime,
            "target_fps": self.target_fps,
        }


class VideoStreamManager:
    """视频流管理器 - 管理所有设备的视频流"""

    def __init__(self):
        self.processors: Dict[str, VideoProcessor] = {}
        self.lock = threading.Lock()

    def start_stream(self, device_id: str, stream_url: str, target_fps: int = 10, device_type: str = None):
        """启动设备的视频流"""
        with self.lock:
            if device_id in self.processors:
                self.processors[device_id].stop()

            processor = VideoProcessor(device_id, stream_url, target_fps, device_type)
            processor.start()
            self.processors[device_id] = processor
            logger.info(
                f"视频流管理器: 启动 {device_id} -> {stream_url} (类型: {device_type or 'auto'})"
            )

    def stop_stream(self, device_id: str):
        """停止设备的视频流"""
        with self.lock:
            if device_id not in self.processors:
                return

            self.processors[device_id].stop()
            del self.processors[device_id]
            logger.info(f"视频流管理器: 停止 {device_id}")

    def get_frame(self, device_id: str):
        with self.lock:
            if device_id in self.processors:
                return self.processors[device_id].get_frame_base64()
        return None

    def get_frame_id(self, device_id: str):
        with self.lock:
            if device_id in self.processors:
                return self.processors[device_id].get_frame_id()
        return -1

    def get_detection_results(self, device_id: str):
        """获取设备的最新检测结果"""
        with self.lock:
            if device_id in self.processors:
                return self.processors[device_id].get_detection_results()
        return []

    def get_parking_violations(self, device_id: str):
        """获取设备的违停事件"""
        with self.lock:
            if device_id in self.processors:
                return self.processors[device_id].get_parking_violations()
        return []

    def get_congestion_data(self, device_id: str):
        """获取设备的拥堵数据"""
        with self.lock:
            if device_id in self.processors:
                return self.processors[device_id].get_congestion_data()
        return None

    def get_anomaly_events(self, device_id: str):
        """获取设备的异常事件"""
        with self.lock:
            if device_id in self.processors:
                return self.processors[device_id].get_anomaly_events()
        return []

    def get_parking_zones(self, device_id: str):
        """获取设备的禁停区域配置"""
        with self.lock:
            if device_id in self.processors:
                return self.processors[device_id].get_parking_zones()
        return []

    def get_stream_status(self, device_id: str):
        """获取设备流状态"""
        with self.lock:
            if device_id in self.processors:
                return self.processors[device_id].get_status()
        return None

    def get_all_active_streams(self):
        """获取所有活跃的视频流"""
        with self.lock:
            return list(self.processors.keys())

    def get_all_stream_status(self):
        """获取所有流的状态"""
        with self.lock:
            return [p.get_status() for p in self.processors.values()]

    def stop_all(self):
        """停止所有视频流"""
        with self.lock:
            for device_id in list(self.processors.keys()):
                self.processors[device_id].stop()
            self.processors.clear()
            logger.info("所有视频流已停止")


stream_manager = VideoStreamManager()