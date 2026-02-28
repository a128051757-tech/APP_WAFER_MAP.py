import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.patches import Circle

# --- 1. 頁面與字型設定 ---
st.set_page_config(page_title="AI 晶圓空間缺陷分析", layout="wide")
plt.rcParams['font.sans-serif'] = ['Microsoft JhengHei', 'PMingLiU', 'SimHei', 'Arial']
plt.rcParams['axes.unicode_minus'] = False
sns.set_style("white")

# --- 2. 標題與介紹 ---
st.title("🍩 AI 晶圓空間缺陷熱力圖 (Wafer Spatial Analysis)")
st.markdown("先進製程專用：將二維座標 (X, Y) 與測量數值結合，自動找出晶圓上的 **缺陷熱區 (Hotspots)** 與 **特殊圖形分佈 (Spatial Patterns)**。")

# --- 3. 側邊欄與資料載入 ---
st.sidebar.header("1. 資料載入")

# 加入自動生成測試資料的功能 (為了方便您在家測試)
if st.sidebar.button("✨ 點我生成『模擬晶圓數據』測試"):
    # 生成一個半徑為 150mm 的模擬晶圓座標
    np.random.seed(42)
    n_points = 2000
    r = 150 * np.sqrt(np.random.rand(n_points))
    theta = 2 * np.pi * np.random.rand(n_points)
    x = r * np.cos(theta)
    y = r * np.sin(theta)
    
    # 模擬數值：讓晶圓「邊緣」跟「右下角」有比較多缺陷 (模擬機台異常)
    value = np.random.normal(10, 2, n_points)
    value += (r / 150) * 5  # 邊緣數值較高
    value += np.where((x > 50) & (y < -50), 15, 0) # 右下角異常熱區
    
    df_dummy = pd.DataFrame({'Die_X': x, 'Die_Y': y, 'Defect_Count': value})
    df_dummy.to_excel("Wafer_Test_Data.xlsx", index=False)
    st.sidebar.success("✅ 已在資料夾產生 Wafer_Test_Data.xlsx！請從下方上傳。")

uploaded_file = st.sidebar.file_uploader("請上傳晶圓座標檔案 (.xlsx)", type=["xlsx"])

# --- 4. 核心繪圖邏輯 ---
if uploaded_file is not None:
    try:
        df = pd.read_excel(uploaded_file)
        st.sidebar.success(f"✅ 讀取成功！共 {len(df)} 個晶粒/測量點")
        
        st.sidebar.header("2. 參數設定")
        cols = df.columns.tolist()
        
        # 自動猜測 X, Y 欄位
        guess_x = next((c for c in cols if 'X' in c.upper()), cols[0])
        guess_y = next((c for c in cols if 'Y' in c.upper()), cols[1] if len(cols)>1 else cols[0])
        guess_val = cols[-1]

        col_x = st.sidebar.selectbox("請選擇 X 座標欄位", cols, index=cols.index(guess_x))
        col_y = st.sidebar.selectbox("請選擇 Y 座標欄位", cols, index=cols.index(guess_y))
        col_val = st.sidebar.selectbox("請選擇觀測數值 (如 Particle/膜厚)", cols, index=cols.index(guess_val))
        
        if st.sidebar.button("🚀 生成晶圓熱力圖"):
            with st.spinner('正在渲染 2D 空間分佈圖...'):
                
                # 計算晶圓邊界 (最大半徑)
                max_radius = max(df[col_x].abs().max(), df[col_y].abs().max())
                wafer_radius = max_radius * 1.05 # 畫邊界用，多抓 5%
                
                # --- 開始繪圖 ---
                fig = plt.figure(figsize=(18, 8))
                
                # 🎈 圖一：精確散佈圖 (Scatter Map)
                ax1 = fig.add_subplot(1, 2, 1)
                # 畫一個圓代表晶圓邊緣
                wafer_edge1 = Circle((0, 0), wafer_radius, color='lightgray', fill=False, linewidth=3, linestyle='--')
                ax1.add_patch(wafer_edge1)
                
                scatter = ax1.scatter(df[col_x], df[col_y], c=df[col_val], cmap='jet', s=30, alpha=0.8, edgecolors='none')
                plt.colorbar(scatter, ax=ax1, label=col_val, shrink=0.8)
                
                ax1.set_xlim(-wafer_radius*1.1, wafer_radius*1.1)
                ax1.set_ylim(-wafer_radius*1.1, wafer_radius*1.1)
                ax1.set_aspect('equal', adjustable='datalim')
                ax1.set_title("📍 Raw Defect Coordinates (Scatter Map)", fontsize=16, fontweight='bold')
                ax1.set_xlabel("X 座標")
                ax1.set_ylabel("Y 座標")
                ax1.grid(True, linestyle=':', alpha=0.6)

                # 🎈 圖二：高密度熱力圖 (KDE Density Map)
                ax2 = fig.add_subplot(1, 2, 2)
                wafer_edge2 = Circle((0, 0), wafer_radius, color='black', fill=False, linewidth=2)
                ax2.add_patch(wafer_edge2)
                
                # 使用 Seaborn 畫核密度估計 (找熱區)
                sns.kdeplot(x=df[col_x], y=df[col_y], weights=df[col_val], cmap='Reds', fill=True, thresh=0.05, levels=15, ax=ax2, alpha=0.9)
                
                ax2.set_xlim(-wafer_radius*1.1, wafer_radius*1.1)
                ax2.set_ylim(-wafer_radius*1.1, wafer_radius*1.1)
                ax2.set_aspect('equal', adjustable='datalim')
                ax2.set_title("🔥 Spatial Defect Hotspots (Density Map)", fontsize=16, fontweight='bold')
                ax2.set_xlabel("X 座標")
                ax2.set_ylabel("Y 座標")
                
                plt.tight_layout()
                st.pyplot(fig)
                
                # --- 進階分析洞察 ---
                st.markdown("### 🕵️‍♂️ AI 空間分佈洞察")
                col_a, col_b, col_c = st.columns(3)
                
                # 簡單計算異常值偏向哪個區域
                q3 = df[col_val].quantile(0.85)
                high_defect = df[df[col_val] > q3]
                avg_x = high_defect[col_x].mean()
                avg_y = high_defect[col_y].mean()
                
                direction = "中心區域"
                if avg_x > max_radius*0.3: direction = "右側"
                elif avg_x < -max_radius*0.3: direction = "左側"
                if avg_y > max_radius*0.3: direction = f"上{direction if direction!='中心區域' else '半部'}"
                elif avg_y < -max_radius*0.3: direction = f"下{direction if direction!='中心區域' else '半部'}"
                
                col_a.metric("缺陷最大值", f"{df[col_val].max():.2f}")
                col_b.metric("嚴重異常點數量", f"{len(high_defect)} 點", help=f"大於 PR85 ({q3:.2f}) 的測量點")
                col_c.metric("異常重心偏移預測", f"偏向【{direction}】", delta="需重點排查", delta_color="inverse")

    except Exception as e:
        st.error(f"發生錯誤: {e}")

