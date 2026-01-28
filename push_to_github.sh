#!/bin/bash
# GitHub 推送脚本 - 一键推送代码到 GitHub

echo "=========================================="
echo "  Bighead-pic GitHub 推送工具"
echo "=========================================="
echo ""

# 检查是否有未提交的更改
if [[ -n $(git status --porcelain) ]]; then
    echo "📋 检测到未提交的更改:"
    git status --short
    echo ""
    
    # 添加所有更改
    echo "➕ 添加所有更改..."
    git add .
    
    # 生成提交信息
    COMMIT_MSG="Update: $(date +'%Y-%m-%d %H:%M:%S')"
    
    # 提交更改
    echo "💾 提交更改: $COMMIT_MSG"
    git commit -m "$COMMIT_MSG"
    echo "✅ 提交成功！"
    echo ""
else
    echo "✨ 没有新的更改需要提交"
    echo ""
fi

# 推送到 GitHub
echo "🚀 推送到 GitHub..."
git push origin main

if [ $? -eq 0 ]; then
    echo ""
    echo "=========================================="
    echo "  ✅ 推送成功！"
    echo "=========================================="
    echo ""
    echo "🌐 查看仓库: https://github.com/kensoulstar/Bighead-pic"
    echo ""
else
    echo ""
    echo "=========================================="
    echo "  ❌ 推送失败！"
    echo "=========================================="
    echo ""
    echo "可能的原因:"
    echo "  1. 未配置远程仓库地址"
    echo "  2. 网络连接问题"
    echo "  3. 身份验证失败（需要 token）"
    echo ""
    echo "解决方法:"
    echo "  1. 运行: git remote add origin https://github.com/kensoulstar/Bighead-pic.git"
    echo "  2. 检查网络连接"
    echo "  3. 确保已配置 GitHub Token"
    echo ""
fi
