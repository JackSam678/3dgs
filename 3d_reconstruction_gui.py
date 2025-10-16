import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox, font
import subprocess
import threading
import random
import os
import time
import shutil
import re

class ReconstructionGUI:
    def __init__(self, root):
        # 解决高清屏幕文字模糊问题
        self.root = root
        self.root.title("3D高斯重建处理")
        self.root.geometry("1050x800")
        self.root.resizable(True, True)
        
        # 强制高清渲染
        if os.name == 'nt':  # Windows系统
            try:
                from ctypes import windll
                windll.shcore.SetProcessDpiAwareness(1)
            except:
                pass
        
        # 配置清晰字体
        self.custom_font = font.Font(family="SimHei", size=10, weight="normal")
        self.bold_font = font.Font(family="SimHei", size=10, weight="bold")
        self.title_font = font.Font(family="SimHei", size=12, weight="bold")
        
        # 设置全局字体
        self.root.option_add("*Font", self.custom_font)
        
        # 配置ttk样式
        self.style = ttk.Style()
        self.style.theme_use('clam')
        
        # 定义主题颜色
        self.colors = {
            "primary": "#2c6ecb",
            "secondary": "#46b8da",
            "accent": "#28a745",
            "warning": "#ffc107",
            "danger": "#dc3545",
            "light": "#f8f9fa",
            "dark": "#343a40",
            "border": "#ced4da",
            "success": "#28a745"
        }
        
        # 样式配置
        self.style.configure("TLabel", font=self.custom_font, padding=3, background=self.colors["light"])
        self.style.configure("TButton", font=self.custom_font, padding=5, background=self.colors["primary"], foreground="white")
        self.style.map("TButton", 
                      background=[("active", self.darken_color(self.colors["primary"], 0.1)), 
                                 ("pressed", self.darken_color(self.colors["primary"], 0.2))])
        self.style.configure("TCombobox", font=self.custom_font, fieldbackground="white", background="white")
        self.style.configure("TLabelframe", font=self.title_font, padding=12, background=self.colors["light"])
        self.style.configure("TLabelframe.Label", foreground=self.colors["primary"], background=self.colors["light"])
        self.style.configure("TProgressbar", thickness=12, background=self.colors["primary"])
        self.style.configure("TEntry", fieldbackground="white", padding=3)
        
        # 处理状态
        self.processing = False
        self.paused = False
        self.process = None
        self.current_step = 0
        self.total_steps = 4
        
        # 设置默认参数（路径默认空白）
        self.params = {
            "CUDA_VISIBLE_DEVICES": "0",
            "INPUT_DIR": "",  # 默认空白
            "OUTPUT_DIR": "",  # 默认空白
            "OUT_NUM": "0",
            "OVERLAP": "10",
            "CAMREA_MODEL": "SINGLE",
            "IMAGE_OPSIONS": "SIMPLE_PINHOLE",
            "random_number": str(random.randint(1000, 9999)),
            "FOVIMAGE": "no",
            "USE_LOFTR": "no"
        }
        
        self.init_ui()
        
    def darken_color(self, color, factor):
        """将颜色调暗指定比例"""
        r = int(color[1:3], 16)
        g = int(color[3:5], 16)
        b = int(color[5:7], 16)
        
        r = max(0, int(r * (1 - factor)))
        g = max(0, int(g * (1 - factor)))
        b = max(0, int(b * (1 - factor)))
        
        return f"#{r:02x}{g:02x}{b:02x}"
    
    def init_ui(self):
        # 创建主容器，添加背景色
        main_container = ttk.Frame(self.root, padding="10", style="Main.TFrame")
        main_container.pack(fill=tk.BOTH, expand=True)
        main_container.configure(style="Main.TFrame")
        self.style.configure("Main.TFrame", background=self.colors["light"])
        
        # 顶部标题区域
        header_frame = ttk.Frame(main_container, padding="10 15 10 10", background=self.colors["light"])
        header_frame.pack(fill=tk.X)
        
        ttk.Label(
            header_frame, 
            text="3D高斯重建处理系统", 
            font=self.title_font,
            foreground=self.colors["primary"],
            background=self.colors["light"]
        ).pack(anchor=tk.W)
        
        # 主框架
        main_frame = ttk.Frame(main_container, padding="10", background=self.colors["light"])
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 参数配置区域 - 添加阴影和圆角效果
        param_frame = ttk.LabelFrame(main_frame, text="参数配置", padding="15")
        param_frame.pack(fill=tk.X, pady=(0, 15), ipady=5)
        param_frame.configure(background=self.colors["light"])
        
        # 第一行参数
        row1 = ttk.Frame(param_frame, background=self.colors["light"])
        row1.pack(fill=tk.X, pady=6)
        
        ttk.Label(row1, text="CUDA设备:", background=self.colors["light"]).pack(side=tk.LEFT, padx=(5, 10))
        self.cuda_var = tk.StringVar(value=self.params["CUDA_VISIBLE_DEVICES"])
        ttk.Entry(row1, textvariable=self.cuda_var, width=10).pack(side=tk.LEFT, padx=(0, 20))
        
        ttk.Label(row1, text="全景图处理:", background=self.colors["light"]).pack(side=tk.LEFT, padx=(5, 10))
        self.fov_var = tk.StringVar(value=self.params["FOVIMAGE"])
        ttk.Combobox(row1, textvariable=self.fov_var, values=["no", "yes"], width=8).pack(side=tk.LEFT, padx=(0, 20))
        
        ttk.Label(row1, text="使用LOFTR:", background=self.colors["light"]).pack(side=tk.LEFT, padx=(5, 10))
        self.loftr_var = tk.StringVar(value=self.params["USE_LOFTR"])
        ttk.Combobox(row1, textvariable=self.loftr_var, values=["no", "yes"], width=8).pack(side=tk.LEFT)
        
        # 第二行参数
        row2 = ttk.Frame(param_frame, background=self.colors["light"])
        row2.pack(fill=tk.X, pady=6)
        
        ttk.Label(row2, text="相机模型:", background=self.colors["light"]).pack(side=tk.LEFT, padx=(5, 10))
        self.camera_var = tk.StringVar(value=self.params["CAMREA_MODEL"])
        ttk.Combobox(row2, textvariable=self.camera_var, values=["SINGLE", "AUTO"], width=10).pack(side=tk.LEFT, padx=(0, 20))
        
        ttk.Label(row2, text="图像参数:", background=self.colors["light"]).pack(side=tk.LEFT, padx=(5, 10))
        self.image_var = tk.StringVar(value=self.params["IMAGE_OPSIONS"])
        ttk.Combobox(row2, textvariable=self.image_var, values=["SIMPLE_PINHOLE", "OPENCV"], width=15).pack(side=tk.LEFT, padx=(0, 20))
        
        ttk.Label(row2, text="输出编号:", background=self.colors["light"]).pack(side=tk.LEFT, padx=(5, 10))
        self.outnum_var = tk.StringVar(value=self.params["OUT_NUM"])
        ttk.Entry(row2, textvariable=self.outnum_var, width=5).pack(side=tk.LEFT)
        
        # 第三行参数 - 输入路径（默认空白）
        row3 = ttk.Frame(param_frame, background=self.colors["light"])
        row3.pack(fill=tk.X, pady=6)
        
        ttk.Label(row3, text="输入视频:", background=self.colors["light"]).pack(side=tk.LEFT, padx=(5, 10))
        
        # 输入路径显示（默认空白，仅显示选择的文件名）
        input_path_frame = ttk.Frame(row3, background=self.colors["light"])
        input_path_frame.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        self.input_var = tk.StringVar(value="")  # 默认空白
        self.input_full_path = self.params["INPUT_DIR"]  # 内部保存完整路径
        self.input_entry = ttk.Entry(input_path_frame, textvariable=self.input_var, state="readonly")
        self.input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.input_entry.bind("<Enter>", lambda e: self.show_tooltip(e, self.input_full_path))
        self.input_entry.bind("<Leave>", self.hide_tooltip)
        
        browse_input_btn = ttk.Button(row3, text="选择", command=self.browse_input)
        browse_input_btn.pack(side=tk.LEFT, padx=(10, 5))
        
        # 第四行参数 - 输出路径（默认空白）
        row4 = ttk.Frame(param_frame, background=self.colors["light"])
        row4.pack(fill=tk.X, pady=6)
        
        ttk.Label(row4, text="输出目录:", background=self.colors["light"]).pack(side=tk.LEFT, padx=(5, 10))
        
        # 输出路径显示（默认空白，仅显示选择的目录名）
        output_path_frame = ttk.Frame(row4, background=self.colors["light"])
        output_path_frame.pack(side=tk.LEFT, padx=5, fill=tk.X, expand=True)
        
        self.output_var = tk.StringVar(value="")  # 默认空白
        self.output_full_path = self.params["OUTPUT_DIR"]  # 内部保存完整路径
        self.output_entry = ttk.Entry(output_path_frame, textvariable=self.output_var, state="readonly")
        self.output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True)
        self.output_entry.bind("<Enter>", lambda e: self.show_tooltip(e, self.output_full_path))
        self.output_entry.bind("<Leave>", self.hide_tooltip)
        
        browse_output_btn = ttk.Button(row4, text="选择", command=self.browse_output)
        browse_output_btn.pack(side=tk.LEFT, padx=(10, 5))
        
        # 进度显示区域
        progress_frame = ttk.LabelFrame(main_frame, text="处理进度", padding="15")
        progress_frame.pack(fill=tk.X, pady=(0, 15), ipady=5)
        progress_frame.configure(background=self.colors["light"])
        
        # 总体进度条
        self.overall_progress = ttk.Progressbar(progress_frame, orient="horizontal", length=100, mode="determinate")
        self.overall_progress.pack(fill=tk.X, pady=8)
        
        # 进度标签
        self.progress_label = ttk.Label(
            progress_frame, 
            text="准备就绪", 
            font=self.bold_font,
            foreground=self.colors["dark"],
            background=self.colors["light"]
        )
        self.progress_label.pack(anchor=tk.W, pady=(0, 8))
        
        # 步骤进度
        self.step_labels = []
        step_frame = ttk.Frame(progress_frame, background=self.colors["light"])
        step_frame.pack(fill=tk.X)
        
        steps = ["参数检查", "视频抽帧", "全景图转换", "高斯重建"]
        for i, step in enumerate(steps):
            frame = ttk.Frame(step_frame, background=self.colors["light"])
            frame.pack(fill=tk.X, pady=4)
            
            ttk.Label(
                frame, 
                text=step, 
                width=15,
                background=self.colors["light"]
            ).pack(side=tk.LEFT)
            
            pb = ttk.Progressbar(frame, orient="horizontal", length=100, mode="determinate", value=0)
            pb.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=8)
            
            self.step_labels.append((pb, ttk.Label(frame, text="0%", width=5, background=self.colors["light"])))
            self.step_labels[-1][1].pack(side=tk.LEFT, padx=(5, 0))
        
        # 日志显示区域 - 添加卡片效果
        log_frame = ttk.LabelFrame(main_frame, text="执行日志", padding="15")
        log_frame.pack(fill=tk.BOTH, expand=True, ipady=5)
        log_frame.configure(background=self.colors["light"])
        
        # 日志文本区域 - 优化样式
        self.log_text = scrolledtext.ScrolledText(
            log_frame, 
            wrap=tk.WORD, 
            font=self.custom_font,
            bg="white",
            fg=self.colors["dark"],
            relief=tk.SUNKEN,
            bd=1,
            highlightthickness=1,
            highlightbackground=self.colors["border"]
        )
        self.log_text.pack(fill=tk.BOTH, expand=True)
        self.log_text.config(state=tk.DISABLED)
        
        # 按钮区域 - 优化布局
        btn_frame = ttk.Frame(main_frame, padding="10 0 10 0", background=self.colors["light"])
        btn_frame.pack(fill=tk.X, pady=10)
        
        # 左侧控制按钮
        control_frame = ttk.Frame(btn_frame, background=self.colors["light"])
        control_frame.pack(side=tk.LEFT)
        
        self.start_btn = ttk.Button(control_frame, text="开始处理", command=self.start_processing)
        self.start_btn.pack(side=tk.LEFT, padx=8)
        
        self.pause_btn = ttk.Button(control_frame, text="暂停", command=self.pause_processing, state=tk.DISABLED)
        self.pause_btn.pack(side=tk.LEFT, padx=8)
        
        self.stop_btn = ttk.Button(control_frame, text="停止", command=self.stop_processing, state=tk.DISABLED)
        self.stop_btn.pack(side=tk.LEFT, padx=8)
        
        # 右侧辅助按钮
        aux_frame = ttk.Frame(btn_frame, background=self.colors["light"])
        aux_frame.pack(side=tk.RIGHT)
        
        ttk.Button(aux_frame, text="清空日志", command=self.clear_log).pack(side=tk.RIGHT, padx=8)
        ttk.Button(aux_frame, text="保存配置", command=self.save_config).pack(side=tk.RIGHT, padx=8)
        
        # 路径提示框 - 美化样式
        self.tooltip = tk.Toplevel(self.root)
        self.tooltip.withdraw()
        self.tooltip.overrideredirect(True)
        self.tooltip.configure(bg=self.colors["light"])
        self.tooltip_label = ttk.Label(
            self.tooltip, 
            text="", 
            background="#fefefe", 
            foreground=self.colors["dark"],
            relief=tk.SOLID, 
            borderwidth=1,
            padding=8,
            wraplength=450,
            font=self.custom_font
        )
        self.tooltip_label.pack()
        
        # 添加轻微阴影效果（通过框架叠加实现）
        for frame in [param_frame, progress_frame, log_frame]:
            shadow = ttk.Frame(main_frame, background="#cccccc")
            shadow.place(in_=frame, x=2, y=2, relwidth=1, relheight=1)
            frame.lift(shadow)
    
    def show_tooltip(self, event, text):
        """显示完整路径提示框"""
        if not text:
            return
            
        self.tooltip_label.config(text=text)
        
        # 计算显示位置
        x = event.x_root + 10
        y = event.y_root + 10
        
        # 调整位置避免超出屏幕
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        tooltip_width = self.tooltip_label.winfo_reqwidth()
        tooltip_height = self.tooltip_label.winfo_reqheight()
        
        if x + tooltip_width > screen_width:
            x = event.x_root - tooltip_width - 10
        if y + tooltip_height > screen_height:
            y = event.y_root - tooltip_height - 10
            
        self.tooltip.geometry(f"+{x}+{y}")
        self.tooltip.deiconify()
    
    def hide_tooltip(self, event):
        """隐藏提示框"""
        self.tooltip.withdraw()
    
    def browse_input(self):
        filename = filedialog.askopenfilename(filetypes=[("视频文件", "*.mp4;*.avi;*.mov")])
        if filename:
            self.input_full_path = filename
            self.input_var.set(os.path.basename(filename))  # 只显示文件名
    
    def browse_output(self):
        directory = filedialog.askdirectory()
        if directory:
            self.output_full_path = directory
            # 只显示最后一级目录名
            self.output_var.set(os.path.basename(os.path.normpath(directory)))
    
    def save_config(self):
        # 检查必要参数是否已设置
        if not self.input_full_path:
            messagebox.showerror("错误", "请选择输入视频")
            return
            
        if not self.output_full_path:
            messagebox.showerror("错误", "请选择输出目录")
            return
        
        # 更新参数
        self.params["CUDA_VISIBLE_DEVICES"] = self.cuda_var.get()
        self.params["INPUT_DIR"] = self.input_full_path
        self.params["OUTPUT_DIR"] = self.output_full_path
        self.params["OUT_NUM"] = self.outnum_var.get()
        self.params["CAMREA_MODEL"] = self.camera_var.get()
        self.params["IMAGE_OPSIONS"] = self.image_var.get()
        self.params["FOVIMAGE"] = self.fov_var.get()
        self.params["USE_LOFTR"] = self.loftr_var.get()
        self.params["random_number"] = str(random.randint(1000, 9999))
        
        self.log("配置已保存")
        messagebox.showinfo("提示", "配置已保存")
    
    def log(self, message):
        """向日志区域添加消息，过滤路径信息"""
        self.log_text.config(state=tk.NORMAL)
        
        # 过滤掉路径信息
        filtered_msg = self._filter_path(message)
        
        # 为不同类型的消息添加颜色
        if "错误:" in filtered_msg:
            self.log_text.insert(tk.END, filtered_msg + "\n", "error")
        elif "开始" in filtered_msg and ":" in filtered_msg:
            self.log_text.insert(tk.END, filtered_msg + "\n", "start")
        elif "完成" in filtered_msg:
            self.log_text.insert(tk.END, filtered_msg + "\n", "complete")
        else:
            self.log_text.insert(tk.END, filtered_msg + "\n")
            
        self.log_text.see(tk.END)
        self.log_text.config(state=tk.DISABLED)
        
        # 配置日志文本颜色标签
        self.log_text.tag_config("error", foreground=self.colors["danger"])
        self.log_text.tag_config("start", foreground=self.colors["success"])
        self.log_text.tag_config("complete", foreground=self.colors["primary"])
    
    def _filter_path(self, message):
        """过滤消息中的路径信息"""
        if not message:
            return message
            
        # 正则表达式匹配路径模式
        path_pattern = r'(/[^/\s]+)+'
        # 将路径替换为"[路径]"
        filtered = re.sub(path_pattern, '[路径]', message)
        
        # 替换文件名
        file_pattern = r'[\w]+\.(mp4|avi|jpg|py|txt)'
        filtered = re.sub(file_pattern, '[文件]', filtered)
        
        return filtered
    
    def clear_log(self):
        self.log_text.config(state=tk.NORMAL)
        self.log_text.delete(1.0, tk.END)
        self.log_text.config(state=tk.DISABLED)
    
    def update_step_progress(self, step, value):
        """更新步骤进度"""
        if 0 <= step < len(self.step_labels):
            self.step_labels[step][0]["value"] = value
            self.step_labels[step][1]["text"] = f"{value}%"
            
            # 计算总体进度
            overall = 0
            for i in range(len(self.step_labels)):
                if i < step:
                    overall += 100
                elif i == step:
                    overall += value
            
            overall = int(overall / self.total_steps)
            self.overall_progress["value"] = overall
            self.root.update_idletasks()
    
    def update_status(self, message):
        """更新状态标签"""
        self.progress_label["text"] = message
        self.root.update_idletasks()
    
    def start_processing(self):
        # 检查是否已选择必要的路径
        if not self.input_full_path or not self.output_full_path:
            messagebox.showerror("错误", "请先选择输入视频和输出目录")
            return
    
        if self.processing:
            if self.paused:
                # 继续处理
                self.paused = False
                self.start_btn["state"] = tk.DISABLED
                self.pause_btn["state"] = tk.NORMAL
                self.log("继续处理...")
            return
        
        # 保存当前配置
        self.save_config()
        
        # 开始处理线程
        self.processing = True
        self.paused = False
        self.current_step = 0
        
        # 重置进度条
        self.overall_progress["value"] = 0
        for pb, lbl in self.step_labels:
            pb["value"] = 0
            lbl["text"] = "0%"
        
        # 更新按钮状态
        self.start_btn["state"] = tk.DISABLED
        self.pause_btn["state"] = tk.NORMAL
        self.stop_btn["state"] = tk.NORMAL
        
        # 启动处理线程
        threading.Thread(target=self.process_reconstruction, daemon=True).start()
    
    def pause_processing(self):
        if self.processing and not self.paused:
            self.paused = True
            self.start_btn["state"] = tk.NORMAL
            self.pause_btn["state"] = tk.DISABLED
            self.update_status("已暂停")
            self.log("处理已暂停")
    
    def stop_processing(self):
        if self.processing:
            self.processing = False
            self.paused = False
            
            # 如果有正在运行的子进程，终止它
            if self.process and self.process.poll() is None:
                self.process.terminate()
                self.log("已终止处理进程")
            
            # 更新按钮状态
            self.start_btn["state"] = tk.NORMAL
            self.pause_btn["state"] = tk.DISABLED
            self.stop_btn["state"] = tk.DISABLED
            
            self.update_status("已停止")
    
    def run_command(self, command, step, progress_range=(0, 100)):
        """运行命令并更新进度"""
        start, end = progress_range
        step_size = (end - start) / 100
        
        try:
            self.process = subprocess.Popen(
                command,
                shell=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1
            )
            
            line_count = 0
            for line in self.process.stdout:
                # 检查是否需要暂停或停止
                while self.paused and self.processing:
                    time.sleep(0.1)
                
                if not self.processing:
                    break
                
                # 输出日志（已过滤路径）
                self.log(line.strip())
                
                # 更新进度
                line_count += 1
                current_progress = start + min(line_count * step_size, end - start)
                self.update_step_progress(step, current_progress)
                
                # 特殊处理训练进度
                if "训练进度:" in line:
                    try:
                        progress = int(line.split(":")[1].strip().replace("%", ""))
                        current_progress = start + (end - start) * (progress / 100)
                        self.update_step_progress(step, current_progress)
                    except:
                        pass
        
            # 等待命令完成
            self.process.wait()
            
            if self.process.returncode != 0 and self.processing:
                self.log(f"错误: 命令执行失败，返回代码 {self.process.returncode}")
                self.processing = False
                return False
            
            # 确保进度达到100%
            self.update_step_progress(step, end)
            return True
            
        except Exception as e:
            self.log(f"错误: {str(e)}")
            self.processing = False
            return False
    
    def process_reconstruction(self):
        """执行重建流程"""
        try:
            # 步骤1: 参数检查和初始化
            self.current_step = 0
            self.update_status("参数检查中...")
            self.log("======================================")
            self.log("          配置参数信息                ")
            self.log("======================================")
            self.log(f"全景图处理: {self.params['FOVIMAGE']}")
            self.log(f"输入视频: {os.path.basename(self.params['INPUT_DIR'])}")
            self.log(f"输出目录: {os.path.basename(os.path.normpath(self.params['OUTPUT_DIR']))}")
            self.log(f"输出编号: {self.params['OUT_NUM']}")
            self.log(f"是否使用LOFTR: {self.params['USE_LOFTR']}")
            self.log(f"相机模型: {self.params['CAMREA_MODEL']}")
            self.log(f"图像参数: {self.params['IMAGE_OPSIONS']}")
            self.log(f"随机端口: {self.params['random_number']}")
            self.log(f"CUDA设备: {self.params['CUDA_VISIBLE_DEVICES']}")
            self.log("======================================")
            
            # 检查输入文件是否存在
            if not os.path.exists(self.params["INPUT_DIR"]):
                self.log(f"错误: 输入视频文件不存在")
                self.processing = False
                return
            
            # 创建输出目录
            try:
                os.makedirs(self.params["OUTPUT_DIR"], exist_ok=True)
                self.log(f"输出目录已创建或已存在")
            except Exception as e:
                self.log(f"错误: 无法创建输出目录: {str(e)}")
                self.processing = False
                return
            
            self.update_step_progress(0, 100)
            self.update_status("参数检查完成")
            
            # 等待用户确认（模拟）
            self.log("按任意键继续处理...")
            time.sleep(1)
            
            # 步骤2: 视频抽帧处理
            if not self.processing:
                return
                
            self.current_step = 1
            self.update_status("视频抽帧处理中...")
            
            # 确定抽帧目录
            if self.params["FOVIMAGE"] == "yes":
                v2i_p = f"{self.params['OUTPUT_DIR']}/360images"
            else:
                v2i_p = f"{self.params['OUTPUT_DIR']}/input"
            
            self.log(f"开始视频抽帧处理...")
            
            # 检查抽帧目录是否存在
            if os.path.exists(v2i_p):
                self.log(f"抽帧目录已存在，删除并重新抽帧...")
                try:
                    shutil.rmtree(v2i_p)
                    os.makedirs(v2i_p)
                except Exception as e:
                    self.log(f"错误: 无法删除目录: {str(e)}")
                    self.processing = False
                    return
                
                # 执行ffmpeg抽帧命令
                ffmpeg_cmd = f"ffmpeg -i \"{self.params['INPUT_DIR']}\" -f image2 -r 1 -qscale:v 2 \"{v2i_p}/IMG_%03d.jpg\""
                if not self.run_command(ffmpeg_cmd, 1, (25, 45)):
                    return
            else:
                # 创建目录并执行抽帧
                os.makedirs(v2i_p, exist_ok=True)
                ffmpeg_cmd = f"ffmpeg -i \"{self.params['INPUT_DIR']}\" -f image2 -r 1 -qscale:v 2 \"{v2i_p}/IMG_%03d.jpg\""
                if not self.run_command(ffmpeg_cmd, 1, (25, 45)):
                    return
            
            self.log("视频抽帧处理完成")
            self.update_status("视频抽帧处理完成")
            
            # 步骤3: 全景图转换处理
            if not self.processing:
                return
                
            self.current_step = 2
            self.update_status("全景图转换处理中...")
            
            if self.params["FOVIMAGE"] == "yes":
                input_dir = f"{self.params['OUTPUT_DIR']}/input"
                self.log("开始全景图转换...")
                
                if os.path.exists(input_dir):
                    self.log(f"输入目录已存在，删除并重新转换...")
                    try:
                        shutil.rmtree(input_dir)
                        os.makedirs(input_dir)
                    except Exception as e:
                        self.log(f"错误: 无法删除目录: {str(e)}")
                        self.processing = False
                        return
                
                # 执行全景图转换命令
                pano_cmd = f"/mnt/tzn/cubeMap/build/panorama2CubeMap \"{self.params['OUTPUT_DIR']}/360images/\" \"{input_dir}/\""
                if not self.run_command(pano_cmd, 2, (50, 70)):
                    return
            else:
                self.log("跳过全景图转换步骤")
                self.update_step_progress(2, 100)
            
            self.log("全景图转换处理完成")
            self.update_status("全景图转换处理完成")
            
            # 步骤4: 高斯重建处理
            if not self.processing:
                return
                
            self.current_step = 3
            self.update_status("高斯重建处理中...")
            
            self.log("开始3D高斯重建...")
            gs_output_dir = f"{self.params['OUTPUT_DIR']}/output/{self.params['OUT_NUM']}"
            
            # 创建重建输出目录
            try:
                os.makedirs(gs_output_dir, exist_ok=True)
                self.log(f"重建输出目录已创建")
            except Exception as e:
                self.log(f"错误: 无法创建重建输出目录: {str(e)}")
                self.processing = False
                return
            
            # 处理LOFTR参数
            no_loftr = "--noloftr" if self.params["USE_LOFTR"] == "no" else ""
            
            # 执行convert.py
            self.log("运行转换脚本...")
            convert_cmd = f"CUDA_VISIBLE_DEVICES={self.params['CUDA_VISIBLE_DEVICES']} python /home/btl/桌面/CF-3DGS/convert.py -s \"{self.params['OUTPUT_DIR']}\" {no_loftr}"
            if not self.run_command(convert_cmd, 3, (75, 85)):
                return
            
            # 执行train.py
            self.log("运行训练脚本...")
            train_cmd = (f"CUDA_VISIBLE_DEVICES={self.params['CUDA_VISIBLE_DEVICES']} python /home/btl/桌面/CF-3DGS/train.py "
                       f"-s \"{self.params['OUTPUT_DIR']}\" "
                       f"-m \"{gs_output_dir}\" "
                       f"--port {self.params['random_number']} "
                       f"--save_iterations 30000 "
                       f"--camera_model {self.params['CAMREA_MODEL']} "
                       f"--image_options {self.params['IMAGE_OPSIONS']}")
            
            if not self.run_command(train_cmd, 3, (85, 100)):
                return
            
            # 完成处理
            self.log("======================================")
            self.log("所有处理已完成！")
            self.log(f"最终输出目录: {os.path.basename(os.path.normpath(gs_output_dir))}")
            self.log("======================================")
            
            self.update_status("处理已完成")
            
        except Exception as e:
            self.log(f"处理过程中发生错误: {str(e)}")
            self.update_status("处理出错")
        finally:
            # 重置处理状态
            self.processing = False
            self.paused = False
            
            # 更新按钮状态
            self.start_btn["state"] = tk.NORMAL
            self.pause_btn["state"] = tk.DISABLED
            self.stop_btn["state"] = tk.DISABLED

if __name__ == "__main__":
    root = tk.Tk()
    app = ReconstructionGUI(root)
    root.mainloop()
