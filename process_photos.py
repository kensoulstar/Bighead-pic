#!/usr/bin/env python3
"""
批量图片处理脚本 - 支持 GPU 加速
功能：格式转换、尺寸标准化、AI抠图、图像增强、背景替换
"""

from rembg import remove, new_session
from PIL import Image, ImageOps
from pathlib import Path
import cv2
import numpy as np
import time
import os
import shutil
import io

# ==================== 配置 ====================
# 从 00_original 目录读取原始图片（而不是从当前目录）
SCRIPT_DIR = Path(__file__).parent.resolve()
INPUT_DIR = SCRIPT_DIR / "00_original"
OUTPUT_DIR = SCRIPT_DIR

# ComfyUI 配置
COMFYUI_OUTPUT_DIR = Path("/mnt/d/BBAI/ComfyUI_windows_video/ComfyUI/output")  # ComfyUI 输出目录

# 背景色配置
PEACOCK_BLUE = (0, 85, 164)      # 孔雀蓝
FLAG_RED = (238, 28, 37)         # 国旗红

# 目录配置
ORIGINAL_DIR = OUTPUT_DIR / "00_original"
PNG_DIR = OUTPUT_DIR / "01_png_converted"
ENHANCED_DIR = OUTPUT_DIR / "enhanced"       # ComfyUI 高清处理结果
STANDARD_DIR = OUTPUT_DIR / "02_standardized"
PICKT_DIR = OUTPUT_DIR / "pickt"
PIC_CLARE_DIR = OUTPUT_DIR / "pic_clare"
BLUE_DIR = OUTPUT_DIR / "blue"
RED_DIR = OUTPUT_DIR / "red"

# 标准证件照尺寸规格（像素）
PHOTO_SIZES = {
    # 国内常用证件照
    "一寸": (295, 413),
    "小一寸": (260, 378),
    "大一寸": (390, 567),
    "二寸": (413, 579),
    "小二寸": (413, 531),
    "大二寸": (413, 625),
    "三寸": (637, 992),
    "四寸": (897, 1204),
    "五寸": (1051, 1500),
    # 证件卡类
    "居住证": (307, 377),
    "社保卡": (358, 441),
    "医保证": (358, 441),
    "驾照": (259, 377),
    "执法证": (265, 351),
    "校园卡": (240, 320),
    # 国际签证
    "美国签证": (602, 602),
    "日本签证": (531, 531),
    "越南签证": (472, 708),
    "韩国签证": (413, 531),
    "泰国签证": (413, 531),
    "印度签证": (602, 602),
    "以色列签证": (602, 602),
    "新西兰签证": (897, 1204),
    "意大利签证": (413, 472),
    "阿根廷签证": (472, 472),
    "巴西签证": (472, 590),
    "肯尼亚签证": (590, 590),
    "冰岛签证": (472, 590),
    "马来西亚签证": (413, 531),
    "入台证": (413, 531),
    "港澳通行证": (389, 566),
    "电子护照": (389, 566),
    "世界通用签证": (413, 531),
    # 复用尺寸
    "会计从业资格证": (295, 413),
    "简历照片": (295, 413),
    "健康证": (295, 413),
}

# ==================== 步骤 0：备份原始图片 ====================
def step0_backup_original():
    """备份原始图片"""
    print("=" * 60)
    print("步骤 0：备份原始图片")
    print("=" * 60)
    
    ORIGINAL_DIR.mkdir(parents=True, exist_ok=True)
    
    # 支持的图片格式
    extensions = ["*.png", "*.jpg", "*.jpeg", "*.bmp", "*.tiff", "*.tif"]
    image_files = []
    for ext in extensions:
        image_files.extend(INPUT_DIR.glob(ext))
    image_files = sorted(set(image_files))
    
    print(f"找到 {len(image_files)} 张原始图片")
    
    for img_file in image_files:
        print(f"  备份: {img_file.name}")
        shutil.copy2(img_file, ORIGINAL_DIR / img_file.name)
    
    print(f"\n✅ 备份完成! 共 {len(image_files)} 张")
    return len(image_files)


