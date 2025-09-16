import subprocess
import datetime
import re
import os
import sys

# 修复PyInstaller打包时的路径问题
if getattr(sys, 'frozen', False):
    # 如果是打包后的可执行文件
    bundle_dir = sys._MEIPASS
else:
    # 如果是普通Python脚本
    bundle_dir = os.path.dirname(os.path.abspath(__file__))

# 尝试导入PyQt5，如果失败则提示用户安装
try:
    from PyQt5 import QtWidgets
    from PyQt5.QtWidgets import QFileDialog, QMessageBox, QTextEdit
    from PyQt5.QtCore import QThread, pyqtSignal
except ImportError:
    print("错误: 未找到PyQt5库。请运行: pip install pyqt5")
    sys.exit(1)


class GitStatsWorker(QThread):
    """后台工作线程，用于执行Git统计操作"""
    progress = pyqtSignal(str)
    finished = pyqtSignal(dict)
    error = pyqtSignal(str)

    def __init__(self, file_path):
        super().__init__()
        self.file_path = file_path

    def run(self):
        try:
            result = self.process_git_stats()
            self.finished.emit(result)
        except Exception as e:
            self.error.emit(str(e))

    def process_git_stats(self):
        """处理Git统计"""
        # 从文件中获取目录列表
        target_dirs = self.get_projects_from_file(self.file_path)
        
        if not target_dirs:
            self.error.emit("文件中没有有效的目录路径")
            return {}

        total_added = 0
        total_deleted = 0
        project_stats = []
        
        # 获取本周的日期范围
        today = datetime.datetime.now()
        start_of_week = today - datetime.timedelta(days=today.weekday())
        end_of_week = start_of_week + datetime.timedelta(days=6)
        week_range = f"{start_of_week.strftime('%Y-%m-%d')} 到 {end_of_week.strftime('%Y-%m-%d')}"
        
        # 遍历所有目录
        for target_dir in target_dirs:
            self.progress.emit(f"扫描目录: {target_dir}")
            
            # 查找所有Git项目
            projects = self.find_git_projects(target_dir)
            
            if not projects:
                self.progress.emit(f"  在目录下未找到Git项目")
                continue
                
            self.progress.emit(f"  找到 {len(projects)} 个Git项目")
            
            # 遍历所有项目
            for project_path in projects:
                project_name = os.path.basename(project_path)
                self.progress.emit(f"  分析项目: {project_name}")
                
                # 获取本周提交数据
                git_output = self.get_week_commits(project_path)
                
                if not git_output:
                    continue
                    
                # 解析增删行数
                added, deleted = self.parse_git_stats(git_output)
                
                if added > 0 or deleted > 0:
                    total_added += added
                    total_deleted += deleted
                    project_stats.append((project_name, added, deleted))
                    self.progress.emit(f"    - 新增 {added} 行, 删除 {deleted} 行")
        
        return {
            'total_added': total_added,
            'total_deleted': total_deleted,
            'project_stats': project_stats,
            'week_range': week_range
        }

    def run_git_command(self, command, cwd=None):
        """执行Git命令"""
        try:
            # 创建一个不显示窗口的进程启动信息
            startupinfo = subprocess.STARTUPINFO()
            startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            startupinfo.wShowWindow = 0  # 隐藏窗口
            
            result = subprocess.run(
                command, 
                capture_output=True, 
                text=True, 
                shell=True, 
                cwd=cwd,
                startupinfo=startupinfo
            )
            return result.stdout
        except subprocess.CalledProcessError as e:
            print(f"执行Git命令时出错: {e}")
            return ""
        except Exception as e:
            print(f"执行命令时发生意外错误: {e}")
            return ""
            
    def get_projects_from_file(self, file_path):
        """从文件中读取项目目录列表"""
        projects = []
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#'):  # 忽略空行和注释行
                        if os.path.isdir(line):
                            projects.append(line)
                        else:
                            print(f"警告: 目录不存在: {line}")
            return projects
        except FileNotFoundError:
            print(f"错误: 文件不存在: {file_path}")
            return []
        except Exception as e:
            print(f"读取文件时出错: {e}")
            return []
            
    def get_week_commits(self, project_path):
        """获取本周的提交数据"""
        # 获取本周的起始和结束日期
        today = datetime.datetime.now()
        start_of_week = today - datetime.timedelta(days=today.weekday())
        end_of_week = start_of_week + datetime.timedelta(days=6)
        
        # 格式化日期
        since_date = start_of_week.strftime("%Y-%m-%d")
        until_date = end_of_week.strftime("%Y-%m-%d")
        
        # 构造git log命令
        command = f'git log --since="{since_date} 00:00" --until="{until_date} 23:59" --pretty=%H --numstat'
        output = self.run_git_command(command, cwd=project_path)
        
        return output
        
    def parse_git_stats(self, output):
        """解析Git统计结果"""
        added = 0
        deleted = 0
        
        # 按行分割输出
        lines = output.splitlines()
        
        # 使用正则表达式匹配增删行数的模式
        for line in lines:
            match = re.match(r'^(\d+)\s+(\d+)\s+.*$', line)
            if match:
                added += int(match.group(1))
                deleted += int(match.group(2))
        
        return added, deleted
        
    def find_git_projects(self, root_dir):
        """查找指定目录下的所有Git项目"""
        git_projects = []
        for dirpath, dirnames, filenames in os.walk(root_dir):
            if '.git' in dirnames:
                git_projects.append(dirpath)
                # 避免继续遍历子目录
                dirnames[:] = []
        return git_projects


