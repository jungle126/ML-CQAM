#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
PCQI (Porphyra Climate Quality Index) 计算脚本
基于符号回归公式构建的紫菜气候质量指数

作者: fxy
日期: 2026年3月
"""

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei']
plt.rcParams['axes.unicode_minus'] = False

# ============================================================================
# 核心计算函数
# ============================================================================

def calculate_yield_prediction(T_avg, T_min, T_range):
    """
    使用符号回归公式计算紫菜单产预测值
    
    参数:
        T_avg: 平均气温 (°C)
        T_min: 平均最低气温 (°C)
        T_range: 平均日温差 (°C)
    
    返回:
        predicted_yield: 预测单产 (吨/公顷)
    """
    # 历史数据的均值和标准差（用于标准化）
    # 这些值来自2013-2023年的历史数据（11年）
    mean_T_avg = 15.033722906927329
    std_T_avg = 0.6707732936044088
    mean_T_min = 12.184251108008015
    std_T_min = 0.7053868710877089
    mean_T_range = 6.722162643985849
    std_T_range = 0.4432882558219624
    
    mean_yield = 3.855745454159155
    std_yield = 0.8474455998627487
    
    # 标准化输入变量
    x0 = (T_avg - mean_T_avg) / std_T_avg      # 平均气温（标准化）
    x1 = (T_min - mean_T_min) / std_T_min      # 平均最低气温（标准化）
    x3 = (T_range - mean_T_range) / std_T_range  # 平均日温差（标准化）
    
    # 符号回归公式（使用标准化变量）:
    # x1 + (-x1*exp(x3) - 2.2813344 - 1.6938994*(0.04848279 - x0)/(-x1 + x3))*0.09389913
    
    term1 = x1
    term2_inner = -x1 * np.exp(x3) - 2.2813344
    term3_inner = 1.6938994 * (0.04848279 - x0) / (-x1 + x3)
    term2 = (term2_inner - term3_inner) * 0.09389913
    
    y_pred_scaled = term1 + term2
    
    # 反标准化得到实际单产
    predicted_yield = y_pred_scaled * std_yield + mean_yield
    
    return predicted_yield


def calculate_pcqi(predicted_yield, min_yield=2.102, max_yield=5.383):
    """
    将预测单产标准化为PCQI指数 (0-100)
    
    参数:
        predicted_yield: 预测单产 (吨/公顷)
        min_yield: 历史最小单产 (默认: 2.102)
        max_yield: 历史最大单产 (默认: 5.383)
    
    返回:
        pcqi: PCQI指数 (0-100)
    """
    pcqi = (predicted_yield - min_yield) / (max_yield - min_yield) * 100
    
    # 限制在0-100范围内
    pcqi = np.clip(pcqi, 0, 100)
    
    return pcqi


def get_grade(pcqi):
    """
    根据PCQI值确定质量等级
    
    参数:
        pcqi: PCQI指数 (0-100)
    
    返回:
        grade: 质量等级 (优秀/良好/中等/较差/很差)
    """
    if pcqi >= 80:
        return "优秀"
    elif pcqi >= 60:
        return "良好"
    elif pcqi >= 40:
        return "中等"
    elif pcqi >= 20:
        return "较差"
    else:
        return "很差"


def get_grade_english(pcqi):
    """
    根据PCQI值确定质量等级（英文）
    
    参数:
        pcqi: PCQI指数 (0-100)
    
    返回:
        grade: 质量等级 (Excellent/Good/Fair/Poor/Very Poor)
    """
    if pcqi >= 80:
        return "Excellent"
    elif pcqi >= 60:
        return "Good"
    elif pcqi >= 40:
        return "Fair"
    elif pcqi >= 20:
        return "Poor"
    else:
        return "Very Poor"


# ============================================================================
# 历史数据验证
# ============================================================================

def historical_validation(data_path='../data/features_basic.csv', output_path='../data/pcqi_validation_results.csv'):
    """
    使用历史数据验证PCQI指数计算
    
    参数:
        data_path: 输入数据路径
        output_path: 输出结果路径
    
    返回:
        results_df: 包含PCQI计算结果的DataFrame
    """
    # 读取历史数据
    df = pd.read_csv(data_path, encoding='utf-8-sig')
    
    # 计算预测单产
    df['预测单产'] = df.apply(
        lambda row: calculate_yield_prediction(
            row['平均气温'], 
            row['平均最低气温'], 
            row['平均日温差']
        ), 
        axis=1
    )
    
    # 计算PCQI
    df['PCQI'] = df['预测单产'].apply(calculate_pcqi)
    
    # 确定等级
    df['质量等级'] = df['PCQI'].apply(get_grade)
    df['Grade'] = df['PCQI'].apply(get_grade_english)
    
    # 计算误差
    df['预测误差'] = df['预测单产'] - df['单产（吨/公顷）']
    df['绝对误差'] = np.abs(df['预测误差'])
    df['相对误差(%)'] = (df['预测误差'] / df['单产（吨/公顷）']) * 100
    
    # 选择输出列
    output_cols = ['年份', '平均气温', '平均最低气温', '平均日温差', 
                   '单产（吨/公顷）', '预测单产', 'PCQI', '质量等级', 'Grade',
                   '预测误差', '绝对误差', '相对误差(%)']
    
    results_df = df[output_cols].copy()
    
    # 保存结果
    results_df.to_csv(output_path, index=False, encoding='utf-8-sig', float_format='%.4f')
    
    print(f"历史数据验证完成，结果已保存至: {output_path}")
    print(f"\n平均绝对误差: {df['绝对误差'].mean():.4f} 吨/公顷")
    print(f"平均相对误差: {df['相对误差(%)'].abs().mean():.2f}%")
    print(f"相关系数: {df['单产（吨/公顷）'].corr(df['预测单产']):.4f}")
    
    return results_df


# ============================================================================
# 可视化函数
# ============================================================================

def plot_pcqi_timeseries(results_df, output_path='../figure/10_PCQI时间序列.png'):
    """
    绘制PCQI时间序列图
    
    参数:
        results_df: 包含PCQI计算结果的DataFrame
        output_path: 输出图片路径
    """
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(12, 8), sharex=True)
    
    # 颜色映射
    colors = {'优秀': '#2ecc71', '良好': '#3498db', '中等': '#f39c12', 
              '较差': '#e67e22', '很差': '#e74c3c'}
    
    # 子图1: PCQI时间序列
    years = results_df['年份'].astype(int)
    pcqi_values = results_df['PCQI']
    
    # 绘制折线图
    ax1.plot(years, pcqi_values, marker='o', linewidth=2, markersize=8, 
             color='#3498db', label='PCQI指数')
    
    # 添加等级分界线
    ax1.axhline(y=80, color='#2ecc71', linestyle='--', alpha=0.5, linewidth=1)
    ax1.axhline(y=60, color='#3498db', linestyle='--', alpha=0.5, linewidth=1)
    ax1.axhline(y=40, color='#f39c12', linestyle='--', alpha=0.5, linewidth=1)
    ax1.axhline(y=20, color='#e67e22', linestyle='--', alpha=0.5, linewidth=1)
    
    # 添加等级标签
    ax1.text(years.iloc[-1] + 0.3, 90, '优秀', fontsize=10, color='#2ecc71')
    ax1.text(years.iloc[-1] + 0.3, 70, '良好', fontsize=10, color='#3498db')
    ax1.text(years.iloc[-1] + 0.3, 50, '中等', fontsize=10, color='#f39c12')
    ax1.text(years.iloc[-1] + 0.3, 30, '较差', fontsize=10, color='#e67e22')
    ax1.text(years.iloc[-1] + 0.3, 10, '很差', fontsize=10, color='#e74c3c')
    
    # 为每个点标注颜色
    for i, (year, pcqi, grade) in enumerate(zip(years, pcqi_values, results_df['质量等级'])):
        ax1.scatter(year, pcqi, color=colors[grade], s=100, zorder=5, edgecolor='white', linewidth=1.5)
    
    ax1.set_ylabel('PCQI指数', fontsize=12, fontweight='bold')
    ax1.set_ylim(-5, 105)
    ax1.grid(True, alpha=0.3, linestyle='--')
    ax1.legend(loc='upper left', fontsize=10)
    ax1.set_title('紫菜气候质量指数(PCQI)时间序列 (2013-2023)', fontsize=14, fontweight='bold', pad=15)
    
    # 子图2: 实际单产 vs 预测单产
    actual_yield = results_df['单产（吨/公顷）']
    predicted_yield = results_df['预测单产']
    
    ax2.plot(years, actual_yield, marker='s', linewidth=2, markersize=8, 
             color='#e74c3c', label='实际单产', alpha=0.8)
    ax2.plot(years, predicted_yield, marker='o', linewidth=2, markersize=8, 
             color='#3498db', label='预测单产', alpha=0.8)
    
    ax2.set_xlabel('年份', fontsize=12, fontweight='bold')
    ax2.set_ylabel('单产 (吨/公顷)', fontsize=12, fontweight='bold')
    ax2.grid(True, alpha=0.3, linestyle='--')
    ax2.legend(loc='upper left', fontsize=10)
    ax2.set_title('实际单产与预测单产对比', fontsize=14, fontweight='bold', pad=15)
    
    # 设置x轴刻度
    ax2.set_xticks(years)
    ax2.set_xticklabels(years, rotation=0)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"时间序列图已保存至: {output_path}")
    plt.close()


def plot_pcqi_distribution(results_df, output_path='../figure/11_PCQI分布统计.png'):
    """
    绘制PCQI分布统计图
    
    参数:
        results_df: 包含PCQI计算结果的DataFrame
        output_path: 输出图片路径
    """
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    
    # 颜色映射
    colors = {'优秀': '#2ecc71', '良好': '#3498db', '中等': '#f39c12', 
              '较差': '#e67e22', '很差': '#e74c3c'}
    
    # 子图1: PCQI等级分布
    grade_counts = results_df['质量等级'].value_counts()
    grade_order = ['很差', '较差', '中等', '良好', '优秀']
    grade_counts = grade_counts.reindex(grade_order, fill_value=0)
    
    bars = axes[0].bar(range(len(grade_counts)), grade_counts.values, 
                       color=[colors[g] for g in grade_counts.index],
                       edgecolor='white', linewidth=2, alpha=0.8)
    
    # 添加数值标签
    for i, (bar, count) in enumerate(zip(bars, grade_counts.values)):
        if count > 0:
            axes[0].text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.1, 
                        f'{int(count)}年\n({count/len(results_df)*100:.1f}%)', 
                        ha='center', va='bottom', fontsize=10, fontweight='bold')
    
    axes[0].set_xticks(range(len(grade_counts)))
    axes[0].set_xticklabels(grade_counts.index, fontsize=11)
    axes[0].set_ylabel('年份数', fontsize=12, fontweight='bold')
    axes[0].set_title('PCQI质量等级分布 (2013-2023)', fontsize=13, fontweight='bold', pad=15)
    axes[0].grid(True, alpha=0.3, axis='y', linestyle='--')
    axes[0].set_ylim(0, max(grade_counts.values) + 1)
    
    # 子图2: PCQI箱线图
    pcqi_by_grade = [results_df[results_df['质量等级'] == grade]['PCQI'].values 
                     for grade in grade_order if grade in results_df['质量等级'].values]
    grade_labels = [grade for grade in grade_order if grade in results_df['质量等级'].values]
    
    bp = axes[1].boxplot(pcqi_by_grade, labels=grade_labels, patch_artist=True,
                         widths=0.6, showmeans=True, meanline=True,
                         boxprops=dict(alpha=0.7, linewidth=1.5),
                         whiskerprops=dict(linewidth=1.5),
                         capprops=dict(linewidth=1.5),
                         medianprops=dict(color='red', linewidth=2),
                         meanprops=dict(color='blue', linewidth=2, linestyle='--'))
    
    # 设置箱体颜色
    for patch, grade in zip(bp['boxes'], grade_labels):
        patch.set_facecolor(colors[grade])
    
    axes[1].set_ylabel('PCQI指数', fontsize=12, fontweight='bold')
    axes[1].set_title('各等级PCQI指数范围', fontsize=13, fontweight='bold', pad=15)
    axes[1].grid(True, alpha=0.3, axis='y', linestyle='--')
    axes[1].set_ylim(0, 100)
    
    # 添加等级分界线
    axes[1].axhline(y=80, color='gray', linestyle='--', alpha=0.3, linewidth=1)
    axes[1].axhline(y=60, color='gray', linestyle='--', alpha=0.3, linewidth=1)
    axes[1].axhline(y=40, color='gray', linestyle='--', alpha=0.3, linewidth=1)
    axes[1].axhline(y=20, color='gray', linestyle='--', alpha=0.3, linewidth=1)
    
    plt.tight_layout()
    plt.savefig(output_path, dpi=300, bbox_inches='tight')
    print(f"分布统计图已保存至: {output_path}")
    plt.close()


# ============================================================================
# 报告生成
# ============================================================================

def generate_report(results_df, output_path='../txt/PCQI计算报告.txt'):
    """
    生成PCQI计算报告
    
    参数:
        results_df: 包含PCQI计算结果的DataFrame
        output_path: 输出报告路径
    """
    with open(output_path, 'w', encoding='utf-8') as f:
        f.write("="*80 + "\n")
        f.write("紫菜气候质量指数 (PCQI) 计算报告\n")
        f.write("Porphyra Climate Quality Index Calculation Report\n")
        f.write("="*80 + "\n\n")
        
        f.write("1. 指数简介\n")
        f.write("-"*80 + "\n")
        f.write("PCQI是基于符号回归公式构建的紫菜气候质量指数，用于评估气候条件对紫菜\n")
        f.write("生产的适宜程度。指数范围0-100，值越高表示气候条件越有利于紫菜生长。\n\n")
        
        f.write("2. 计算公式\n")
        f.write("-"*80 + "\n")
        f.write("符号回归预测公式:\n")
        f.write("Predicted_Yield = T_min + (-T_min*exp(T_range) - 2.2813344 - \n")
        f.write("                  1.6938994*(0.04848279 - T_avg)/(-T_min + T_range))*0.09389913\n\n")
        f.write("PCQI标准化公式:\n")
        f.write("PCQI = (Predicted_Yield - 2.102) / (5.383 - 2.102) * 100\n\n")
        
        f.write("输入变量:\n")
        f.write("  - T_avg: 平均气温 (°C)\n")
        f.write("  - T_min: 平均最低气温 (°C)\n")
        f.write("  - T_range: 平均日温差 (°C)\n\n")
        
        f.write("3. 等级划分\n")
        f.write("-"*80 + "\n")
        f.write("等级      PCQI范围    预测单产范围(吨/公顷)    说明\n")
        f.write("-"*80 + "\n")
        f.write("优秀      80-100      ≥4.5                    气候条件极佳\n")
        f.write("良好      60-79       4.0-4.5                 气候条件良好\n")
        f.write("中等      40-59       3.5-4.0                 气候条件一般\n")
        f.write("较差      20-39       3.0-3.5                 气候条件欠佳\n")
        f.write("很差      0-19        <3.0                    气候条件很差\n\n")
        
        f.write("4. 历史数据验证结果 (2013-2023)\n")
        f.write("="*80 + "\n\n")
        
        # 输出详细结果表格
        f.write(f"{'年份':<8}{'平均气温':<10}{'平均最低':<10}{'平均日温差':<12}"
                f"{'实际单产':<10}{'预测单产':<10}{'PCQI':<8}{'等级':<8}\n")
        f.write("-"*80 + "\n")
        
        for _, row in results_df.iterrows():
            f.write(f"{int(row['年份']):<8}{row['平均气温']:<10.2f}{row['平均最低气温']:<10.2f}"
                   f"{row['平均日温差']:<12.2f}{row['单产（吨/公顷）']:<10.3f}"
                   f"{row['预测单产']:<10.3f}{row['PCQI']:<8.1f}{row['质量等级']:<8}\n")
        
        f.write("\n5. 统计分析\n")
        f.write("="*80 + "\n")
        
        # 基本统计
        f.write(f"\nPCQI指数统计:\n")
        f.write(f"  平均值: {results_df['PCQI'].mean():.2f}\n")
        f.write(f"  中位数: {results_df['PCQI'].median():.2f}\n")
        f.write(f"  标准差: {results_df['PCQI'].std():.2f}\n")
        f.write(f"  最大值: {results_df['PCQI'].max():.2f} ({int(results_df.loc[results_df['PCQI'].idxmax(), '年份'])}年)\n")
        f.write(f"  最小值: {results_df['PCQI'].min():.2f} ({int(results_df.loc[results_df['PCQI'].idxmin(), '年份'])}年)\n")
        
        # 等级分布
        f.write(f"\n等级分布:\n")
        grade_counts = results_df['质量等级'].value_counts()
        for grade in ['优秀', '良好', '中等', '较差', '很差']:
            count = grade_counts.get(grade, 0)
            pct = count / len(results_df) * 100
            f.write(f"  {grade}: {count}年 ({pct:.1f}%)\n")
        
        # 预测性能
        f.write(f"\n预测性能评估:\n")
        f.write(f"  平均绝对误差(MAE): {results_df['绝对误差'].mean():.4f} 吨/公顷\n")
        f.write(f"  均方根误差(RMSE): {np.sqrt((results_df['预测误差']**2).mean()):.4f} 吨/公顷\n")
        f.write(f"  平均相对误差(MAPE): {results_df['相对误差(%)'].abs().mean():.2f}%\n")
        f.write(f"  相关系数(r): {results_df['单产（吨/公顷）'].corr(results_df['预测单产']):.4f}\n")
        f.write(f"  决定系数(R²): {results_df['单产（吨/公顷）'].corr(results_df['预测单产'])**2:.4f}\n")
        
        f.write("\n" + "="*80 + "\n")
        f.write("报告生成完成\n")
        f.write("="*80 + "\n")
    
    print(f"计算报告已保存至: {output_path}")


# ============================================================================
# 批量计算函数
# ============================================================================

def batch_calculate_pcqi(input_csv, output_csv=None):
    """
    批量计算PCQI指数
    
    参数:
        input_csv: 输入CSV文件路径，需包含列: 平均气温, 平均最低气温, 平均日温差
        output_csv: 输出CSV文件路径（可选）
    
    返回:
        results_df: 包含PCQI计算结果的DataFrame
    """
    # 读取数据
    df = pd.read_csv(input_csv, encoding='utf-8-sig')
    
    # 检查必需列
    required_cols = ['平均气温', '平均最低气温', '平均日温差']
    missing_cols = [col for col in required_cols if col not in df.columns]
    
    if missing_cols:
        raise ValueError(f"输入文件缺少必需列: {missing_cols}")
    
    # 计算预测单产
    df['预测单产'] = df.apply(
        lambda row: calculate_yield_prediction(
            row['平均气温'], 
            row['平均最低气温'], 
            row['平均日温差']
        ), 
        axis=1
    )
    
    # 计算PCQI
    df['PCQI'] = df['预测单产'].apply(calculate_pcqi)
    
    # 确定等级
    df['质量等级'] = df['PCQI'].apply(get_grade)
    df['Grade'] = df['PCQI'].apply(get_grade_english)
    
    # 保存结果
    if output_csv:
        df.to_csv(output_csv, index=False, encoding='utf-8-sig', float_format='%.4f')
        print(f"批量计算完成，结果已保存至: {output_csv}")
    
    return df


# ============================================================================
# 主程序
# ============================================================================

def main():
    """主程序：执行完整的PCQI计算与验证流程"""
    
    print("="*80)
    print("紫菜气候质量指数 (PCQI) 计算系统")
    print("Porphyra Climate Quality Index Calculation System")
    print("="*80)
    print()
    
    # 1. 历史数据验证
    print("步骤 1/4: 历史数据验证...")
    results_df = historical_validation()
    print()
    
    # 2. 生成时间序列图
    print("步骤 2/4: 生成可视化图表...")
    plot_pcqi_timeseries(results_df)
    plot_pcqi_distribution(results_df)
    print()
    
    # 3. 生成报告
    print("步骤 3/4: 生成计算报告...")
    generate_report(results_df)
    print()
    
    # 4. 示例：单点计算
    print("步骤 4/4: 单点计算示例...")
    print("-"*80)
    
    # 使用2018年数据作为示例（历史最佳年份）
    T_avg = 14.73
    T_min = 11.94
    T_range = 6.55
    
    predicted_yield = calculate_yield_prediction(T_avg, T_min, T_range)
    pcqi = calculate_pcqi(predicted_yield)
    grade = get_grade(pcqi)
    
    print(f"输入气象条件:")
    print(f"  平均气温: {T_avg:.2f}°C")
    print(f"  平均最低气温: {T_min:.2f}°C")
    print(f"  平均日温差: {T_range:.2f}°C")
    print()
    print(f"计算结果:")
    print(f"  预测单产: {predicted_yield:.3f} 吨/公顷")
    print(f"  PCQI指数: {pcqi:.1f}")
    print(f"  质量等级: {grade}")
    print()
    
    print("="*80)
    print("所有计算完成！")
    print("="*80)
    
    # 打印文件清单
    print("\n生成文件清单:")
    print("  数据文件: ../data/pcqi_validation_results.csv")
    print("  图表文件: ../figure/10_PCQI时间序列.png")
    print("  图表文件: ../figure/11_PCQI分布统计.png")
    print("  报告文件: ../txt/PCQI计算报告.txt")
    print()


if __name__ == "__main__":
    main()