# ==================== 步骤 0a：格式转换 ====================
def step0a_convert_to_png():
    """将所有图片格式统一转换为 PNG"""
    print("\n" + "=" * 60)
    print("步骤 0a：格式转换 (BMP/JPG/JPEG → PNG)")
    print("=" * 60)
    
    PNG_DIR.mkdir(parents=True, exist_ok=True)
    
    # 支持的输入格式
    extensions = ["*.png", "*.jpg", "*.jpeg", "*.bmp", "*.tiff", "*.tif"]
    image_files = []
    for ext in extensions:
        image_files.extend(INPUT_DIR.glob(ext))
    image_files = sorted(set(image_files))
    
    print(f"找到 {len(image_files)} 张待转换图片")
    start_time = time.time()
    
    converted_count = 0
    for idx, img_file in enumerate(image_files, 1):
        print(f"[{idx}/{len(image_files)}] {img_file.name}", end="")
        
        try:
            # 读取图片
            with Image.open(img_file) as img:
                # 转换为 RGB 模式（去除透明通道）
                if img.mode in ("RGBA", "LA", "P"):
                    img = img.convert("RGB")
                
                # 构建输出文件名（保持原名，改为 PNG 后缀）
                output_name = img_file.stem + ".png"
                output_path = PNG_DIR / output_name
                
                # 保存为 PNG
                img.save(output_path, "PNG", quality=95)
                converted_count += 1
                print(" ✓")
        except Exception as e:
            print(f" ✗ 错误: {e}")
    
    elapsed = time.time() - start_time
    print(f"\n✅ 格式转换完成! 成功: {converted_count}/{len(image_files)} 张")
    print(f"   耗时: {elapsed:.1f}秒")
    return converted_count


