#!/bin/bash
# 清空当前目录下所有子目录中的文件

for dir in */; do
    if [ -d "$dir" ]; then
        echo "清空目录: $dir"
        rm -rf "$dir"*
    fi
done

echo "完成！所有子目录已清空"
