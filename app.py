import streamlit as st
import pandas as pd
import numpy as np
from datetime import timedelta
from collections import Counter

st.set_page_config(page_title="MAYA AI - Ultimate Consensus Engine", layout="wide")

st.title("MAYA AI 🏆: Ultimate Consensus & Relation Engine")
st.markdown("Yeh system **9 Timeframes** ki voting aur **Cross-Shift Relation** dono ko milakar exact numbers nikalta hai. Ab har din, har shift ki prediction numbers ke saath dikhegi.")

# --- 1. Sidebar ---
st.sidebar.header("📁 Data Settings")
uploaded_file = st.sidebar.file_uploader("Upload CSV/Excel", type=['csv', 'xlsx'])
shift_order = ["DB", "SG", "FD", "GD", "ZA", "GL", "DS"]
target_shift_name = st.sidebar.selectbox("🎯 Target Shift", shift_order, index=6)
selected_end_date = st.sidebar.date_input("Calculation Date")
max_limit = st.sidebar.slider("Elimination Limit", 2, 5, 4)

if uploaded_file is not None:
    try:
        if uploaded_file.name.endswith('.csv'): df = pd.read_csv(uploaded_file)
        else: df = pd.read_excel(uploaded_file)
        
        df['DATE'] = pd.to_datetime(df['DATE'], errors='coerce')
        df = df.sort_values(by='DATE').reset_index(drop=True)
        for col in shift_order:
            if col in df.columns: df[col] = pd.to_numeric(df[col], errors='coerce')

        filtered_df = df[df['DATE'].dt.date <= selected_end_date].copy()
        if len(filtered_df) == 0: st.stop()
        
        target_date_next = filtered_df['DATE'].iloc[-1] + timedelta(days=1)
        target_idx = shift_order.index(target_shift_name)
        prior_shifts = shift_order[:target_idx]

        # --- 2. CORE FUNCTIONS ---
        def get_sub_parts(past_list, limit):
            past_list = [int(x) for x in past_list if pd.notna(x)]
            scores = {n: 0 for n in range(100)}
            elim = set()
            for days in range(1, len(past_list) + 1):
                sheet = past_list[-days:]
                counts = Counter(sheet)
                if len(counts) == len(sheet) and len(sheet) > 1: elim.update(sheet)
                for num, freq in counts.items():
                    if freq >= limit: elim.add(num)
                    scores[num] += freq
            ranked = sorted(range(100), key=lambda x: scores[x], reverse=True)
            return {
                "H1": ranked[0:11], "H2": ranked[11:22], "H3": ranked[22:33],
                "M1": ranked[33:44], "M2": ranked[44:55], "M3": ranked[55:66],
                "L1": ranked[66:77], "L2": ranked[77:88], "L3": ranked[88:100]
            }, scores, list(elim)

        def get_winner_parts(history_list, tf):
            if len(history_list) < tf: return ["H1", "M1", "L1"]
            hit_history = {f"{t}{i}": 0 for t in ['H','M','L'] for i in [1,2,3]}
            test_len = min(15, len(history_list)-tf)
            for j in range(len(history_list)-test_len, len(history_list)):
                aj = history_list[j]
                pj = history_list[j-tf:j]
                sp, _, _ = get_sub_parts(pj, max_limit)
                for part, nums in sp.items():
                    if aj in nums: hit_history[part] += 1
            return [max(['H1','H2','H3'], key=lambda k: hit_history[k]),
                    max(['M1','M2','M3'], key=lambda k: hit_history[k]),
                    max(['L1','L2','L3'], key=lambda k: hit_history[k])]

        # --- 3. THE 9-TIMEFRAME VOTING ENGINE ---
        timeframes = [3, 5, 7, 10, 14, 15, 20, 25, 30]
        target_history = filtered_df[target_shift_name].dropna().astype(int).tolist()
        
        all_votes = []
        jackpot_pool = []

        with st.spinner("⏳ 9 Timeframes aur Relation Analysis chal raha hai..."):
            for tf in timeframes:
                if len(target_history) < tf: continue
                best_parts = get_winner_parts(target_history, tf)
                today_sp, today_sc, today_el = get_sub_parts(target_history[-tf:], max_limit)
                preds = today_sp[best_parts[0]] + today_sp[best_parts[1]] + today_sp[best_parts[2]]
                all_votes.extend(preds)
                jackpot_pool.extend([n for n in preds if n in today_el])

        # Voting Tally
        vote_counts = Counter(all_votes)
        final_35 = [x[0] for x in vote_counts.most_common(35)]
        final_35.sort(key=lambda x: vote_counts[x], reverse=True)
        
        # --- 4. RELATION & PRESSURE LOGIC ---
        local_streak = 0
        for i in range(1, 10):
            if len(target_history) < i+15: break
            if target_history[-i] not in final_35: local_streak += 1
            else: break
        
        global_streak = 0
        if prior_shifts:
            latest = filtered_df.iloc[-1]
            for ps in reversed(prior_shifts):
                if ps in filtered_df.columns and pd.notna(latest[ps]):
                    ps_val = int(latest[ps])
                    ps_hist = filtered_df[ps].dropna().astype(int).tolist()[:-1]
                    if len(ps_hist) > 30:
                        ps_best = get_winner_parts(ps_hist, 15)
                        ps_sp, _, _ = get_sub_parts(ps_hist[-15:], max_limit)
                        if ps_val not in (ps_sp[ps_best[0]]+ps_sp[ps_best[1]]+ps_sp[ps_best[2]]):
                            global_streak += 1
                        else: break

        relation_score = local_streak + global_streak
        status = "Normal (1x Plan)"
        color = "#1E90FF"
        if relation_score >= 3:
            status = "🔥 HIGHLY CONFIRMED (9x Multiplier Plan)"
            color = "#00FF7F"
        elif relation_score == 2:
            status = "⚡ STRONG RELATION (Double Investment)"
            color = "#FFA500"

        # --- 5. DISPLAY NUMBERS ---
        def render_ank(nums, jackpots, votes):
            nums.sort()
            html = "<div style='display: flex; flex-wrap: wrap; gap: 10px;'>"
            for n in nums:
                v = votes.get(n, 0)
                bg = "red" if n in jackpots else "#2e2e2e"
                border = "2px solid white" if n in jackpots else "1px solid #444"
                html += f"<div style='background:{bg}; border:{border}; padding:10px; border-radius:8px; text-align:center; min-width:50px;'>" \
                        f"<span style='font-size:20px; font-weight:bold; color:white;'>{n:02d}</span><br>" \
                        f"<span style='font-size:10px; color:#aaa;'>{v}v</span></div>"
            html += "</div>"
            return html

        p1, p2, p3 = final_35[0:11], final_35[11:23], final_35[23:35]
        final_jackpots = list(set([n for n in final_35 if n in jackpot_pool]))

        st.markdown(f"<div style='border: 2px solid {color}; padding: 15px; border-radius: 10px; background-color: {color}20;'>"
                    f"<h2 style='color: {color}; margin:0;'>Status: {status}</h2>"
                    f"<p style='margin:5px 0 0 0;'>Local Streak: {local_streak} | Global Streak: {global_streak}</p></div>", unsafe_allow_html=True)

        st.markdown("---")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.success("### 🥇 PART 1 (Top Votes)")
            st.markdown(render_ank(p1, final_jackpots, vote_counts), unsafe_allow_html=True)
        with col2:
            st.warning("### 🥈 PART 2 (Mid Votes)")
            st.markdown(render_ank(p2, final_jackpots, vote_counts), unsafe_allow_html=True)
        with col3:
            st.info("### 🥉 PART 3 (Low Votes)")
            st.markdown(render_ank(p3, final_jackpots, vote_counts), unsafe_allow_html=True)

        if final_jackpots:
            st.error(f"### 🚨 JACKPOT TRAP NUMBERS ({len(final_jackpots)})")
            st.markdown(render_ank(final_jackpots, final_jackpots, vote_counts), unsafe_allow_html=True)

    except Exception as e:
        st.error(f"Error: {e}")
            