# ==================== 步骤 0c：ComfyUI 高清放大 ====================
def step0c_comfyui_enhance():
    """调用 ComfyUI API 进行高清放大处理"""
    print("\n" + "=" * 60)
    print("步骤 0c：ComfyUI 高清放大 (SeedVR2)")
    print("=" * 60)
    
    ENHANCED_DIR.mkdir(parents=True, exist_ok=True)
    
    # 从 PNG 目录读取已转换的图片
    image_files = sorted([f for f in PNG_DIR.glob("*.png") if f.is_file()])
    
    if not image_files:
        print("未找到待处理的 PNG 图片")
        return 0
    
    print(f"找到 {len(image_files)} 张待处理图片")
    
    # 检查 ComfyUI 是否运行
    try:
        import requests
        response = requests.get("http://localhost:8188/system_stats", timeout=5)
        if response.status_code != 200:
            print("⚠️  ComfyUI 未运行，跳过高清放大步骤")
            print("   请启动 ComfyUI 后重试，或注释掉此步骤")
            return 0
        print("✅ ComfyUI 服务正常运行")
    except Exception as e:
        print(f"⚠️  无法连接 ComfyUI: {e}")
        print("   跳过高清放大步骤，请确保 ComfyUI 已启动")
        return 0
    
    # 导入 ComfyUI 相关模块
    import json
    import time as time_module
    
    COMFYUI_URL = "http://localhost:8188"
    TIMEOUT = 600  # 10分钟超时
    
    # ComfyUI 工作流模板
    WORKFLOW_TEMPLATE = {
        "15": {"inputs": {"image": "{{image_filename}}"}, "class_type": "LoadImage"},
        "79": {"inputs": {"Value": 2.0}, "class_type": "DF_Integer"},
        "96": {"inputs": {"Value": 512.0}, "class_type": "DF_Integer"},
        "95": {"inputs": {"value": "a*b-64", "a": ["79", 0], "b": ["96", 0]}, "class_type": "SimpleMath+"},
        "64": {"inputs": {"width": ["95", 0], "height": ["95", 0], "interpolation": "lanczos", 
                "method": "keep proportion", "condition": "always", "multiple_of": 8, "image": ["15", 0]}, "class_type": "ImageResize+"},
        "47": {"inputs": {"tile_width": ["96", 0], "tile_height": ["96", 0], "image": ["64", 0]}, "class_type": "TTP_Image_Tile_Batch"},
        "99": {"inputs": {"anything": ["47", 0]}, "class_type": "easy cleanGpuUsed"},
        "73": {"inputs": {"width": 1280, "height": 1280, "interpolation": "nearest-exact", 
                "method": "keep proportion", "condition": "always", "multiple_of": 0, "image": ["47", 0]}, "class_type": "ImageResize+"},
        "89": {"inputs": {"image": ["47", 0]}, "class_type": "Get Image Size"},
        "90": {"inputs": {"mode": False, "a": ["89", 0], "b": ["89", 1]}, "class_type": "ImpactMinMax"},
        "76": {"inputs": {"amount": 0.8, "image": ["73", 0]}, "class_type": "ImageCASharpening+"},
        "39": {"inputs": {"model": "seedvr2_ema_3b_fp8_e4m3fn.safetensors", "seed": 120, 
                "new_resolution": ["90", 0], "batch_size": 1, "preserve_vram": False, "images": ["76", 0]}, "class_type": "SeedVR2"},
        "48": {"inputs": {"padding": 64, "tiles": ["39", 0], "positions": ["47", 1], 
                "original_size": ["47", 2], "grid_size": ["47", 3]}, "class_type": "TTP_Image_Assy"},
        "98": {"inputs": {"amount": 0.3, "image": ["48", 0]}, "class_type": "ImageCASharpening+"},
        "100": {"inputs": {"filename_prefix": "{{output_prefix}}", "images": ["98", 0]}, "class_type": "SaveImage"}
    }
    
    def check_comfyui_running():
        """检查 ComfyUI 是否运行"""
        try:
            response = requests.get(f"{COMFYUI_URL}/system_stats", timeout=5)
            return response.status_code == 200
        except:
            return False
    
    def process_image(img_file):
        """处理单张图片"""
        image_filename = img_file.name
        output_prefix = image_filename.replace('.png', '')
        
        # 替换占位符
        workflow = json.loads(json.dumps(WORKFLOW_TEMPLATE))
        workflow["15"]["inputs"]["image"] = image_filename
        workflow["100"]["inputs"]["filename_prefix"] = output_prefix
        
        # 发送任务
        try:
            response = requests.post(
                f"{COMFYUI_URL}/prompt",
                json={"prompt": workflow},
                timeout=5
            )
            
            if response.status_code != 200:
                print(f"    ❌ 发送失败")
                return False
            
            result = response.json()
            prompt_id = result.get("prompt_id")
            
            if not prompt_id:
                print(f"    ❌ 未获取到 prompt_id")
                return False
            
            # 等待任务完成
            print(f"    ⏳ 处理中...", end="", flush=True)
            start_time = time_module.time()
            
            while True:
                if time_module.time() - start_time > TIMEOUT:
                    print(f" ❌ 超时")
                    return False
                
                history_response = requests.get(f"{COMFYUI_URL}/history")
                history = history_response.json()
                
                if prompt_id in history:
                    status = history[prompt_id].get("status", {})
                    status_str = status.get("status_str", "")
                    
                    if status_str == "success":
                        print(f" ✅")
                        
                        # 复制到 enhanced 目录（去掉 _0000x_ 后缀）
                        for f in COMFYUI_OUTPUT_DIR.glob(f"{output_prefix}_*.png"):
                            # 去掉 _00001_, _00002_ 等后缀，保存为原文件名
                            new_name = output_prefix + ".png"
                            shutil.copy2(f, ENHANCED_DIR / new_name)
                            # 删除源文件
                            f.unlink()
                        
                        # 释放 GPU 内存
                        try:
                            free_response = requests.post(f"{COMFYUI_URL}/free", timeout=10)
                            if free_response.status_code == 200:
                                print(f"    🧹 已释放 GPU 内存")
                        except:
                            pass
                        
                        # 释放系统内存
                        import gc
                        gc.collect()
                        
                        return True
                    elif status_str == "error":
                        print(f" ❌ 处理失败")
                        return False
                
                time_module.sleep(2)
                print(".", end="", flush=True)
                
        except Exception as e:
            print(f" ❌ 错误: {str(e)}")
            return False
    
    # 处理所有图片
    print(f"\n🚀 开始 ComfyUI 高清处理...")
    print(f"⏱️  预计时间: {len(image_files) * 3} - {len(image_files) * 5} 分钟")
    
    success_count = 0
    failed_count = 0
    start_time = time.time()
    
    for idx, img_file in enumerate(image_files, 1):
        print(f"[{idx}/{len(image_files)}] {img_file.name}")
        
        if process_image(img_file):
            success_count += 1
        else:
            failed_count += 1
    
    elapsed = time.time() - start_time
    print(f"\n✅ ComfyUI 高清放大完成! 成功: {success_count} 张, 失败: {failed_count} 张")
    print(f"   耗时: {elapsed:.1f}秒")
    return success_count


