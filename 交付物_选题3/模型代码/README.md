# 模型代码说明（选题3 交付物）

完整的 CNN 模型搭建、训练、测试、预测脚本，全部带中文注释。

| 文件 | 作用 | 用法 |
|---|---|---|
| `dataset.py` | 数据读取器：按划分读取账本，随机选帧+变换 | `DeepfakeDataset('train', train_transforms())` |
| `augment.py` | 数据增强：训练随机裁剪/翻转/色彩/模糊/JPEG压缩/暗光模拟；验证仅缩放中心裁剪 | — |
| `facecrop.py` | insightface 人脸+面颈裁剪（与训练/考试共用口径） | — |
| `m16_train.py` | 模型搭建+训练：EfficientNet-B0 全解冻微调，支持 d1/d2/d3/e 四种模式 | `python m16_train.py d1` |
| `m16_run.py` | 训练+四卷考试链（含双阈值判决） | `python m16_run.py d1` |
| `m8_eval_any.py` | 四卷通用评估（支持 b0/xception/convnext_t/dinov2s/arcface） | `python m8_eval_any.py holdout b0 <模型> <输出csv>` |
| `m9_eval_ensemble.py` | B0+Xception 集成四卷评估（逐帧概率平均+投票） | `python m9_eval_ensemble.py holdout <输出csv>` |
| `predict.py` | 单模型预测（B0）：输出真/伪结论与逐帧票数 | `python predict.py <视频路径>` |
| `predict_ensemble.py` | **集成预测（推荐）**：双模型逐帧概率平均→视频级投票 | `python predict_ensemble.py <视频路径>` |

依赖：torch、torchvision、insightface、opencv-python、matplotlib、timm。
数据依赖：训练账本 `data/划分结果.csv` 与抽帧缓存 `data/frames_cache/`（本地保留，未随交付）。
模型文件：`../模型文件/best_model.pth`（B0）+ `../模型文件/xception_model.pth`（Xception）。
当前最优 = 双模型集成（留出集77.5%），单模型 B0（72.5%）备查。
