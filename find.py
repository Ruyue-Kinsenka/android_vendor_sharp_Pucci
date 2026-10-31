#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import argparse # 引入参数解析库

# --- 配置 ---
# Make-file 文件路径
makefile_path = 'Pucci-vendor.mk'
# 需要修改的目标文件路径
proprietary_files_path = 'proprietary-files.txt'
# 保存被删除内容的文件路径
output_deleted_path = 'deleted_files.txt'
# 需要从 Make-file 行中移除的路径前缀
path_prefix_to_remove = 'vendor/sharp/Pucci/proprietary/'
# --- 结束配置 ---


def extract_valid_paths_from_makefile():
    """
    【已修正】从 Pucci-vendor.mk 文件中解析并提取有效的文件路径。
    此版本能正确处理跨行的 PRODUCT_COPY_FILES 列表。
    """
    if not os.path.exists(makefile_path):
        print(f"错误: Make-file '{makefile_path}' 未找到。请确保脚本和文件在同一目录下。")
        sys.exit(1)

    valid_paths = set()
    parsing_copy_files = False  # 状态标志，用于判断是否正处于文件列表块中
    print(f"正在从 '{makefile_path}' 中读取有效路径...")

    with open(makefile_path, 'r', encoding='utf-8') as f:
        for line in f:
            clean_line = line.strip()

            # 查找 PRODUCT_COPY_FILES 块的开始
            if 'PRODUCT_COPY_FILES +=' in clean_line:
                parsing_copy_files = True
                continue  # 开始解析下一行

            # 如果不在 PRODUCT_COPY_FILES 块中，则跳过
            if not parsing_copy_files:
                continue

            # 如果遇到空行，说明 PRODUCT_COPY_FILES 块结束
            if not clean_line:
                parsing_copy_files = False
                continue
            
            # 检查行是否是有效的文件复制条目 (通常包含 : 和前缀)
            if path_prefix_to_remove in clean_line and ':' in clean_line:
                # 示例: vendor/sharp/Pucci/proprietary/bin/wfdservice:$(TARGET_COPY_OUT_SYSTEM)/bin/wfdservice \
                # 按第一个冒号分割，得到源文件和目标文件
                source_path_full = clean_line.split(':', 1)[0].strip()
                
                # 移除路径前缀，得到我们需要的相对路径
                if source_path_full.startswith(path_prefix_to_remove):
                    file_path = source_path_full.replace(path_prefix_to_remove, '', 1)
                    valid_paths.add(file_path)
            else:
                # 如果行格式不符（例如是另一个变量定义），也认为块结束
                parsing_copy_files = False

    if not valid_paths:
        print("\n警告: 未能从 makefile 中提取任何有效路径。")
        print(f"请仔细检查 '{makefile_path}' 的内容和脚本中的 'path_prefix_to_remove' 变量 ('{path_prefix_to_remove}') 是否完全正确。")
    else:
        print(f"完成。共找到 {len(valid_paths)} 个有效路径。")
    
    return valid_paths


def process_proprietary_files(valid_paths, is_dry_run):
    """
    根据有效路径列表处理 proprietary-files.txt 文件。
    增加了试运行（dry run）模式。
    """
    if not os.path.exists(proprietary_files_path):
        print(f"错误: 目标文件 '{proprietary_files_path}' 未找到。")
        sys.exit(1)

    kept_lines = []
    deleted_lines = []
    
    print(f"\n正在处理 '{proprietary_files_path}'...")
    with open(proprietary_files_path, 'r', encoding='utf-8') as f:
        for original_line in f:
            processed_line = original_line.strip()

            # 空行或注释行，直接保留
            if not processed_line or processed_line.startswith('#'):
                kept_lines.append(original_line)
                continue
            
            # 检查处理后的行是否存在于有效路径集合中
            if processed_line in valid_paths:
                kept_lines.append(original_line)
            else:
                deleted_lines.append(original_line)
    
    # --- 根据模式执行操作 ---
    if is_dry_run:
        print("\n--- 试运行模式 (DRY RUN) ---")
        print(f"\n以下 {len(kept_lines)} 行将会被保留在 '{proprietary_files_path}' 中:")
        print("------------------------------------")
        for line in kept_lines:
            print(line, end='')
        print("------------------------------------\n")
        
        print(f"以下 {len(deleted_lines)} 行将会被删除 (并存入 '{output_deleted_path}'):")
        print("------------------------------------")
        for line in deleted_lines:
            print(line, end='')
        print("------------------------------------")
        print("\n--- 试运行结束 ---")
        print("注意: 您的任何文件都尚未被修改。")
    else:
        # 正式执行写操作
        # 1. 写入更新后的 proprietary-files.txt
        with open(proprietary_files_path, 'w', encoding='utf-8', newline='') as f:
            f.writelines(kept_lines)
        print(f"\n成功: '{proprietary_files_path}' 已被更新。共保留 {len(kept_lines)} 行。")

        # 2. 将删除的行写入检查文件
        if deleted_lines:
            with open(output_deleted_path, 'w', encoding='utf-8', newline='') as f:
                f.writelines(deleted_lines)
            print(f"检查: {len(deleted_lines)} 行被删除的内容已保存到 '{output_deleted_path}' 供您检查。")
        else:
            print("信息: 没有需要删除的行。")


if __name__ == '__main__':
    # 设置命令行参数解析
    parser = argparse.ArgumentParser(description="根据 vendor makefile 来清理 proprietary-files.txt。")
    parser.add_argument(
        '--dry-run', 
        action='store_true', 
        help="试运行模式：只显示将要进行的更改，不实际修改任何文件。"
    )
    args = parser.parse_args()

    # 第一步：从 makefile 获取所有有效路径
    valid_file_paths = extract_valid_paths_from_makefile()
    
    # 如果未能提取到任何路径，并且不是试运行，则停止以防万一
    if not valid_file_paths and not args.dry_run:
        print("\n错误: 由于未能提取到任何有效路径，脚本已停止执行以防止意外删除数据。")
        sys.exit(1)

    # 第二步：根据有效路径和运行模式处理目标文件
    process_proprietary_files(valid_file_paths, args.dry_run)
    
    print("\n脚本执行完毕。")