# ==================== 步骤 0b：尺寸标准化 ====================
def step0b_standardize_size(size_name="一寸"):
    """
    统一改变照片的尺寸和分辨率
    
    Args:
        size_name: 尺寸规格名称，如 "一寸"、"二寸"、"美国签证" 等
    """
    print(f"\n" + "=" * 60)
    print(f"步骤 0b：尺寸标准化 ({size_name})")
    print("=" * 60)
    
    if size_name not in PHOTO_SIZES:
        print(f"❌ 错误：未知尺寸规格 '{size_name}'")
        print(f"可用规格: {', '.join(PHOTO_SIZES.keys())}")
        return 0
    
    target_size = PHOTO_SIZES[size_name]
    print(f"目标尺寸: {target_size[0]} x {target_size[1]} 像素")
    
    STANDARD_DIR.mkdir(parents=True, exist_ok=True)
    
    # 从高清目录读取（如果存在），否则从 PNG 目录读取
    source_dir = ENHANCED_DIR if ENHANCED_DIR.exists() and any(ENHANCED_DIR.glob("*.png")) else PNG_DIR
    image_files = sorted([f for f in source_dir.glob("*.png") if f.is_file()])
    
    print(f"找到 {len(image_files)} 张待处理图片")
    print(f"来源目录: {source_dir}")
    start_time = time.time()
    
    processed_count = 0
    for idx, img_file in enumerate(image_files, 1):
        print(f"[{idx}/{len(image_files)}] {img_file.name}", end="")
        
        try:
            # 读取图片
            img = Image.open(img_file)
            
            # 调整尺寸（保持比例，居中裁剪或填充）
            img = resize_to_target(img, target_size)
            
            # 保存
            output_path = STANDARD_DIR / img_file.name
            img.save(output_path, "PNG", quality=95)
            processed_count += 1
            print(" ✓")
        except Exception as e:
            print(f" ✗ 错误: {e}")
    
    elapsed = time.time() - start_time
    print(f"\n✅ 尺寸标准化完成! 成功: {processed_count}/{len(image_files)} 张")
    print(f"   耗时: {elapsed:.1f}秒")
    return processed_count


def resize_to_target(img, target_size):
    """
    将图片调整到目标尺寸（保持比例，居中裁剪）
    
    Args:
        img: PIL Image 对象
        target_size: (width, height) 元组
    
    Returns:
        调整后的 PIL Image 对象
    """
    target_width, target_height = target_size
    original_width, original_height = img.size
    
    # 计算缩放比例（保持比例，充满目标尺寸）
    ratio_w = target_width / original_width
    ratio_h = target_height / original_height
    ratio = max(ratio_w, ratio_h)  # 使用较大的比例，确保填满
    
    # 计算新尺寸
    new_width = int(original_width * ratio)
    new_height = int(original_height * ratio)
    
    # 缩放图片
    img = img.resize((new_width, new_height), Image.LANCZOS)
    
    # 创建目标尺寸的画布（白色背景）
    result = Image.new("RGB", target_size, (255, 255, 255))
    
    # 居中粘贴
    paste_x = (target_width - new_width) // 2
    paste_y = (target_height - new_height) // 2
    result.paste(img, (paste_x, paste_y))
    
    return result

