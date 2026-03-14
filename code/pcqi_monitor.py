#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
PCQI 实时监控程序 (Windows GUI)
紫菜气候质量指数监控系统

使用tkinter构建GUI界面，支持:
1. 单点计算：输入气象参数，实时计算PCQI
2. 批量处理：读取CSV文件批量计算
3. 历史记录：保存计算历史

作者: 研究团队
日期: 2026年3月
打包: pyinstaller --onefile --windowed --name PCQI_Monitor pcqi_monitor.py
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import csv
import os
import math
from datetime import datetime

# ============================================================
# 核心计算函数（不依赖第三方库）
# ============================================================

# 历史数据均值和标准差（2013-2023，来自StandardScaler）
SCALER = {
    'T_avg':   {'mean': 15.033722906927329, 'std': 0.6707732936044088},
    'T_min':   {'mean': 12.184251108008015, 'std': 0.7053868710877089},
    'T_range': {'mean': 6.722162643985849,  'std': 0.4432882558219624},
    'yield':   {'mean': 3.855745454159155,  'std': 0.8474455998627487},
}

# PCQI标准化参数（历史单产范围）
YIELD_MIN = 2.102   # 历史最低单产（吨/公顷）
YIELD_MAX = 5.383   # 历史最高单产（吨/公顷）

# 等级划分
GRADES = [
    (80, 100, "优秀", "Excellent", "#27ae60"),
    (60,  80, "良好", "Good",      "#2980b9"),
    (40,  60, "中等", "Fair",      "#f39c12"),
    (20,  40, "较差", "Poor",      "#e67e22"),
    ( 0,  20, "很差", "Very Poor", "#c0392b"),
]


def calculate_yield(T_avg, T_min, T_range):
    """使用符号回归公式预测单产"""
    x0 = (T_avg   - SCALER['T_avg']['mean'])   / SCALER['T_avg']['std']
    x1 = (T_min   - SCALER['T_min']['mean'])   / SCALER['T_min']['std']
    x3 = (T_range - SCALER['T_range']['mean']) / SCALER['T_range']['std']

    denominator = -x1 + x3
    if abs(denominator) < 1e-10:
        denominator = 1e-10

    y_scaled = (x1
                + (-x1 * math.exp(x3)
                   - 2.2813344
                   - 1.6938994 * (0.04848279 - x0) / denominator)
                * 0.09389913)

    yield_val = y_scaled * SCALER['yield']['std'] + SCALER['yield']['mean']
    return yield_val


def yield_to_pcqi(yield_val):
    val = (yield_val - YIELD_MIN) / (YIELD_MAX - YIELD_MIN) * 100
    return max(0.0, min(100.0, val))


def get_grade(pcqi):
    for lo, hi, zh, en, color in GRADES:
        if pcqi >= lo:
            return zh, en, color
    return "很差", "Very Poor", "#c0392b"


# ============================================================
# GUI 主程序
# ============================================================

class PCQIApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("PCQI 紫菜气候质量指数监控系统 v1.0")
        self.geometry("780x620")
        self.resizable(True, True)
        self.configure(bg="#f5f6fa")

        # 历史记录列表
        self.history = []

        self._build_ui()

    # ----------------------------------------------------------
    # 界面构建
    # ----------------------------------------------------------
    def _build_ui(self):
        # 顶部标题
        header = tk.Frame(self, bg="#2c3e50", height=56)
        header.pack(fill="x")
        tk.Label(header, text="紫菜气候质量指数监控系统  PCQI Monitor",
                 font=("Microsoft YaHei", 15, "bold"),
                 fg="white", bg="#2c3e50").pack(pady=12)

        # Notebook（标签页）
        style = ttk.Style(self)
        style.configure("TNotebook.Tab", font=("Microsoft YaHei", 11), padding=[14, 6])
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=12, pady=10)

        # 三个页面
        self.tab_single = tk.Frame(nb, bg="#f5f6fa")
        self.tab_batch  = tk.Frame(nb, bg="#f5f6fa")
        self.tab_hist   = tk.Frame(nb, bg="#f5f6fa")

        nb.add(self.tab_single, text="  单点计算  ")
        nb.add(self.tab_batch,  text="  批量处理  ")
        nb.add(self.tab_hist,   text="  历史记录  ")

        self._build_single_tab()
        self._build_batch_tab()
        self._build_hist_tab()

    # ---------- 单点计算 ----------
    def _build_single_tab(self):
        f = self.tab_single
        pad = {"padx": 20, "pady": 8}

        # 输入区
        input_frame = tk.LabelFrame(f, text=" 输入气象参数 ",
                                    font=("Microsoft YaHei", 11, "bold"),
                                    bg="#f5f6fa", fg="#2c3e50", bd=2)
        input_frame.pack(fill="x", **pad)

        fields = [
            ("平均气温 (T_avg, °C)",   "14.73", "T_avg"),
            ("平均最低气温 (T_min, °C)", "11.94", "T_min"),
            ("平均日温差 (T_range, °C)", "6.55",  "T_range"),
        ]
        self.entries = {}
        for label, default, key in fields:
            row = tk.Frame(input_frame, bg="#f5f6fa")
            row.pack(fill="x", padx=16, pady=6)
            tk.Label(row, text=label, width=26, anchor="w",
                     font=("Microsoft YaHei", 11), bg="#f5f6fa").pack(side="left")
            e = tk.Entry(row, font=("Consolas", 12), width=14,
                         relief="solid", bd=1)
            e.insert(0, default)
            e.pack(side="left", padx=8)
            self.entries[key] = e

        # 计算按钮
        tk.Button(f, text="  计 算 PCQI  ",
                  font=("Microsoft YaHei", 12, "bold"),
                  bg="#2980b9", fg="white", activebackground="#1a6699",
                  relief="flat", cursor="hand2", height=2,
                  command=self._calc_single).pack(pady=10)

        # 结果区
        result_frame = tk.LabelFrame(f, text=" 计算结果 ",
                                     font=("Microsoft YaHei", 11, "bold"),
                                     bg="#f5f6fa", fg="#2c3e50", bd=2)
        result_frame.pack(fill="x", **pad)

        self.lbl_yield = tk.Label(result_frame, text="预测单产: —",
                                  font=("Microsoft YaHei", 12), bg="#f5f6fa")
        self.lbl_yield.pack(anchor="w", padx=16, pady=4)

        self.lbl_pcqi = tk.Label(result_frame, text="PCQI 指数: —",
                                 font=("Microsoft YaHei", 16, "bold"), bg="#f5f6fa")
        self.lbl_pcqi.pack(anchor="w", padx=16, pady=4)

        self.lbl_grade = tk.Label(result_frame, text="质量等级: —",
                                  font=("Microsoft YaHei", 14, "bold"), bg="#f5f6fa")
        self.lbl_grade.pack(anchor="w", padx=16, pady=(0, 12))

        # 等级说明
        legend = tk.LabelFrame(f, text=" 等级说明 ",
                               font=("Microsoft YaHei", 10, "bold"),
                               bg="#f5f6fa", fg="#2c3e50", bd=2)
        legend.pack(fill="x", padx=20, pady=(0, 10))
        legend_row = tk.Frame(legend, bg="#f5f6fa")
        legend_row.pack(padx=12, pady=6)
        for lo, hi, zh, en, color in reversed(GRADES):
            item = tk.Frame(legend_row, bg=color, bd=0)
            item.pack(side="left", padx=4)
            tk.Label(item, text=f" {zh} {lo}-{hi} ",
                     font=("Microsoft YaHei", 9), fg="white", bg=color).pack()

    # ---------- 批量处理 ----------
    def _build_batch_tab(self):
        f = self.tab_batch
        pad = {"padx": 20, "pady": 8}

        # 说明
        tk.Label(f, text="请选择包含「平均气温」「平均最低气温」「平均日温差」列的 CSV 文件",
                 font=("Microsoft YaHei", 10), bg="#f5f6fa", fg="#555").pack(pady=(16, 4))

        # 文件选择
        file_row = tk.Frame(f, bg="#f5f6fa")
        file_row.pack(fill="x", padx=20, pady=6)
        self.batch_path_var = tk.StringVar(value="（未选择文件）")
        tk.Label(file_row, textvariable=self.batch_path_var,
                 font=("Consolas", 10), bg="#f5f6fa", fg="#333",
                 anchor="w", width=60).pack(side="left")
        tk.Button(file_row, text="浏览…",
                  font=("Microsoft YaHei", 10),
                  bg="#2980b9", fg="white", relief="flat", cursor="hand2",
                  command=self._browse_file).pack(side="left", padx=8)

        # 执行按钮
        tk.Button(f, text="  批量计算并导出结果  ",
                  font=("Microsoft YaHei", 12, "bold"),
                  bg="#27ae60", fg="white", activebackground="#1e8449",
                  relief="flat", cursor="hand2", height=2,
                  command=self._calc_batch).pack(pady=10)

        # 结果预览
        preview_frame = tk.LabelFrame(f, text=" 结果预览（前20行）",
                                      font=("Microsoft YaHei", 10, "bold"),
                                      bg="#f5f6fa", fg="#2c3e50", bd=2)
        preview_frame.pack(fill="both", expand=True, padx=20, pady=(0, 10))

        cols = ("年份/序号", "平均气温", "平均最低气温", "平均日温差", "预测单产", "PCQI", "等级")
        self.batch_tree = ttk.Treeview(preview_frame, columns=cols,
                                       show="headings", height=10)
        for col in cols:
            self.batch_tree.heading(col, text=col)
            self.batch_tree.column(col, width=100, anchor="center")
        self.batch_tree.pack(side="left", fill="both", expand=True)
        sb = ttk.Scrollbar(preview_frame, orient="vertical",
                           command=self.batch_tree.yview)
        sb.pack(side="right", fill="y")
        self.batch_tree.configure(yscrollcommand=sb.set)

    # ---------- 历史记录 ----------
    def _build_hist_tab(self):
        f = self.tab_hist

        btn_row = tk.Frame(f, bg="#f5f6fa")
        btn_row.pack(fill="x", padx=20, pady=10)
        tk.Button(btn_row, text="清除记录",
                  font=("Microsoft YaHei", 10),
                  bg="#e74c3c", fg="white", relief="flat", cursor="hand2",
                  command=self._clear_hist).pack(side="right", padx=4)
        tk.Button(btn_row, text="导出 CSV",
                  font=("Microsoft YaHei", 10),
                  bg="#27ae60", fg="white", relief="flat", cursor="hand2",
                  command=self._export_hist).pack(side="right", padx=4)

        cols = ("时间", "平均气温", "平均最低气温", "平均日温差", "预测单产", "PCQI", "等级")
        self.hist_tree = ttk.Treeview(f, columns=cols, show="headings", height=18)
        for col in cols:
            self.hist_tree.heading(col, text=col)
            self.hist_tree.column(col, width=108, anchor="center")

        self.hist_tree.pack(side="left", fill="both", expand=True, padx=(20, 0), pady=(0, 10))
        sb2 = ttk.Scrollbar(f, orient="vertical", command=self.hist_tree.yview)
        sb2.pack(side="right", fill="y", pady=(0, 10), padx=(0, 20))
        self.hist_tree.configure(yscrollcommand=sb2.set)

    # ----------------------------------------------------------
    # 事件处理
    # ----------------------------------------------------------
    def _calc_single(self):
        try:
            T_avg   = float(self.entries["T_avg"].get())
            T_min   = float(self.entries["T_min"].get())
            T_range = float(self.entries["T_range"].get())
        except ValueError:
            messagebox.showerror("输入错误", "请输入有效的数值！")
            return

        yield_val = calculate_yield(T_avg, T_min, T_range)
        pcqi      = yield_to_pcqi(yield_val)
        zh, en, color = get_grade(pcqi)

        self.lbl_yield.config(text=f"预测单产: {yield_val:.3f} 吨/公顷")
        self.lbl_pcqi.config(text=f"PCQI 指数: {pcqi:.1f}", fg=color)
        self.lbl_grade.config(text=f"质量等级: {zh}（{en}）", fg=color)

        # 写入历史
        ts = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        row = (ts, f"{T_avg:.2f}", f"{T_min:.2f}", f"{T_range:.2f}",
               f"{yield_val:.3f}", f"{pcqi:.1f}", zh)
        self.history.append(row)
        self.hist_tree.insert("", 0, values=row)

    def _browse_file(self):
        path = filedialog.askopenfilename(
            title="选择 CSV 文件",
            filetypes=[("CSV 文件", "*.csv"), ("所有文件", "*.*")])
        if path:
            self.batch_path_var.set(path)

    def _calc_batch(self):
        path = self.batch_path_var.get()
        if not os.path.isfile(path):
            messagebox.showerror("错误", "请先选择有效的 CSV 文件！")
            return

        # 清空预览
        for item in self.batch_tree.get_children():
            self.batch_tree.delete(item)

        results = []
        try:
            with open(path, encoding="utf-8-sig") as fh:
                reader = csv.DictReader(fh)
                required = {"平均气温", "平均最低气温", "平均日温差"}
                if not required.issubset(set(reader.fieldnames or [])):
                    messagebox.showerror("列缺失",
                        f"文件必须包含以下列：\n{', '.join(required)}")
                    return

                for i, row in enumerate(reader):
                    T_avg   = float(row["平均气温"])
                    T_min   = float(row["平均最低气温"])
                    T_range = float(row["平均日温差"])
                    label   = row.get("年份", str(i + 1))

                    yv   = calculate_yield(T_avg, T_min, T_range)
                    pcqi = yield_to_pcqi(yv)
                    zh, _, _ = get_grade(pcqi)

                    rec = (label, f"{T_avg:.2f}", f"{T_min:.2f}",
                           f"{T_range:.2f}", f"{yv:.3f}", f"{pcqi:.1f}", zh)
                    results.append(rec)
                    if i < 20:
                        self.batch_tree.insert("", "end", values=rec)

        except Exception as e:
            messagebox.showerror("读取错误", str(e))
            return

        # 保存输出文件
        out_path = path.replace(".csv", "_PCQI结果.csv")
        with open(out_path, "w", encoding="utf-8-sig", newline="") as fh:
            writer = csv.writer(fh)
            writer.writerow(["年份/序号", "平均气温", "平均最低气温",
                             "平均日温差", "预测单产(吨/公顷)", "PCQI", "质量等级"])
            writer.writerows(results)

        messagebox.showinfo("完成",
            f"批量计算完成！共处理 {len(results)} 条记录。\n结果已保存至：\n{out_path}")

    def _clear_hist(self):
        if messagebox.askyesno("确认", "确定清除所有历史记录？"):
            self.history.clear()
            for item in self.hist_tree.get_children():
                self.hist_tree.delete(item)

    def _export_hist(self):
        if not self.history:
            messagebox.showinfo("提示", "暂无历史记录可导出。")
            return
        path = filedialog.asksaveasfilename(
            defaultextension=".csv",
            filetypes=[("CSV 文件", "*.csv")],
            title="导出历史记录")
        if path:
            with open(path, "w", encoding="utf-8-sig", newline="") as fh:
                writer = csv.writer(fh)
                writer.writerow(["时间", "平均气温", "平均最低气温",
                                 "平均日温差", "预测单产(吨/公顷)", "PCQI", "质量等级"])
                writer.writerows(self.history)
            messagebox.showinfo("导出成功", f"已导出 {len(self.history)} 条记录至：\n{path}")


# ============================================================
# 入口
# ============================================================
if __name__ == "__main__":
    app = PCQIApp()
    app.mainloop()