class GitStatsUI(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.init_ui()
        
        # 初始化状态
        self.file_path = ""
        self.worker = None
        
    def init_ui(self):
        """初始化UI界面"""
        self.setWindowTitle("Git代码统计工具")
        self.setGeometry(100, 100, 800, 600)
        
        # 创建中心部件
        central_widget = QtWidgets.QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建垂直布局
        layout = QtWidgets.QVBoxLayout(central_widget)
        
        # 文件选择部分
        file_group = QtWidgets.QGroupBox("文件选择")
        file_layout = QtWidgets.QHBoxLayout(file_group)
        
        self.filePathEdit = QtWidgets.QLineEdit()
        self.browseButton = QtWidgets.QPushButton("浏览...")
        self.browseButton.clicked.connect(self.browse_file)
        
        file_layout.addWidget(self.filePathEdit)
        file_layout.addWidget(self.browseButton)
        
        # 统计结果部分
        result_group = QtWidgets.QGroupBox("统计结果")
        result_layout = QtWidgets.QVBoxLayout(result_group)
        
        self.summaryLabel = QtWidgets.QLabel("请选择包含目录列表的文件")
        self.resultText = QTextEdit()
        self.resultText.setReadOnly(True)
        
        result_layout.addWidget(self.summaryLabel)
        result_layout.addWidget(self.resultText)
        
        # 开始按钮
        self.startButton = QtWidgets.QPushButton("开始统计")
        self.startButton.clicked.connect(self.start_stats)
        
        # 添加到主布局
        layout.addWidget(file_group)
        layout.addWidget(result_group)
        layout.addWidget(self.startButton)
        
    def browse_file(self):
        """选择包含目录列表的文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self, "选择目录列表文件", "", "Text Files (*.txt);;All Files (*)"
        )
        if file_path:
            self.filePathEdit.setText(file_path)
            self.file_path = file_path
            
    def start_stats(self):
        """开始统计"""
        if not self.file_path:
            QMessageBox.warning(self, "警告", "请先选择包含目录列表的文件")
            return
            
        if not os.path.isfile(self.file_path):
            QMessageBox.warning(self, "警告", "选择的文件不存在")
            return
            
        # 禁用按钮，防止重复点击
        self.startButton.setEnabled(False)
        self.resultText.clear()
        self.resultText.append("开始统计...\n")
        
        # 创建并启动工作线程
        self.worker = GitStatsWorker(self.file_path)
        self.worker.progress.connect(self.update_progress)
        self.worker.finished.connect(self.on_finished)
        self.worker.error.connect(self.on_error)
        self.worker.start()
        
    def update_progress(self, message):
        """更新进度信息"""
        self.resultText.append(message)
        # 滚动到底部
        self.resultText.ensureCursorVisible()
        
    def on_finished(self, result):
        """统计完成"""
        total_added = result['total_added']
        total_deleted = result['total_deleted']
        project_stats = result['project_stats']
        week_range = result['week_range']

        # 显示最终结果
        self.resultText.append("\n" + "=" * 50)
        self.resultText.append(f"统计时间段: {week_range}")
        self.resultText.append(f"总计 - 新增 {total_added} 行, 删除 {total_deleted} 行\n")
        
        # 输出每个项目的详细统计
        if project_stats:
            self.resultText.append("各项目详情:")
            for project, added, deleted in project_stats:
                self.resultText.append(f"- {project}: 新增 {added} 行, 删除 {deleted} 行")
        else:
            self.resultText.append("本周没有发现代码变更")
            
        self.summaryLabel.setText(f"统计完成! 总计: 新增 {total_added} 行, 删除 {total_deleted} 行")
        self.startButton.setEnabled(True)
        
    def on_error(self, error_message):
        """处理错误"""
        QMessageBox.critical(self, "错误", error_message)
        self.resultText.append(f"错误: {error_message}")
        self.startButton.setEnabled(True)


def main():
    # 检查Git是否安装
    try:
        subprocess.run(['git', '--version'], capture_output=True, check=True)
    except (subprocess.CalledProcessError, FileNotFoundError):
        QMessageBox.critical(None, "错误", "未找到Git。请确保Git已安装并添加到PATH环境变量中。")
        return
    
    app = QtWidgets.QApplication(sys.argv)
    window = GitStatsUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