# ==================== 步骤 1：AI 抠图 ====================
def step1_remove_background(feather_radius=3):
    """
    使用 u2net_human_seg 移除背景（带边缘保护和羽化）
    
    Args:
        feather_radius: 边缘羽化半径（像素），值越大边缘越柔和
                       推荐值：2-5（一寸照用3，二寸照用4）
    """
    print("\n" + "=" * 60)
    print(f"步骤 1：AI 抠图 (u2net_human_seg + 边缘羽化半径={feather_radius})")
    print("=" * 60)
    
    # 创建输出目录
    PICKT_DIR.mkdir(parents=True, exist_ok=True)
    
    # 使用 02_standardized/ 目录的图片作为输入（跳过图像增强）
    image_files = sorted([f for f in STANDARD_DIR.glob("*.png") if f.is_file()])
    
    if len(image_files) == 0:
        print(f"❌ 错误: 找不到标准化后的图片在 {STANDARD_DIR}")
        return 0
    
    print(f"使用 {STANDARD_DIR.name} 目录的图片进行抠图")
    print(f"找到 {len(image_files)} 张待处理图片")
    print(f"羽化半径: {feather_radius} 像素（边缘柔化）")
    start_time = time.time()
    
    # 使用 u2net_human_seg 模型（人体分割专用）
    session = new_session('u2net_human_seg')
    
    for idx, img_file in enumerate(image_files, 1):
        print(f"[{idx}/{len(image_files)}] {img_file.name}", end="")
        
        with open(img_file, "rb") as f:
            input_data = f.read()
        
        # 使用 u2net_human_seg 模型
        output_data = remove(
            input_data, 
            session=session,
            alpha_margin=0,  # 不使用 margin，让模型自己决定
            alpha_threshold=0,  # 不使用阈值
        )
        
        # 后处理：轻度膨胀 mask 保护边缘衣物
        result_img = Image.open(io.BytesIO(output_data)).convert("RGBA")
        mask_np = np.array(result_img.split()[-1])
        
        # 使用 3x3 结构元素轻度膨胀 1 次（保护边缘衣物不被裁剪）
        kernel = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
        mask_np = cv2.dilate(mask_np, kernel, iterations=1)
        
        # 应用膨胀后的 mask（保留原始 RGB，只替换 alpha）
        result_img.putalpha(Image.fromarray(mask_np))
        
        # 边缘羽化处理（让边缘更自然）
        result_img = feather_edges(result_img, feather_radius=feather_radius)
        
        output_path = PICKT_DIR / img_file.name
        result_img.save(output_path, "PNG")
        
        print(" ✓")
    
    elapsed = time.time() - start_time
    print(f"\n✅ AI 抠图完成! 耗时: {elapsed:.1f}秒")
    return elapsed


