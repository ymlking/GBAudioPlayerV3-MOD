#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 编译命令: pyinstaller --noconsole --onefile --name "Game Boy 音频编译器（不兼容GBA）" "Game Boy 音频编译器（不兼容GBA）.py"
# 运行要求：将 toolchain 和 src 文件夹放在与 exe 相同的目录下

import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import subprocess
import os
import sys
import threading
import math
from pathlib import Path
import shlex
import shutil
import re

def get_base_path():
    """获取可执行文件或脚本所在目录的绝对路径"""
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    else:
        return os.path.dirname(os.path.abspath(__file__))

class GBAudioCompilerGUI:
    def __init__(self, root):
        self.root = root
        self.root.title("Game Boy 音频编译器（不兼容GBA）")
        self.root.geometry("640x480")
        
        try:
            self.root.iconbitmap("icon.ico")
        except:
            pass
        
        self.source_file = tk.StringVar()
        self.gbsystem = tk.StringVar(value="gb")
        self.playback = tk.StringVar(value="hq")
        self.channels = tk.StringVar(value="stereo")
        # [新增] 单声道模式的变量
        self.mono_mode = tk.StringVar(value="复合单声道")
        self.romsize = tk.StringVar(value="8")
        self.clean_after_compile = tk.BooleanVar(value=True)
        
        self.base_dir = get_base_path()
        toolchain_dir = os.path.join(self.base_dir, "toolchain")
        
        self.encoder_path = os.path.join(toolchain_dir, "encoder.exe")
        self.rgbasm_path = os.path.join(toolchain_dir, "rgbasm.exe")
        self.rgblink_path = os.path.join(toolchain_dir, "rgblink.exe")
        self.rgbfix_path = os.path.join(toolchain_dir, "rgbfix.exe")
        self.ffmpeg_path = os.path.join(toolchain_dir, "ffmpeg.exe")
        self.ffprobe_path = os.path.join(toolchain_dir, "ffprobe.exe")
        
        self.src_dir = os.path.join(self.base_dir, "src")
        
        self.create_widgets()
        self.check_tools()
    
    def create_widgets(self):
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        row = 0
        
        title_label = tk.Label(main_frame, text="Game Boy 音频编译器（不兼容GBA）", font=("宋体", 14, "bold"))
        title_label.grid(row=row, column=0, columnspan=3, pady=(0, 10))
        row += 1
        
        tk.Label(main_frame, text="源音频文件:", font=("宋体", 10)).grid(row=row, column=0, sticky=tk.W, pady=5)
        source_entry = tk.Entry(main_frame, textvariable=self.source_file, width=40, font=("宋体", 10))
        source_entry.grid(row=row, column=1, sticky=(tk.W, tk.E), pady=5, padx=(5, 0))
        ttk.Button(main_frame, text="浏览...", command=self.browse_source).grid(row=row, column=2, padx=(5, 0))
        row += 1
        
        tk.Label(main_frame, text="目标系统:", font=("宋体", 10)).grid(row=row, column=0, sticky=tk.W, pady=5)
        system_frame = ttk.Frame(main_frame)
        system_frame.grid(row=row, column=1, sticky=tk.W, pady=5)
        tk.Radiobutton(system_frame, text="Game Boy", variable=self.gbsystem, value="gb", font=("宋体", 10)).pack(side=tk.LEFT, padx=5)
        tk.Radiobutton(system_frame, text="Game Boy Color", variable=self.gbsystem, value="gbc", font=("宋体", 10)).pack(side=tk.LEFT, padx=5)
        row += 1
        
        tk.Label(main_frame, text="播放质量:", font=("宋体", 10)).grid(row=row, column=0, sticky=tk.W, pady=5)
        quality_frame = ttk.Frame(main_frame)
        quality_frame.grid(row=row, column=1, sticky=tk.W, pady=5)
        tk.Radiobutton(quality_frame, text="标准", variable=self.playback, value="leg", font=("宋体", 10)).pack(side=tk.LEFT, padx=5)
        tk.Radiobutton(quality_frame, text="高质量", variable=self.playback, value="hq", font=("宋体", 10)).pack(side=tk.LEFT, padx=5)
        tk.Radiobutton(quality_frame, text="超高质量", variable=self.playback, value="shq", font=("宋体", 10)).pack(side=tk.LEFT, padx=5)
        row += 1
        
        # =====================================================================
        # [修改点] 声道选项行 UI 调整
        # =====================================================================
        tk.Label(main_frame, text="声道:", font=("宋体", 10)).grid(row=row, column=0, sticky=tk.W, pady=5)
        channel_frame = ttk.Frame(main_frame)
        channel_frame.grid(row=row, column=1, sticky=tk.W, pady=5)
        
        tk.Radiobutton(channel_frame, text="单声道", variable=self.channels, value="mono", font=("宋体", 10), command=self.update_channel_state).pack(side=tk.LEFT, padx=(5, 2))
        
        self.combo_mono_mode = ttk.Combobox(channel_frame, textvariable=self.mono_mode, values=["复合单声道", "仅左声道", "仅右声道"], width=10, state="disabled")
        # pady=(0, 3) 意思是：上边距为0，下边距为3像素。你可以把 3 改成你觉得合适的数字来微调。
        self.combo_mono_mode.pack(side=tk.LEFT, padx=(0, 15), pady=(0, 3))
        
        tk.Radiobutton(channel_frame, text="立体声", variable=self.channels, value="stereo", font=("宋体", 10), command=self.update_channel_state).pack(side=tk.LEFT, padx=5)
        # =====================================================================
        
        row += 1
        
        tk.Label(main_frame, text="ROM大小 (Mbit):", font=("宋体", 10)).grid(row=row, column=0, sticky=tk.W, pady=5)
        size_frame = ttk.Frame(main_frame)
        size_frame.grid(row=row, column=1, sticky=tk.W, pady=5)
        
        for size in ["1", "2", "4", "8"]:
            tk.Radiobutton(size_frame, text=size, variable=self.romsize, value=size, font=("宋体", 10)).pack(side=tk.LEFT, padx=5)
        
        tk.Checkbutton(size_frame, text="编译完成清理output文件夹", 
                       variable=self.clean_after_compile, font=("宋体", 10)).pack(side=tk.LEFT, padx=(20, 5))
        row += 1
        
        button_frame = ttk.Frame(main_frame)
        button_frame.grid(row=row, column=0, columnspan=3, pady=10)
        row += 1
        
        ttk.Button(button_frame, text="开始编译", command=self.start_compilation, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="检查工具", command=self.check_tools, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="清理输出", command=self.clean_output, width=15).pack(side=tk.LEFT, padx=5)
        ttk.Button(button_frame, text="退出", command=self.root.quit, width=15).pack(side=tk.LEFT, padx=5)
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(main_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        row += 1
        
        tk.Label(main_frame, text="编译日志:", font=("宋体", 10)).grid(row=row, column=0, sticky=tk.W, pady=(10, 5))
        row += 1
        
        self.log_text = scrolledtext.ScrolledText(main_frame, width=70, height=12, wrap=tk.WORD, font=("宋体", 10))
        self.log_text.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        
        main_frame.rowconfigure(row, weight=1)
        
        # 初始化菜单状态
        self.update_channel_state()
        
    # [新增] 联动逻辑控制方法
    def update_channel_state(self):
        if self.channels.get() == "mono":
            self.combo_mono_mode.config(state="readonly")
        else:
            self.combo_mono_mode.config(state="disabled")
    
    def browse_source(self):
        filetypes = [
            ("音频文件", "*.mp3 *.wav *.flac *.ogg *.m4a *.aac"),
            ("所有文件", "*.*")
        ]
        filename = filedialog.askopenfilename(title="选择源音频文件", filetypes=filetypes)
        if filename:
            display_filename = filename.replace('/', '\\')
            self.source_file.set(display_filename)
    
    def safe_path(self, path):
        if not path:
            return ""
        path_str = str(path).strip('"')
        if ' ' in path_str or any(ord(c) > 127 for c in path_str) or path_str.lower().endswith('.exe'):
            if not os.path.isabs(path_str):
                path_str = os.path.abspath(path_str)
            return f'"{path_str}"'
        return path_str
    
    def run_command(self, cmd, cwd=None, capture_output=False):
        self.log(f"执行命令: {cmd}")
        try:
            process = subprocess.Popen(
                cmd,
                shell=True,
                stdout=subprocess.PIPE if capture_output else None,
                stderr=subprocess.STDOUT if capture_output else None,
                cwd=cwd,
                universal_newlines=True,
                encoding='utf-8',
                errors='replace'
            )
            
            output_lines = []
            if capture_output:
                while True:
                    output = process.stdout.readline()
                    if output == '' and process.poll() is not None:
                        break
                    if output:
                        output_lines.append(output.strip())
                        self.log(output.strip())
            else:
                process.wait()
            
            return process.poll(), "\n".join(output_lines) if capture_output else ""
        except Exception as e:
            self.log(f"命令执行失败: {str(e)}")
            return -1, str(e)
    
    def check_tools(self):
        self.log("=" * 50)
        self.log("检查工具可用性...")
        tools = [
            ("编码器", self.encoder_path),
            ("ffmpeg", self.ffmpeg_path),
            ("rgbasm", self.rgbasm_path),
            ("rgblink", self.rgblink_path),
            ("rgbfix", self.rgbfix_path),
        ]
        for tool_name, tool_path in tools:
            if not tool_path:
                self.log(f"✗ {tool_name}: 未指定路径")
                continue
            if os.path.exists(tool_path):
                self.log(f"✓ {tool_name}: 找到 ({tool_path})")
            else:
                self.log(f"✗ {tool_name}: 未找到 ({tool_path})")
        self.log("=" * 50)
    
    def update_progress(self, value, message=None):
        self.progress_var.set(value)
        if message:
            self.log(message)
        self.root.update_idletasks()
    
    def calculate_parameters(self, source_file, duration):
        self.update_progress(5, "计算音频参数...")
        if self.gbsystem.get() == "gbc":
            TIM_BASE = 524288
            speed = "ds"
            fixer = '-C -v -t "GBAP3GBC" -m 0x19 -p 0'
        else:
            TIM_BASE = 262144
            speed = "ss"
            fixer = '-v -t "GBAP3DMG" -m 0x19 -p 0'
        
        if self.channels.get() == "mono":
            AUD_CHANNELS = 1
        else:
            AUD_CHANNELS = 2
        
        playback = self.playback.get()
        if playback == "shq":
            pcm_fmt = "s16le"
            aud_codec = "pcm_s16le"
            BANKSAMPLES = 8192 if AUD_CHANNELS == 1 else 5461
        elif playback == "hq":
            pcm_fmt = "u8"
            aud_codec = "pcm_u8"
            BANKSAMPLES = 16384 if AUD_CHANNELS == 1 else 8192
        else:
            pcm_fmt = "u8"
            aud_codec = "pcm_u8"
            BANKSAMPLES = 32768 if AUD_CHANNELS == 1 else 16384
        
        romsize = self.romsize.get()
        if romsize == "1": BANKS = 63
        elif romsize == "2": BANKS = 127
        elif romsize == "4": BANKS = 255
        else: BANKS = 511
        
        duration = float(duration) + 1.0
        self.log(f"音频时长: {duration:.1f} 秒")
        
        samples_per_rom = BANKSAMPLES * BANKS
        raw_samplerate = samples_per_rom / duration
        
        div = int((TIM_BASE / raw_samplerate) + 1)
            
        # ========================================================
        # 按照 Makefile 原始逻辑限制 div 参数
        # ========================================================
        if playback == "shq":
            div = max(div, 16) if AUD_CHANNELS == 2 else max(div, 14)
        else:
            div = max(div, 12)
        # ========================================================
        
        samplerate = int(TIM_BASE / div)
        asm_source = f"{speed}_{playback}_{self.channels.get()}"
        
        return {
            "TIM_BASE": TIM_BASE,
            "speed": speed,
            "fixer": fixer,
            "AUD_CHANNELS": AUD_CHANNELS,
            "playback": playback,
            "pcm_fmt": pcm_fmt,
            "aud_codec": aud_codec,
            "BANKSAMPLES": BANKSAMPLES,
            "BANKS": BANKS,
            "duration": duration,
            "samples_per_rom": samples_per_rom,
            "raw_samplerate": raw_samplerate,
            "div": div,
            "samplerate": samplerate,
            "asm_source": asm_source,
            "asm_file": os.path.join(self.src_dir, f"{asm_source}.asm"),
            "timer_init_file": os.path.join(self.src_dir, "timer_init.asm")
        }
    
    def get_audio_duration(self, source_file):
        source_file_display = source_file.replace('/', '\\')
        self.log(f"分析音频文件: {source_file_display}")
        safe_source = self.safe_path(source_file)
        
        # 改为使用 ffmpeg
        ffmpeg_cmd = self.safe_path(self.ffmpeg_path) if self.ffmpeg_path and os.path.exists(self.ffmpeg_path) else "ffmpeg"
        cmd = f'{ffmpeg_cmd} -hide_banner -i {safe_source}'
        
        try:
            # capture_output=True 内部已经合并了 stderr 和 stdout
            returncode, output = self.run_command(cmd, capture_output=True)
            
            # 使用正则提取时长信息
            match = re.search(r"Duration:\s*(\d{2}):(\d{2}):(\d+(?:\.\d+)?)", output or "")
            if match:
                h, m, s = match.groups()
                duration = int(h) * 3600 + int(m) * 60 + float(s)
                self.log(f"音频时长: {duration:.2f} 秒")
                return duration
            else:
                self.log("获取音频时长失败，尝试使用默认值30秒")
                return 30.0
                
        except Exception as e:
            self.log(f"获取音频时长异常: {str(e)}")
            return 30.0
    
    def compile_audio(self):
        try:
            source_file = self.source_file.get()
            source_file_internal = source_file.replace('\\', '/')
            if not source_file_internal or not os.path.exists(source_file_internal):
                self.root.after(0, lambda: messagebox.showerror("错误", "请选择有效的源音频文件"))
                return
            
            if not os.path.exists(self.encoder_path):
                self.root.after(0, lambda: messagebox.showerror("错误", "找不到编码器"))
                return
            
            self.update_progress(10, "分析音频文件...")
            duration = self.get_audio_duration(source_file_internal)
            if duration is None: return
            
            params = self.calculate_parameters(source_file_internal, duration)
            
            output_dir = "output"
            build_dir = os.path.join(output_dir, "build")
            source_name = os.path.splitext(os.path.basename(source_file_internal))[0]
            source_out_dir = os.path.join(output_dir, source_name)
            
            for dir_path in [output_dir, build_dir, source_out_dir]:
                os.makedirs(dir_path, exist_ok=True)
            
            self.update_progress(15, "准备输出目录...")
            for dir_path in [source_out_dir, build_dir]:
                for file in os.listdir(dir_path):
                    try: os.remove(os.path.join(dir_path, file))
                    except: pass
            
            self.update_progress(20, "步骤1: 提取PCM音频...")
            ffmpeg_cmd = self.safe_path(self.ffmpeg_path) if self.ffmpeg_path and os.path.exists(self.ffmpeg_path) else "ffmpeg"
            safe_source = self.safe_path(source_file_internal)
            audio_raw = os.path.join(source_out_dir, "audio.raw")
            safe_audio_raw = self.safe_path(audio_raw)
            
            # =========================================================================
            # [新增] 根据声道的选项应用分离滤镜
            # =========================================================================
            af_cmd = ""
            if params["AUD_CHANNELS"] == 1:
                mode = self.mono_mode.get()
                if mode == "仅左声道":
                    af_cmd = '-filter:a "pan=mono|c0=FL" '
                elif mode == "仅右声道":
                    af_cmd = '-filter:a "pan=mono|c0=FR" '

            extract_cmd = (f'{ffmpeg_cmd} -loglevel warning -stats -hide_banner '
                          f'-i {safe_source} {af_cmd}-f {params["pcm_fmt"]} -acodec {params["aud_codec"]} '
                          f'-ar {params["samplerate"]} -ac {params["AUD_CHANNELS"]} '
                          f'{safe_audio_raw}')
            # =========================================================================
            
            returncode, _ = self.run_command(extract_cmd)
            if returncode != 0:
                self.root.after(0, lambda: messagebox.showerror("错误", "音频提取失败"))
                return
            
            self.update_progress(50, "步骤2: 编码音频...")
            safe_encoder = self.safe_path(self.encoder_path)
            encode_cmd = f'{safe_encoder} "{source_name}" {params["playback"]} {params["AUD_CHANNELS"]} {params["div"]}'
            
            returncode, output = self.run_command(encode_cmd, cwd=build_dir, capture_output=True)
            if returncode != 0:
                self.root.after(0, lambda: messagebox.showerror("错误", "音频编码失败"))
                return
            
            encoded_audio = os.path.join(source_out_dir, "audio_encoded.raw")
            div_asm = os.path.join(build_dir, "div.asm")
            
            if not os.path.exists(div_asm):
                with open(div_asm, 'w') as f:
                    f.write(f'DIV equ {params["div"]}\n')
            
            encoded_files = [f for f in os.listdir(build_dir) if f.endswith('.raw')]
            if encoded_files:
                shutil.move(os.path.join(build_dir, encoded_files[0]), encoded_audio)
            else:
                for possible in ["audio_encoded.raw", f"{source_name}_encoded.raw", "encoded.raw"]:
                    p_path = os.path.join(build_dir, possible)
                    if os.path.exists(p_path):
                        shutil.move(p_path, encoded_audio)
                        break

            # =========================================================================
            # [动态注入一：安全截断超长音频 + 计算 AUDIO_END_BANK]
            # =========================================================================
            max_audio_bytes = params["BANKS"] * 16384
            audio_end_bank = params["BANKS"] + 1
            if os.path.exists(encoded_audio):
                encoded_size = os.path.getsize(encoded_audio)
                if encoded_size > max_audio_bytes:
                    self.log(f"[警告] 音频超出上限 ({encoded_size} > {max_audio_bytes} 字节)，已自动截断防止回绕进 Bank 0")
                    with open(encoded_audio, 'r+b') as f:
                        f.truncate(max_audio_bytes)
                    encoded_size = max_audio_bytes
                actual_banks = math.ceil(encoded_size / 16384)
                audio_end_bank = min(actual_banks + 1, params["BANKS"] + 1)
                self.log(f"编码后音频实际大小: {encoded_size} 字节 (占用 {actual_banks} Banks)")
            self.log(f"动态注入汇编常量 AUDIO_END_BANK: {audio_end_bank}")
            
            # =========================================================================
            # [动态注入二：修改并生成带时长显示的 display 文件]
            # =========================================================================
            real_duration = max(0, params["duration"] - 1.0)
            m, s = divmod(int(real_duration), 60)
            duration_str = f"{m:02d}:{s:02d}"
            
            display_filename = "display_gbc.asm" if self.gbsystem.get() == "gbc" else "display_gb.asm"
            src_display_path = os.path.join(self.src_dir, display_filename)
            build_display_path = os.path.join(build_dir, display_filename)
            
            if os.path.exists(src_display_path):
                with open(src_display_path, 'r', encoding='utf-8') as f:
                    disp_content = f.read()
                disp_content = disp_content.replace("XX:XX", duration_str)
                with open(build_display_path, 'w', encoding='utf-8') as f:
                    f.write(disp_content)
                self.log(f"已动态生成静态时长显示界面: {duration_str}")
            # =========================================================================

            self.update_progress(70, "步骤3: 准备汇编文件...")
            asm_source_file = params["asm_file"]
            timer_init_file = params["timer_init_file"]
            
            if not os.path.exists(asm_source_file) or not os.path.exists(timer_init_file):
                self.log("源ASM文件缺失，请检查 src 目录。")
                
            main_asm = os.path.join(build_dir, f'{params["asm_source"]}.asm')
            try:
                with open(main_asm, 'w', encoding='utf-8') as outfile:
                    with open(asm_source_file, 'r', encoding='utf-8') as infile:
                        asm_content = infile.read()
                        
                        # [动态注入三：修改 INCLUDE 路径] 
                        build_display_posix = build_display_path.replace('\\', '/')
                        asm_content = re.sub(r'INCLUDE\s+"src[\\\\/]+display_gb(c)?\.asm"', f'INCLUDE "{build_display_posix}"', asm_content)
                        
                        outfile.write(asm_content)
                        
                    with open(div_asm, 'r', encoding='utf-8') as infile: outfile.write("\n" + infile.read())
                    if os.path.exists(timer_init_file):
                        with open(timer_init_file, 'r', encoding='utf-8') as infile: outfile.write("\n" + infile.read())
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("错误", f"合并汇编失败: {str(e)}"))
                return
            
            self.update_progress(80, "步骤4: 汇编ROM...")
            main_rom_in = os.path.join(build_dir, f'audio.{self.gbsystem.get()}')
            main_rom_in_obj = main_rom_in + '.o'
            
            safe_rgbasm = self.safe_path(self.rgbasm_path) if os.path.exists(self.rgbasm_path) else "rgbasm"
            safe_rgblink = self.safe_path(self.rgblink_path) if os.path.exists(self.rgblink_path) else "rgblink"
            safe_main_asm = self.safe_path(main_asm)
            
            asm_cmd = f'{safe_rgbasm} -DAUDIO_END_BANK={audio_end_bank} -o "{main_rom_in_obj}" "{safe_main_asm}"'
            returncode, _ = self.run_command(asm_cmd)
            
            if returncode == 0:
                link_cmd = f'{safe_rgblink} -o "{main_rom_in}" "{main_rom_in_obj}"'
                self.run_command(link_cmd)
            else:
                self.log("汇编失败，中断操作")
                return
            
            self.update_progress(90, "步骤5: 创建最终ROM...")
            main_rom_out = os.path.join(source_out_dir, f'{source_name}.{self.gbsystem.get()}')
            try:
                with open(main_rom_out, 'wb') as outfile:
                    with open(main_rom_in, 'rb') as infile: outfile.write(infile.read())
                    if os.path.exists(encoded_audio):
                        with open(encoded_audio, 'rb') as infile: outfile.write(infile.read())
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("错误", f"合并ROM失败: {str(e)}"))
                return
            
            self.update_progress(95, "步骤6: 修复ROM头...")
            if os.path.exists(self.rgbfix_path):
                safe_rgbfix = self.safe_path(self.rgbfix_path)
                fix_cmd = f'{safe_rgbfix} {params["fixer"]} "{main_rom_out}"'
                self.run_command(fix_cmd)
            
            root_dest = os.path.join(self.base_dir, f"{source_name}.{self.gbsystem.get()}")
            try:
                shutil.copy2(main_rom_out, root_dest)
            except Exception as e:
                self.log(f"复制失败: {str(e)}")
            
            self.update_progress(100, "编译完成!")
            if self.clean_after_compile.get():
                self.clean_output()
                
            self.root.after(0, lambda: messagebox.showinfo("成功", f"编译完成!\n输出文件: {root_dest.replace('/', '\\')}"))
            
        except Exception as e:
            self.log(f"编译过程中出现错误: {str(e)}")
            self.root.after(0, lambda: messagebox.showerror("错误", f"编译失败: {str(e)}"))
    
    def start_compilation(self):
        for widget in self.root.winfo_children():
            if isinstance(widget, ttk.Button) and widget.cget("text") == "开始编译":
                widget.config(state='disabled')
        self.progress_var.set(0)
        self.log_text.delete(1.0, tk.END)
        thread = threading.Thread(target=self.compile_audio)
        thread.daemon = True
        thread.start()
        def reenable_button():
            thread.join(timeout=300)
            for widget in self.root.winfo_children():
                if isinstance(widget, ttk.Button) and widget.cget("text") == "开始编译":
                    widget.config(state='normal')
        monitor_thread = threading.Thread(target=reenable_button)
        monitor_thread.daemon = True
        monitor_thread.start()
    
    def clean_output(self):
        output_dir = "output"
        if not os.path.exists(output_dir):
            os.makedirs(output_dir, exist_ok=True)
            return
            
        try:
            # 仅清空内部文件和文件夹，保留 output 文件夹本体
            for item in os.listdir(output_dir):
                item_path = os.path.join(output_dir, item)
                if os.path.isfile(item_path):
                    os.remove(item_path)
                elif os.path.isdir(item_path):
                    shutil.rmtree(item_path)
        except Exception as e:
            self.log(f"清理失败: {str(e)}")
    
    def log(self, message):
        self.log_text.insert(tk.END, f"{message.replace('/', '\\')}\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()

def main():
    root = tk.Tk()
    app = GBAudioCompilerGUI(root)
    root.mainloop()

if __name__ == "__main__":
    main()