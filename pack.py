import os
import sys
import subprocess
import shutil

def install_dependencies():
    """安装必要的依赖"""
    dependencies = ['pyinstaller', 'pyqt5']
    for dep in dependencies:
        try:
            subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
            print(f"成功安装 {dep}")
        except subprocess.CalledProcessError:
            print(f"安装 {dep} 失败")

def clean_build():
    """清理构建文件"""
    folders = ['build', 'dist', '__pycache__']
    for folder in folders:
        if os.path.exists(folder):
            shutil.rmtree(folder)
            print(f"已删除 {folder} 文件夹")

def build_exe():
    """使用命令行参数构建EXE文件"""
    print("正在构建EXE文件...")

    # 检查图标文件是否存在
    icon_file = 'git_icon.ico'
    icon_param = f'--icon={icon_file}' if os.path.exists(icon_file) else ''

    # 使用命令行参数构建，而不是使用.spec文件
    try:
        # 构建单文件版本
        print("构建单文件版本...")
        cmd = [
            'pyinstaller',
            '--name=GitStatsTool',
            '--onefile',
            '--windowed',
        ]
        if icon_param:
            cmd.append(icon_param)
        cmd.append('git_stats_gui.py')

        subprocess.check_call(cmd)
        print("✓ 单文件EXE构建成功!")

        # 构建文件夹版本（可选）
        print("构建文件夹版本...")
        cmd_folder = [
            'pyinstaller',
            '--name=GitStatsTool_Folder',
            '--windowed',
        ]
        if icon_param:
            cmd_folder.append(icon_param)
        cmd_folder.append('git_stats_gui.py')

        subprocess.check_call(cmd_folder)
        print("✓ 文件夹版本EXE构建成功!")

        print("\n" + "="*50)
        print("EXE文件已创建在dist目录中!")
        print("单文件版本: dist/GitStatsTool.exe")
        print("文件夹版本: dist/GitStatsTool_Folder/")
        print("="*50)

    except subprocess.CalledProcessError as e:
        print(f"构建失败: {e}")
        # 尝试使用python -m PyInstaller
        try:
            print("尝试使用python -m PyInstaller...")
            cmd = [
                sys.executable,
                '-m',
                'PyInstaller',
                '--name=GitStatsTool',
                '--onefile',
                '--windowed',
            ]
            if icon_param:
                cmd.append(icon_param)
            cmd.append('git_stats_gui.py')

            subprocess.check_call(cmd)
            print("✓ 使用python -m PyInstaller构建成功!")
        except subprocess.CalledProcessError as e2:
            print(f"再次构建失败: {e2}")
            # 尝试使用.spec文件
            print("尝试使用.spec文件构建...")
            try:
                subprocess.check_call([sys.executable, '-m', 'PyInstaller', 'git_stats.spec'])
                print("✓ 使用.spec文件构建成功!")
            except subprocess.CalledProcessError as e3:
                print(f"spec文件构建也失败: {e3}")
                # 提供手动构建说明
                print("\n" + "="*50)
                print("自动构建失败，请尝试手动构建:")
                manual_cmd = "pyinstaller --name=GitStatsTool --onefile --windowed"
                if icon_param:
                    manual_cmd += f" {icon_param}"
                manual_cmd += " git_stats_gui.py"
                print(manual_cmd)
                print("或者使用: pyinstaller git_stats.spec")
                print("="*50)

def add_hidden_imports():
    """添加可能需要的隐藏导入"""
    # 创建一个包含可能需要的隐藏导入的spec文件
    spec_content = '''# -*- mode: python ; coding: utf-8 -*-
block_cipher = None

a = Analysis(
    ['git_stats_gui.py'],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=['PyQt5.QtCore', 'PyQt5.QtGui', 'PyQt5.QtWidgets', 'subprocess', 'datetime', 're', 'os'],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)
pyz = PYZ(a.pure, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='GitStatsTool',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='git_icon.ico',
)
'''
    with open('git_stats_manual.spec', 'w', encoding='utf-8') as f:
        f.write(spec_content)
    
    print("已创建手动spec文件: git_stats_manual.spec")
    print("您可以使用以下命令构建: pyinstaller git_stats_manual.spec")

if __name__ == "__main__":
    print("=" * 50)
    print("Git统计工具打包脚本 (修复版本)")
    print("=" * 50)
    
    # 清理旧构建
    print("清理旧构建文件...")
    clean_build()
    
    # 安装依赖
    print("\n检查依赖...")
    install_dependencies()
    
    # 构建EXE
    print("\n开始构建EXE文件...")
    build_exe()
    
    # 如果自动构建失败，提供手动spec文件
    if not os.path.exists('dist/GitStatsTool.exe'):
        print("\n自动构建可能失败，创建手动spec文件...")
        add_hidden_imports()
    
    print("\n打包完成!")