# ==================== 步骤 2：图像增强 ====================
def step2_enhance_image():
    """使用 OpenCV 进行图像增强"""
    print("\n" + "=" * 60)
    print("步骤 2：图像增强 (CLAHE+锐化+1.5x放大+降噪)")
    print("=" * 60)
    
    PIC_CLARE_DIR.mkdir(parents=True, exist_ok=True)
    image_files = sorted([f for f in PICKT_DIR.glob("*.png") if f.is_file()])
    
    print(f"找到 {len(image_files)} 张待增强图片")
    start_time = time.time()
    
    for idx, img_file in enumerate(image_files, 1):
        print(f"[{idx}/{len(image_files)}] {img_file.name}", end="")
        
        img = cv2.imread(str(img_file))
        
        # 1. CLAHE 对比度增强
        lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        enhanced = cv2.merge([l, a, b])
        enhanced = cv2.cvtColor(enhanced, cv2.COLOR_LAB2BGR)
        
        # 2. 锐化处理
        kernel = np.array([[-1, -1, -1], [-1, 9, -1], [-1, -1, -1]])
        sharpened = cv2.filter2D(enhanced, -1, kernel)
        
        # 3. 1.5倍放大
        upscaled = cv2.resize(sharpened, None, fx=1.5, fy=1.5,
                             interpolation=cv2.INTER_CUBIC)
        
        # 4. 降噪处理
        final = cv2.fastNlMeansDenoisingColored(upscaled, None, 3, 3, 7)
        
        output_path = PIC_CLARE_DIR / img_file.name
        cv2.imwrite(str(output_path), final)
        
        print(" ✓")
    
    elapsed = time.time() - start_time
    print(f"\n✅ 图像增强完成! 耗时: {elapsed:.1f}秒")
    return elapsed


# ==================== 步骤 3：添加背景色 ====================
def clean_edges(img, dark_threshold=30, white_threshold=220, alpha_threshold=200):
    """
    清理抠图边缘的杂色（暗边、白边、蓝边、红边）
    使用形态学操作精确清理边缘，保留正常的半透明过渡
    """
    img_arr = np.array(img)
    if img_arr.shape[2] != 4:
        return img
    
    # 分离通道
    r, g, b, alpha = cv2.split(img_arr)
    
    # 创建边缘 mask（靠近透明区域的像素）
    # 膨胀 alpha 通道，找出边缘区域
    kernel = cv2.getStructuringElement(cv2.MORPH_CROSS, (5, 5))
    alpha_dilated = cv2.dilate(alpha, kernel, iterations=2)
    edge_mask = (alpha_dilated > 0) & (alpha == 0)  # 边缘：膨胀后不透明但原始透明
    
    # 1. 检测暗边：RGB值都很低（通常是抠图残留的背景）
    dark_pixels = (r < dark_threshold) & (g < dark_threshold) & (b < dark_threshold)
    
    # 2. 检测白边/亮边：RGB值都很高（过度曝光的边缘）
    white_pixels = (r > white_threshold) & (g > white_threshold) & (b > white_threshold)
    
    # 3. 检测蓝边：B值明显高于R和G（蓝色背景残留）
    blue_pixels = (b > 150) & (b > r + 30) & (b > g + 30)
    
    # 4. 检测红边：R值明显高于B和G（红色背景残留）
    red_pixels = (r > 150) & (r > b + 30) & (r > g + 30)
    
    # 合并所有需要清理的像素（只在边缘区域）
    # 同时考虑半透明区域中的杂色
    semi_transparent = (alpha > 0) & (alpha < alpha_threshold)
    edge_semi_transparent = semi_transparent & (
        dark_pixels | white_pixels | blue_pixels | red_pixels
    )
    
    # 将这些边缘像素设为完全透明
    result = img_arr.copy()
    result[edge_semi_transparent, 3] = 0
    
    return Image.fromarray(result)


def feather_edges(img, feather_radius=3):
    """
    边缘羽化/柔化处理，让抠图边缘更自然
    
    原理：对 alpha 通道进行高斯模糊，实现平滑的透明度过渡
    
    Args:
        img: PIL Image 对象（RGBA 模式）
        feather_radius: 羽化半径（像素），值越大边缘越柔和
        
    Returns:
        羽化后的 PIL Image 对象
    """
    img_arr = np.array(img)
    if img_arr.shape[2] != 4:
        return img
    
    # 分离 RGB 和 Alpha 通道
    rgb = img_arr[:, :, :3]
    alpha = img_arr[:, :, 3].astype(np.float32)
    
    # 对 alpha 通道进行高斯模糊，实现羽化效果
    # 这会在边缘创建平滑的透明度渐变
    alpha_blurred = cv2.GaussianBlur(alpha, (feather_radius * 2 + 1, feather_radius * 2 + 1), 0)
    
    # 确保 alpha 值在 0-255 范围内
    alpha_blurred = np.clip(alpha_blurred, 0, 255).astype(np.uint8)
    
    # 重新组合 RGB 和羽化后的 Alpha
    result = np.dstack([rgb, alpha_blurred])
    
    return Image.fromarray(result)


