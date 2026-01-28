#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
ComfyUI 批量图片高清放大脚本
直接调用 ComfyUI API 处理所有图片
"""

import json
import time
import requests
from pathlib import Path

# 配置
COMFYUI_URL = "http://localhost:8188"
SCRIPT_DIR = Path(__file__).parent.resolve()
INPUT_DIR = SCRIPT_DIR / "pickt"  # 使用透明背景图作为输入
OUTPUT_DIR = SCRIPT_DIR / "enhanced"  # 高清处理后的输出目录
TIMEOUT = 600  # 10分钟超时

# 当前目录所有要处理的图片（从 pickt 目录读取）
IMAGES = [
    "巴健平.png", "巴青卓玛.png", "曾亚茜.png", "陈亮西.png", "陈明.png", "陈仕海.png",
    "李罡.png", "李洪康.png", "李开辉.png", "赵宝生.png"
]

# ComfyUI 工作流模板
WORKFLOW_TEMPLATE = {
    "15": {
        "inputs": {"image": "{{image_filename}}"},
        "class_type": "LoadImage",
        "_meta": {"title": "Load Image"}
    },
    "79": {
        "inputs": {"Value": 2.0},
        "class_type": "DF_Integer",
        "_meta": {"title": "Tile Count"}
    },
    "96": {
        "inputs": {"Value": 512.0},
        "class_type": "DF_Integer",
        "_meta": {"title": "Tile Size"}
    },
    "95": {
        "inputs": {"value": "a*b-64", "a": ["79", 0], "b": ["96", 0]},
        "class_type": "SimpleMath+",
        "_meta": {"title": "Simple Math"}
    },
    "64": {
        "inputs": {
            "width": ["95", 0],
            "height": ["95", 0],
            "interpolation": "lanczos",
            "method": "keep proportion",
            "condition": "always",
            "multiple_of": 8,
            "image": ["15", 0]
        },
        "class_type": "ImageResize+",
        "_meta": {"title": "Image Resize"}
    },
    "47": {
        "inputs": {
            "tile_width": ["96", 0],
            "tile_height": ["96", 0],
            "image": ["64", 0]
        },
        "class_type": "TTP_Image_Tile_Batch",
        "_meta": {"title": "TTP Image Tile Batch"}
    },
    "99": {
        "inputs": {"anything": ["47", 0]},
        "class_type": "easy cleanGpuUsed",
        "_meta": {"title": "Clean GPU"}
    },
    "73": {
        "inputs": {
            "width": 1280,
            "height": 1280,
            "interpolation": "nearest-exact",
            "method": "keep proportion",
            "condition": "always",
            "multiple_of": 0,
            "image": ["47", 0]
        },
        "class_type": "ImageResize+",
        "_meta": {"title": "Image Resize"}
    },
    "89": {
        "inputs": {"image": ["47", 0]},
        "class_type": "Get Image Size",
        "_meta": {"title": "Get Image Size"}
    },
    "90": {
        "inputs": {"mode": False, "a": ["89", 0], "b": ["89", 1]},
        "class_type": "ImpactMinMax",
        "_meta": {"title": "Min Max"}
    },
    "76": {
        "inputs": {"amount": 0.8, "image": ["73", 0]},
        "class_type": "ImageCASharpening+",
        "_meta": {"title": "Sharpening"}
    },
    "39": {
        "inputs": {
            "model": "seedvr2_ema_3b_fp8_e4m3fn.safetensors",
            "seed": 120,
            "new_resolution": ["90", 0],
            "batch_size": 1,
            "preserve_vram": False,
            "images": ["76", 0]
        },
        "class_type": "SeedVR2",
        "_meta": {"title": "SeedVR2"}
    },
    "48": {
        "inputs": {
            "padding": 64,
            "tiles": ["39", 0],
            "positions": ["47", 1],
            "original_size": ["47", 2],
            "grid_size": ["47", 3]
        },
        "class_type": "TTP_Image_Assy",
        "_meta": {"title": "TTP Image Assy"}
    },
    "98": {
        "inputs": {"amount": 0.3, "image": ["48", 0]},
        "class_type": "ImageCASharpening+",
        "_meta": {"title": "Sharpening"}
    },
    "100": {
        "inputs": {"filename_prefix": "{{output_prefix}}", "images": ["98", 0]},
        "class_type": "SaveImage",
        "_meta": {"title": "Save Image"}
    }
}


def check_comfyui_running():
    """检查 ComfyUI 是否运行"""
    try:
        response = requests.get(f"{COMFYUI_URL}/system_stats", timeout=5)
        return response.status_code == 200
    except:
        return False


def process_image(image_filename):
    """处理单张图片"""
    output_prefix = image_filename.replace('.png', '_enhanced')
    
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
            print(f"  ❌ 发送失败: {response.text}")
            return False
        
        result = response.json()
        prompt_id = result.get("prompt_id")
        
        if not prompt_id:
            print(f"  ❌ 未获取到 prompt_id")
            return False
        
        # 等待任务完成
        print(f"  ⏳ 处理中... (ID: {prompt_id[:8]})")
        start_time = time.time()
        
        while True:
            # 检查超时
            if time.time() - start_time > TIMEOUT:
                print(f"  ❌ 超时")
                return False
            
            # 获取历史记录
            history_response = requests.get(f"{COMFYUI_URL}/history")
            history = history_response.json()
            
            if prompt_id in history:
                status = history[prompt_id].get("status", {})
                status_str = status.get("status_str", "")
                
                if status_str == "success":
                    print(f"  ✅ 完成")
                    return True
                elif status_str == "error":
                    print(f"  ❌ 处理失败")
                    return False
            
            time.sleep(2)
            
    except Exception as e:
        print(f"  ❌ 错误: {str(e)}")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("ComfyUI 批量图片高清放大")
    print("=" * 60)
    
    # 确保输出目录存在
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    
    # 检查 ComfyUI 是否运行
    print("\n🔍 检查 ComfyUI 服务...")
    if not check_comfyui_running():
        print("❌ ComfyUI 未运行！请先启动 ComfyUI 服务。")
        return
    
    print("✅ ComfyUI 服务正常运行")
    
    # 检查输入图片
    print(f"\n📂 检查输入图片: {INPUT_DIR}")
    missing_images = []
    for img in IMAGES:
        if not (INPUT_DIR / img).exists():
            missing_images.append(img)
    
    if missing_images:
        print(f"❌ 缺少 {len(missing_images)} 张图片:")
        for img in missing_images[:5]:
            print(f"   - {img}")
        if len(missing_images) > 5:
            print(f"   ... 还有 {len(missing_images) - 5} 张")
        return
    
    print(f"✅ 所有 {len(IMAGES)} 张图片都已准备好")
    
    # 开始处理
    print(f"\n🚀 开始批量处理...")
    print(f"⏱️  预计时间: {len(IMAGES) * 3} - {len(IMAGES) * 5} 分钟")
    print()
    
    success_count = 0
    failed_count = 0
    
    for i, image_filename in enumerate(IMAGES, 1):
        print(f"[{i}/{len(IMAGES)}] 处理: {image_filename}")
        
        if process_image(image_filename):
            success_count += 1
        else:
            failed_count += 1
        
        print()
    
    # 总结
    print("=" * 60)
    print("📊 处理完成")
    print("=" * 60)
    print(f"✅ 成功: {success_count} 张")
    print(f"❌ 失败: {failed_count} 张")
    print(f"📁 输入目录: {INPUT_DIR}")
    print(f"📁 输出目录: {OUTPUT_DIR}")
    print("=" * 60)


if __name__ == "__main__":
    main()