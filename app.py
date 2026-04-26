import streamlit as st
import pandas as pd
import numpy as np
from datetime import timedelta
from collections import Counter

st.set_page_config(page_title="MAYA AI - Cross-Shift Engine", layout="wide")

st.title("MAYA AI 🔗: Cross-Shift Dependency Engine")
st.markdown("Yeh system **Day-wise (Din)** aur **Shift-wise (Pichli shifts)** ke beech relation nikalta hai. Agar din aur shift dono taraf se operator par 'Pressure' ban raha hai, toh yeh prediction ko **🔥 CONFIRMED** mark kar dega!")

# --- 1. Sidebar Settings ---
st.sidebar.header("📁 Data Settings")
uploaded_file = st.sidebar.file_uploader("Upload CSV/Excel", type=['csv', 'xlsx'])
shift_order = ["DB", "SG", "FD", "GD", "ZA", "GL", "DS"]
target_shift_name = st.sidebar.selectbox("🎯 Target Shift", shift_order, index=6)
selected_end_date = st.sidebar.date_input("Calculation Date")
max_limit = st.sidebar.slider("Elimination Limit", 2, 5, 4)

if uploaded_file is not None:
    try:
        # --- 2. Data Cleaning ---
        if uploaded_file.name.endswith('.csv'): df = pd.read_csv(uploaded_file)
        else: df = pd.read_excel(uploaded_file)
        
        df['DATE'] = pd.to_datetime(df['DATE'], errors='coerce')
        df = df.sort_values(by='DATE').reset_index(drop=True)
        for col in shift_order:
            if col in df.columns: df[col] = pd.to_numeric(df[col], errors='coerce')

        filtered_df = df[df['DATE'].dt.date <= selected_end_date].copy()
        if len(filtered_df) == 0: st.stop()
        
        target_date_next = filtered_df['DATE'].iloc[-1] + timedelta(days=1)
        
        # Identify Previous Shifts (To check Global Pressure)
        target_idx = shift_order.index(target_shift_name)
        prior_shifts = shift_order[:target_idx] # Jo shifts aaj target se pehle aati hain

        # --- 3. BASE PREDICTION LOGIC ---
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
                    
            ranked_nums = sorted(range(100), key=lambda x: scores[x], reverse=True)
            high, medium, low = ranked_nums[0:33], ranked_nums[33:66], ranked_nums[66:100]
            
            return {
                "H1": high[0:11], "H2": high[11:22], "H3": high[22:33],
                "M1": medium[0:11], "M2": medium[11:22], "M3": medium[22:33],
                "L1": low[0:11], "L2": low[11:22], "L3": low[22:34]
            }, scores

        def get_winner(history_list):
            if len(history_list) < 30: return ["H1", "M1", "L1"] # Default
            hit_history = {"H1":0,"H2":0,"H3":0,"M1":0,"M2":0,"M3":0,"L1":0,"L2":0,"L3":0}
            for j in range(len(history_list)-15, len(history_list)):
                aj = history_list[j]
                pj = history_list[j-15:j]
                sp, _ = get_sub_parts(pj, max_limit)
                
                # Check which part won
                for part_name, nums in sp.items():
                    if aj in nums: hit_history[part_name] += 1
            
            bh = max(["H1","H2","H3"], key=lambda k: hit_history[k])
            bm = max(["M1","M2","M3"], key=lambda k: hit_history[k])
            bl = max(["L1","L2","L3"], key=lambda k: hit_history[k])
            return [bh, bm, bl]

        # --- 4. RELATION ENGINE (Day-wise & Shift-wise Connection) ---
        target_history = filtered_df[target_shift_name].dropna().astype(int).tolist()
        
        # A. Local Pressure (Day-wise failure streak)
        local_fail_streak = 0
        for i in range(1, 10):
            if len(target_history) < i + 15: break
            test_val = target_history[-i]
            test_past = target_history[:-(i)]
            best_parts = get_winner(test_past)
            sub_p, _ = get_sub_parts(test_past[-15:], max_limit)
            predicted_nums = sub_p[best_parts[0]] + sub_p[best_parts[1]] + sub_p[best_parts[2]]
            
            if test_val not in predicted_nums:
                local_fail_streak += 1
            else:
                break
                
        # B. Global Pressure (Today's previous shifts failure streak)
        global_fail_streak = 0
        total_priors_checked = 0
        if prior_shifts:
            latest_row = filtered_df.iloc[-1]
            for ps in reversed(prior_shifts): # Ulta check karenge (GL, fir GD, fir FD)
                if ps in filtered_df.columns and pd.notna(latest_row[ps]):
                    total_priors_checked += 1
                    ps_val = int(latest_row[ps])
                    ps_history = filtered_df[ps].dropna().astype(int).tolist()[:-1] # Remove today
                    if len(ps_history) > 30:
                        ps_best = get_winner(ps_history)
                        ps_sub, _ = get_sub_parts(ps_history[-15:], max_limit)
                        ps_preds = ps_sub[ps_best[0]] + ps_sub[ps_best[1]] + ps_sub[ps_best[2]]
                        if ps_val not in ps_preds:
                            global_fail_streak += 1
                        else:
                            break

        # C. Calculate Confidence & Relation
        relation_score = local_fail_streak + global_fail_streak
        confidence = "Normal (Normal Investment)"
        color = "blue"
        
        if relation_score >= 3:
            confidence = "🔥 HIGHLY CONFIRMED (Operator Pressure Peak) - Heavy Investment!"
            color = "green"
        elif relation_score == 2:
            confidence = "⚡ STRONG RELATION (Double Investment Chance)"
            color = "orange"
        elif relation_score == 0 and total_priors_checked > 0:
            confidence = "⚠️ DANGER (Pichli shifts pass hui hain, yahan Operator trap laga sakta hai)"
            color = "red"

        # --- 5. FINAL PREDICTION ---
        best_target_parts = get_winner(target_history)
        today_sp, today_scores = get_sub_parts(target_history[-15:], max_limit)
        final_numbers = today_sp[best_target_parts[0]] + today_sp[best_target_parts[1]] + today_sp[best_target_parts[2]]
        
        # Sort and Format
        final_numbers = sorted(final_numbers, key=lambda x: today_scores.get(x, 0), reverse=True)
        
        def chunk_3(lst):
            k, m = divmod(len(lst), 3)
            return [lst[i*k+min(i,m):(i+1)*k+min(i+1,m)] for i in range(3)]
        
        p1, p2, p3 = chunk_3(final_numbers)

        def render_nums(nums):
            return " ".join([f"<span style='font-size:20px; font-weight:bold; padding:4px; margin:4px; background:#2e2e2e; border-radius:4px;'>{n:02d}</span>" for n in sorted(nums)])

        # --- 6. DISPLAY RESULTS ---
        st.markdown("---")
        st.header(f"🔗 Cross-Shift Relation Status")
        
        st.write(f"**Day-Wise (Local Streak):** Pichle **{local_fail_streak}** din se {target_shift_name} mein game aana baaki hai.")
        st.write(f"**Shift-Wise (Global Streak):** Aaj {target_shift_name} se pehle ki **{global_fail_streak}** shifts mein game fail hua hai.")
        
        st.markdown(f"<div style='border: 2px solid {color}; padding: 15px; border-radius: 10px; background-color: {color}20;'>"
                    f"<h3 style='color: {color}; margin:0;'>Status: {confidence}</h3>"
                    f"</div>", unsafe_allow_html=True)

        st.markdown("---")
        st.header(f"🎯 Final Target Numbers ({target_date_next.strftime('%d %B %Y')})")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.success(f"### 🥇 PART 1")
            st.markdown(render_nums(p1), unsafe_allow_html=True)
        with col2:
            st.warning(f"### 🥈 PART 2")
            st.markdown(render_nums(p2), unsafe_allow_html=True)
        with col3:
            st.info(f"### 🥉 PART 3")
            st.markdown(render_nums(p3), unsafe_allow_html=True)

    except Exception as e:
        st.error(f"Error: {e}")
else:
    st.info("👈 Please upload data.")
          
