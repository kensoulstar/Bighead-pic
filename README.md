# Bighead-pic

批量证件照处理工具 - 支持 AI 抠图、背景替换、尺寸标准化

## 功能特性

- ✅ **格式转换**：支持 BMP/JPG/JPEG/TIFF 等格式转换为 PNG
- ✅ **AI 智能抠图**：使用 u2net_human_seg 模型进行人体分割
- ✅ **边缘羽化**：自动平滑边缘，消除锯齿和硬边
- ✅ **智能边缘清理**：自动检测并清理暗边、白边、蓝边、红边等杂色
- ✅ **背景替换**：支持孔雀蓝、国旗红等多种背景色
- ✅ **尺寸标准化**：内置 40+ 种证件照尺寸规格
- ✅ **GPU 加速**：支持 NVIDIA GPU 加速，处理速度提升 1.78 倍
- ✅ **ComfyUI 集成**（可选）：支持高清放大处理

## 支持的证件照尺寸

### 国内常用
- 一寸 (295×413)
- 小一寸 (260×378)
- 大一寸 (390×567)
- 二寸 (413×579)
- 小二寸 (413×531)
- 大二寸 (413×625)

### 国际签证
- 美国签证 (602×602)
- 日本签证 (531×531)
- 韩国签证 (413×531)
- 泰国签证 (413×531)
- 印度签证 (602×602)
- 以及更多...

## 环境要求

- Python 3.8+
- NVIDIA 显卡（推荐，用于 GPU 加速）
- CUDA 12.x + cuDNN 9.x

## 安装依赖

```bash
# 创建虚拟环境（推荐）
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或 venv\Scripts\activate  # Windows

# 安装依赖
pip install --break-system-packages opencv-python-headless rembg onnxruntime-gpu Pillow numpy
```

### GPU 加速配置

onnxruntime-gpu 需要 cuDNN 库才能启用 GPU 加速。

```bash
# 添加 NVIDIA 包仓库
wget https://developer.download.nvidia.com/compute/cuda/repos/wsl-ubuntu/x86_64/cuda-keyring_1.1-1_all.deb
sudo dpkg -i cuda-keyring_1.1-1_all.deb
sudo apt-get update

# 安装 cuDNN
sudo apt-get install libcudnn9-cuda-12
```

## 使用方法

### 标准工作流程

1. **准备原始图片**
   ```bash
   # 将所有原始图片放入 00_original 目录
   cp /path/to/your/photos/* ./00_original/
   ```

2. **运行处理脚本**
   ```bash
   python3 process_photos.py
   ```

3. **获取结果**
   - 孔雀蓝证件照：`blue/` 目录
   - 国旗红证件照：`red/` 目录
   - 透明背景图：`pickt/` 目录

### 自定义处理

```bash
# 仅执行格式转换
python3 -c "
from process_photos import step0a_convert_to_png
step0a_convert_to_png()
"

# 指定尺寸（例如美国签证）
python3 -c "
from process_photos import step0b_standardize_size
step0b_standardize_size('美国签证')
"

# 自定义羽化半径（推荐：一寸照=3，二寸照=4）
python3 -c "
from process_photos import step1_remove_background
step1_remove_background(feather_radius=4)
"
```

### ComfyUI 高清放大（可选）

如果使用 ComfyUI 高清放大功能：

1. 启动 ComfyUI 服务
   ```bash
   cd /path/to/ComfyUI
   python main.py
   ```

2. 修改配置（如果需要）
   在 `process_photos.py` 中修改：
   ```python
   COMFYUI_OUTPUT_DIR = Path("/path/to/ComfyUI/output")
   ```

3. 运行完整流程（包含高清放大）
   ```bash
   python3 process_photos.py
   ```

## 目录结构

```
.
├── 00_original/          # 原始图片输入目录
├── 01_png_converted/     # 格式转换结果
├── enhanced/             # ComfyUI 高清放大结果
├── 02_standardized/      # 尺寸标准化结果
├── pickt/                # AI 抠图结果（透明背景）
├── blue/                 # 孔雀蓝背景证件照
├── red/                  # 国旗红背景证件照
├── process_photos.py     # 主处理脚本
├── batch_process_images.py  # ComfyUI 批处理脚本
├── clean_subdirs.sh      # 清理脚本
└── 寸照处理操作流程.md   # 详细文档
```

## 技术特点

### AI 抠图优化

- **u2net_human_seg 模型**：人体分割专用，精度更高
- **边缘羽化**：高斯模糊平滑 alpha 通道，消除硬边
- **智能边缘清理**：自动检测并清理各种边缘杂色
- **颜色渗透修复**：修复背景色渗透到人物的问题

### GPU 加速

- 使用 onnxruntime-gpu 进行 GPU 加速
- 处理速度提升约 1.78 倍
- 自动释放 GPU 内存，防止显存溢出

## 性能测试

- **CPU 模式**：处理 5 张图片约 335 秒
- **GPU 模式**：处理 5 张图片约 188 秒
- **加速比**：约 1.78 倍

## 许可证

MIT License - 详见 [LICENSE](LICENSE) 文件

## 贡献

欢迎提交 Issue 和 Pull Request！

## 更新日志

### v1.0 (2026-01-28)
- 初始版本发布
- 支持 AI 抠图、背景替换、尺寸标准化
- 支持 GPU 加速
- 集成 ComfyUI 高清放大
- 修复颜色渗透问题
- 添加边缘羽化功能

## 参考资源

- [rembg](https://github.com/danielgatis/rembg) - AI 抠图库
- [OpenCV](https://opencv.org/) - 图像处理库
- [ComfyUI](https://github.com/comfyanonymous/ComfyUI) - 高清放大工具

## 联系方式

GitHub: [@kensoulstar](https://github.com/kensoulstar)