def step3_add_background(color, color_name, output_dir):
    """添加背景色（清理边缘杂色后正确合成）"""
    print(f"\n步骤 3：添加{color_name}背景")

    output_dir.mkdir(parents=True, exist_ok=True)
    image_files = sorted([f for f in PICKT_DIR.glob("*.png") if f.is_file()])

    print(f"找到 {len(image_files)} 张待合成图片")
    start_time = time.time()

    for idx, img_file in enumerate(image_files, 1):
        print(f"[{idx}/{len(image_files)}] {img_file.name}", end="")

        img = Image.open(img_file)
        if img.mode != "RGBA":
            img = img.convert("RGBA")

        # 清理边缘杂色（暗边、白边）
        img = clean_edges(img)

        # 直接正确合成（不再错误地修正边缘颜色）
        width, height = img.size
        background = Image.new("RGBA", (width, height), color + (255,))
        result = Image.alpha_composite(background, img)
        result = result.convert("RGB")

        output_path = output_dir / img_file.name
        result.save(output_path, "PNG", quality=95)

        print(" ✓")

    elapsed = time.time() - start_time
    print(f"\n✅ {color_name}背景完成! 耗时: {elapsed:.1f}秒")
    return elapsed


# ==================== 主函数 ====================
def main():
    """主处理流程（简化版：跳过图像增强步骤）"""
    print("=" * 60)
    print("    GPU 加速证件照批量处理（简化版）")
    print("=" * 60)
    print(f"\n可用尺寸规格: {len(PHOTO_SIZES)} 种")
    print(f"国内证件: 一寸、小一寸、大一寸、二寸、小二寸、大二寸...")
    print(f"国际签证: 美国签证、日本签证、韩国签证、泰国签证...")
    
    # 步骤 0：备份（跳过：因为 INPUT_DIR 已指向 00_original，图片已在备份目录中）
    # step0_backup_original()
    
    # 步骤 0a：格式转换（从 00_original 目录读取原始图片）
    step0a_convert_to_png()
    
    # 步骤 0c：ComfyUI 高清放大（可选）
    step0c_comfyui_enhance()
    
    # 步骤 0b：尺寸标准化（可指定不同尺寸）
    step0b_standardize_size("一寸")  # 默认一寸
    
    # 步骤 1：AI 抠图（直接用标准化图片，跳过图像增强）
    t1 = step1_remove_background()
    
    # 步骤 2：添加孔雀蓝背景（直接合成，跳过图像增强）
    t2 = step3_add_background(PEACOCK_BLUE, "孔雀蓝", BLUE_DIR)
    
    # 步骤 3：添加国旗红背景（直接合成，跳过图像增强）
    t3 = step3_add_background(FLAG_RED, "国旗红", RED_DIR)
    
    # 汇总报告
    print("\n" + "=" * 60)
    print("    处理完成报告（简化版流程）")
    print("=" * 60)
    total = t1 + t2 + t3
    print(f"\nGPU 加速处理总耗时: {total:.1f}秒")
    print(f"\n输出目录:")
    print(f"  - 00_original/   : 原始图片备份")
    print(f"  - 01_png_converted/ : 格式转换结果")
    print(f"  - enhanced/      : ComfyUI 高清放大结果")
    print(f"  - 02_standardized/  : 尺寸标准化结果")
    print(f"  - pickt/      : 透明背景图（简化版流程）")
    print(f"  - blue/       : 孔雀蓝证件照")
    print(f"  - red/        : 国旗红证件照")


if __name__ == "__main__":
    main()
