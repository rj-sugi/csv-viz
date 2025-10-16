import pandas as pd
import plotly.express as px
import streamlit as st
 
st.set_page_config(page_title="CSV可視化", layout="wide")
st.title("CSV可視化アプリ")
 
st.sidebar.header("読込設定")
encoding = st.sidebar.selectbox("文字コード", ["utf-8", "utf-8-sig", "cp932", "shift_jis"], index=1)
sep = st.sidebar.text_input("区切り文字", value=",")
decimal = st.sidebar.text_input("小数点記号", value=".")
 
uploaded = st.file_uploader("CSVをアップロード", type=["csv"])
 
 
@st.cache_data(show_spinner=False)
def load_csv(file, enc, sep, dec):
    return pd.read_csv(file, encoding=enc, sep=sep, decimal=dec)
 
 
if uploaded:
    try:
        df = load_csv(uploaded, encoding, sep, decimal)
    except Exception as e:
        st.error(f"読み込みに失敗しました: {e}")
        st.stop()
 
    st.success(f"読み込み完了: {df.shape[0]} 行 × {df.shape[1]} 列")
    with st.expander("データプレビュー", expanded=True):
        st.dataframe(df.head(1000), use_container_width=True)
 
    # 日付列の自動変換（任意）
    st.sidebar.header("日付変換")
    date_candidates = [c for c in df.columns if df[c].dtype == object]
    date_cols = st.sidebar.multiselect("日付として解釈する列", date_candidates)
    for c in date_cols:
        df[c] = pd.to_datetime(df[c], errors="coerce", infer_datetime_format=True)
 
    # フィルタ（型に応じてUIを出し分け）
    st.sidebar.header("フィルタ")
    filtered = df.copy()
    for col in df.columns:
        s = df[col]
        if pd.api.types.is_numeric_dtype(s):
            s = s.fillna(0)
            filtered[col] = filtered[col].fillna(0)
            print(col, "num")
            min_v, max_v = float(s.min()), float(s.max())
            a, b = st.sidebar.slider(col, min_v, max_v, (min_v, max_v))
            filtered = filtered[(filtered[col] >= a) & (filtered[col] <= b)]
        elif pd.api.types.is_datetime64_any_dtype(s):
            print(col, "datetime")
            min_d, max_d = s.min(), s.max()
            d1, d2 = st.sidebar.date_input(col, (min_d.date(), max_d.date()))
            filtered = filtered[(s >= pd.to_datetime(d1)) & (s <= pd.to_datetime(d2))]
        else:
            print(col, "else")
            choices = st.sidebar.multiselect(col, sorted(s.dropna().astype(str).unique()))
            if choices:
                filtered = filtered[filtered[col].astype(str).isin(choices)]
 
    st.caption(f"フィルタ後: {filtered.shape[0]} 行")
 
    # グラフ設定
    st.subheader("グラフ")
    chart_type = st.selectbox("種類", ["折れ線", "散布図", "棒", "箱ひげ", "ヒートマップ(ピボット)"])
    cols = filtered.columns.tolist()
    num_cols = filtered.select_dtypes(include="number").columns.tolist()
 
    if chart_type in ["折れ線", "散布図", "棒"]:
        x = st.selectbox("X軸", cols)
        ys = st.multiselect("Y軸（複数可）", num_cols)
        color = st.selectbox("色（グループ）", [None] + cols)
        agg = st.selectbox("集計", ["なし", "平均", "合計", "中央値", "最大", "最小"], index=0)
 
        dfp = filtered
        if agg != "なし" and ys:
            agg_map = {"平均": "mean", "合計": "sum", "中央値": "median", "最大": "max", "最小": "min"}
            dfp = filtered.groupby(x, as_index=False)[ys].agg(agg_map[agg])
 
        if chart_type == "折れ線":
            fig = px.line(dfp, x=x, y=ys, color=color)
        elif chart_type == "散布図":
            y_scatter = ys[0] if ys else None
            fig = px.scatter(dfp, x=x, y=y_scatter, color=color)
        else:
            fig = px.bar(dfp, x=x, y=ys, color=color, barmode="group")
 
    elif chart_type == "箱ひげ":
        y = st.selectbox("Y軸（数値列）", num_cols)
        group = st.selectbox("グループ(任意)", [None] + cols)
        fig = px.box(filtered, x=group, y=y, points="suspectedoutliers")
 
    else:
        row = st.selectbox("行", cols)
        col = st.selectbox("列", cols)
        val = st.selectbox("値（数値列）", num_cols)
        pivot = filtered.pivot_table(index=row, columns=col, values=val, aggfunc="mean")
        fig = px.imshow(pivot, aspect="auto", origin="lower")
 
    st.plotly_chart(fig, use_container_width=True)
 
    # ダウンロード
    st.download_button(
        "フィルタ後データをCSVでダウンロード",
        data=filtered.to_csv(index=False).encode("utf-8-sig"),
        file_name="filtered.csv",
        mime="text/csv",
    )
else:
    st.info("左上からCSVをアップロードしてください。")
 
 
 
 