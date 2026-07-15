-- =====================================================
-- 智慧交通视觉感知系统数据库初始化脚本
-- 版本: v2.0
-- 日期: 2026-07-11
-- 说明: 基于新的系统设计文档，包含13张表
-- =====================================================

-- 创建数据库
CREATE DATABASE IF NOT EXISTS wisdom_transport 
DEFAULT CHARACTER SET utf8mb4 
COLLATE utf8mb4_unicode_ci;

USE wisdom_transport;

-- =====================================================
-- 1. 系统用户表
-- =====================================================
CREATE TABLE IF NOT EXISTS system_users (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    username VARCHAR(50) UNIQUE NOT NULL COMMENT '用户名',
    password_hash VARCHAR(255) NOT NULL COMMENT '密码哈希',
    real_name VARCHAR(50) COMMENT '真实姓名',
    role VARCHAR(20) DEFAULT 'user' COMMENT '角色：admin/user',
    is_active BOOLEAN DEFAULT TRUE COMMENT '是否激活',
    last_login_time DATETIME COMMENT '最后登录时间',
    last_login_ip VARCHAR(50) COMMENT '最后登录IP',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_username (username)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统用户表';

-- =====================================================
-- 2. 边缘设备表
-- =====================================================
CREATE TABLE IF NOT EXISTS edge_devices (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    device_id VARCHAR(50) UNIQUE COMMENT '设备ID',
    device_name VARCHAR(100) COMMENT '设备名称',
    device_type VARCHAR(20) DEFAULT 'camera' COMMENT '设备类型',
    ip_address VARCHAR(50) COMMENT 'IP地址',
    stream_url VARCHAR(255) COMMENT '推流地址',
    webrtc_stream_id VARCHAR(100) COMMENT 'WebRTC流ID',
    access_token VARCHAR(100) COMMENT '访问令牌',
    status VARCHAR(20) DEFAULT 'offline' COMMENT '设备状态：online/offline/error',
    last_heartbeat DATETIME COMMENT '最后心跳时间',
    location VARCHAR(100) COMMENT '设备位置',
    description TEXT COMMENT '设备描述',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_device_id (device_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='边缘设备表';

-- =====================================================
-- 3. 车牌记录表
-- =====================================================
CREATE TABLE IF NOT EXISTS plate_records (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    plate_number VARCHAR(20) NOT NULL COMMENT '车牌号',
    confidence FLOAT COMMENT '识别置信度',
    camera_id VARCHAR(50) COMMENT '摄像头ID',
    detect_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '检测时间',
    bbox_x INT COMMENT '边界框X坐标',
    bbox_y INT COMMENT '边界框Y坐标',
    bbox_w INT COMMENT '边界框宽度',
    bbox_h INT COMMENT '边界框高度',
    is_in_whitelist BOOLEAN DEFAULT FALSE COMMENT '是否在白名单',
    snapshot_url VARCHAR(255) COMMENT '快照URL',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_plate_number (plate_number),
    INDEX idx_detect_time (detect_time),
    INDEX idx_camera_id (camera_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='车牌记录表';

-- =====================================================
-- 4. 白名单车辆表
-- =====================================================
CREATE TABLE IF NOT EXISTS whitelist_vehicles (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    plate_number VARCHAR(20) UNIQUE COMMENT '车牌号',
    owner_name VARCHAR(50) COMMENT '车主姓名',
    owner_phone VARCHAR(20) COMMENT '车主电话',
    vehicle_type VARCHAR(20) COMMENT '车辆类型',
    valid_from DATETIME COMMENT '有效期开始',
    valid_to DATETIME COMMENT '有效期结束',
    status INT DEFAULT 1 COMMENT '状态：1-有效，0-无效',
    remark TEXT COMMENT '备注',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_plate_number (plate_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='白名单车辆表';

-- =====================================================
-- 5. 拥堵统计表
-- =====================================================
CREATE TABLE IF NOT EXISTS congestion_stats (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    camera_id VARCHAR(50) COMMENT '摄像头ID',
    total_vehicles INT COMMENT '总车辆数',
    avg_density FLOAT COMMENT '平均密度',
    congestion_level INT COMMENT '拥堵等级',
    stat_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '统计时间',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_camera_id (camera_id),
    INDEX idx_stat_time (stat_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='拥堵统计表';

-- =====================================================
-- 6. 拥堵统计-小时聚合表
-- =====================================================
CREATE TABLE IF NOT EXISTS congestion_stats_hourly (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    camera_id VARCHAR(50) COMMENT '摄像头ID',
    stat_hour DATETIME COMMENT '统计小时',
    avg_vehicle_count FLOAT COMMENT '平均车辆数',
    max_vehicle_count INT COMMENT '最大车辆数',
    min_vehicle_count INT COMMENT '最小车辆数',
    avg_density FLOAT COMMENT '平均密度',
    avg_congestion_level FLOAT COMMENT '平均拥堵等级',
    sample_count INT COMMENT '采样次数',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_camera_id (camera_id),
    INDEX idx_stat_hour (stat_hour)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='拥堵统计-小时聚合表';

-- =====================================================
-- 7. 禁停区域表
-- =====================================================
CREATE TABLE IF NOT EXISTS parking_zones (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    zone_id VARCHAR(50) UNIQUE COMMENT '区域ID',
    zone_name VARCHAR(100) COMMENT '区域名称',
    camera_id VARCHAR(50) COMMENT '关联摄像头ID',
    polygon TEXT NOT NULL COMMENT '多边形顶点坐标JSON，如[[0.1,0.2],[0.3,0.4],...]',
    color VARCHAR(20) DEFAULT '#FF0000' COMMENT '区域显示颜色',
    threshold_seconds INT DEFAULT 30 COMMENT '违停阈值(秒)',
    is_active BOOLEAN DEFAULT TRUE COMMENT '是否启用',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_camera_id (camera_id),
    INDEX idx_zone_id (zone_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='禁停区域表';

-- =====================================================
-- 8. 违停事件表
-- =====================================================
CREATE TABLE IF NOT EXISTS parking_events (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    track_id VARCHAR(50) COMMENT '跟踪ID',
    plate_number VARCHAR(20) COMMENT '车牌号',
    camera_id VARCHAR(50) COMMENT '摄像头ID',
    zone_id VARCHAR(50) COMMENT '禁停区域ID',
    enter_time DATETIME COMMENT '进入时间',
    leave_time DATETIME COMMENT '离开时间',
    duration_seconds INT COMMENT '停留时长(秒)',
    threshold_seconds INT COMMENT '违停阈值(秒)',
    is_violation BOOLEAN DEFAULT FALSE COMMENT '是否违停',
    position_x INT COMMENT '位置X坐标',
    position_y INT COMMENT '位置Y坐标',
    snapshot_url VARCHAR(255) COMMENT '快照URL',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_track_id (track_id),
    INDEX idx_camera_id (camera_id),
    INDEX idx_enter_time (enter_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='违停事件表';

-- =====================================================
-- 8. 异常事件表
-- =====================================================
CREATE TABLE IF NOT EXISTS anomaly_events (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    anomaly_type VARCHAR(50) COMMENT '异常类型',
    anomaly_type_label VARCHAR(50) COMMENT '异常类型标签',
    camera_id VARCHAR(50) COMMENT '摄像头ID',
    detect_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '检测时间',
    confidence FLOAT COMMENT '置信度',
    bbox_x INT COMMENT '边界框X坐标',
    bbox_y INT COMMENT '边界框Y坐标',
    bbox_w INT COMMENT '边界框宽度',
    bbox_h INT COMMENT '边界框高度',
    position_x INT COMMENT '中心点X坐标',
    position_y INT COMMENT '中心点Y坐标',
    affected_lane INT COMMENT '受影响车道编号(1-based)',
    affected_lane_desc VARCHAR(50) COMMENT '受影响车道描述',
    snapshot_url VARCHAR(255) COMMENT '快照URL',
    status VARCHAR(20) DEFAULT 'active' COMMENT '状态：active/resolved',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_anomaly_type (anomaly_type),
    INDEX idx_detect_time (detect_time),
    INDEX idx_camera_id (camera_id),
    INDEX idx_status (status)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='异常事件表';

-- =====================================================
-- 9. 统一告警记录表
-- =====================================================
CREATE TABLE IF NOT EXISTS alerts (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    alert_type VARCHAR(20) COMMENT '告警类型：parking/anomaly',
    alert_type_label VARCHAR(50) COMMENT '告警类型标签',
    source_type VARCHAR(50) COMMENT '来源类型',
    source_id INT COMMENT '来源记录ID',
    camera_id VARCHAR(50) COMMENT '摄像头ID',
    plate_number VARCHAR(20) COMMENT '车牌号(违停告警)',
    track_id VARCHAR(50) COMMENT '跟踪ID',
    alert_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '告警时间',
    alert_level INT DEFAULT 1 COMMENT '告警级别：1-一般，2-重要，3-紧急',
    position_x INT COMMENT '位置X坐标',
    position_y INT COMMENT '位置Y坐标',
    description TEXT COMMENT '告警描述',
    snapshot_url VARCHAR(255) COMMENT '快照URL',
    status VARCHAR(20) DEFAULT 'pending' COMMENT '状态：pending/confirmed/ignored/resolved',
    confirmed_by VARCHAR(50) COMMENT '确认人',
    confirmed_at DATETIME COMMENT '确认时间',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_status (status),
    INDEX idx_alert_time (alert_time),
    INDEX idx_source (source_type, source_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='统一告警记录表';

-- =====================================================
-- 10. 系统监控日志表
-- =====================================================
CREATE TABLE IF NOT EXISTS system_monitors (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    cpu_usage FLOAT COMMENT 'CPU使用率(%)',
    gpu_usage FLOAT COMMENT 'GPU使用率(%)',
    memory_usage FLOAT COMMENT '内存使用率(%)',
    disk_usage FLOAT COMMENT '磁盘使用率(%)',
    stream_status VARCHAR(20) COMMENT '流状态',
    fps_in FLOAT COMMENT '输入帧率',
    fps_ai FLOAT COMMENT 'AI处理帧率',
    bitrate_kbps FLOAT COMMENT '码率(kbps)',
    drop_rate_percent FLOAT COMMENT '丢帧率(%)',
    connections INT COMMENT '连接数',
    log_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '日志时间',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_log_time (log_time)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统监控日志表';

-- =====================================================
-- 11. 操作审计日志表
-- =====================================================
CREATE TABLE IF NOT EXISTS operation_audits (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    operation_type VARCHAR(50) COMMENT '操作类型',
    operation_desc TEXT COMMENT '操作描述',
    operator VARCHAR(50) COMMENT '操作人',
    operator_ip VARCHAR(50) COMMENT '操作IP',
    target_id VARCHAR(50) COMMENT '目标对象ID',
    before_value TEXT COMMENT '操作前值',
    after_value TEXT COMMENT '操作后值',
    result VARCHAR(20) COMMENT '操作结果：success/fail',
    error_msg TEXT COMMENT '错误信息',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    INDEX idx_operator (operator),
    INDEX idx_operation_type (operation_type),
    INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='操作审计日志表';

-- =====================================================
-- 12. 系统配置表
-- =====================================================
CREATE TABLE IF NOT EXISTS system_configs (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    config_key VARCHAR(100) UNIQUE COMMENT '配置键',
    config_value TEXT COMMENT '配置值',
    config_type VARCHAR(20) COMMENT '配置类型：string/int/float/bool/json',
    config_group VARCHAR(50) COMMENT '配置分组',
    description VARCHAR(255) COMMENT '配置描述',
    is_editable BOOLEAN DEFAULT TRUE COMMENT '是否可编辑',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_config_key (config_key),
    INDEX idx_config_group (config_group)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='系统配置表';

-- =====================================================
-- 13. 模型版本表
-- =====================================================
CREATE TABLE IF NOT EXISTS model_versions (
    id INT AUTO_INCREMENT PRIMARY KEY COMMENT '主键ID',
    model_id VARCHAR(50) UNIQUE COMMENT '模型ID',
    model_name VARCHAR(100) COMMENT '模型名称',
    model_type VARCHAR(50) COMMENT '模型类型',
    version VARCHAR(20) COMMENT '版本号',
    file_path VARCHAR(255) COMMENT '模型文件路径',
    file_size_mb FLOAT COMMENT '文件大小(MB)',
    is_active BOOLEAN DEFAULT FALSE COMMENT '是否激活',
    status VARCHAR(20) DEFAULT 'available' COMMENT '状态：available/loading/error',
    description TEXT COMMENT '模型描述',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '创建时间',
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP COMMENT '更新时间',
    INDEX idx_model_id (model_id),
    INDEX idx_model_type (model_type),
    INDEX idx_is_active (is_active)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='模型版本表';

-- =====================================================
-- 初始数据插入
-- =====================================================

-- 插入默认管理员用户（密码: admin123，bcrypt哈希）
INSERT INTO system_users (username, password_hash, real_name, role) VALUES
('admin', '$2b$12$OHljApIJIgj9PUdG3VUU5.RLtm5yvLu0CJlLef.mrxWjFGBAqCQS2', '管理员', 'admin');

-- 插入预置配置数据
INSERT INTO system_configs (config_key, config_value, config_type, config_group, description) VALUES
('parking_threshold_seconds', '30', 'int', 'alert', '违停告警时长阈值(秒)'),
('parking_mute_window_seconds', '3', 'int', 'alert', '违停去重时间窗口(秒)'),
('anomaly_mute_window_seconds', '30', 'int', 'alert', '异常去重时间窗口(秒)'),
('plate_confidence_threshold', '0.7', 'float', 'recognition', '车牌识别置信度阈值'),
('vehicle_confidence_threshold', '0.5', 'float', 'recognition', '车辆检测置信度阈值'),
('congestion_grid_rows', '4', 'int', 'congestion', '拥堵网格行数'),
('congestion_grid_cols', '4', 'int', 'congestion', '拥堵网格列数'),
('target_fps', '5', 'int', 'stream', '目标处理帧率'),
('enable_sound_alert', 'true', 'bool', 'alert', '是否启用声音告警'),
('enable_popup_alert', 'true', 'bool', 'alert', '是否启用弹窗告警');

-- 插入测试设备数据
INSERT INTO edge_devices (device_id, device_name, device_type, ip_address, stream_url, access_token, status, location) VALUES
('camera_001', '闸机摄像头', 'gate', '192.168.1.101', 'rtsp://120.53.3.176:554/live/camera_001', 'token_001', 'online', '沙盘-闸机'),
('camera_002', '道路摄像头', 'road', '192.168.1.102', 'rtsp://120.53.3.176:554/live/camera_001', 'token_002', 'online', '沙盘-道路'),
('camera_003', '禁停摄像头', 'parking', '192.168.1.103', 'rtsp://120.53.3.176:554/live/camera_001', 'token_003', 'offline', '沙盘-禁停区'),
('camera_004', '异常摄像头', 'anomaly', '192.168.1.104', 'rtsp://120.53.3.176:554/live/camera_001', 'token_004', 'offline', '沙盘-道路异常');

-- 插入测试白名单数据
INSERT INTO whitelist_vehicles (plate_number, owner_name, owner_phone, vehicle_type, valid_from, valid_to, status) VALUES
('京A12345', '张三', '13800138000', '轿车', '2026-01-01 00:00:00', '2026-12-31 23:59:59', 1),
('京B67890', '李四', '13900139000', 'SUV', '2026-01-01 00:00:00', '2026-12-31 23:59:59', 1);

-- 插入模型版本数据
INSERT INTO model_versions (model_id, model_name, model_type, version, file_path, is_active, status, description) VALUES
('yolov8n_vehicle', 'YOLOv8 Nano - 车辆检测', 'vehicle_detection', 'v1.0', 'models/yolov8n.pt', TRUE, 'available', '轻量级车辆检测模型'),
('yolov8n_plate', 'YOLOv8 Nano - 车牌检测', 'plate_detection', 'v1.0', 'models/plate_detection.pt', FALSE, 'available', '车牌检测模型'),
('yolov8n_anomaly', 'YOLOv8 Nano - 路面异物检测', 'anomaly_detection', 'v1.0', 'models/anomaly_detection.pt', FALSE, 'available', '道路异常检测模型(YOLOv8+MOG2)，检测路面异物并标注位置与受影响车道');

-- =====================================================
-- 完成提示
-- =====================================================
SELECT '数据库初始化完成！共创建14张表。' AS message;
