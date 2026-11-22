# data/ 数据放置说明

本目录不随 Git 提交大文件。复现时请将数据放在以下位置（或修改脚本参数）：

- `data/raw/`：M1 分层抽样的原始图像与 COCO 标注（1,875 帧，来自 Hugging Face `adR6x/pest_detection_dataset`，MIT）。
  - `train.json`、`val.json`、`test.json`、`generated_state.json`、`images/{train,val,test}/...`
- `D:/Downloads/ml_m2_data/pest_yolo/`：M2 生成的 YOLO 数据集（`images/`、`labels/`、`dataset_clean.yaml`）。
  - 注意：路径必须为纯 ASCII；Windows 下 OpenCV 无法读取中文路径。
- 预训练权重：`yolov10n.pt`、`yolov10s.pt`、`yolov8s.pt`、`rtdetr-l.pt`（Ultralytics 官方发布，可自动下载或手动放到 `weights/`）。
