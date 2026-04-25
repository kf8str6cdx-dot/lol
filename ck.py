import streamlit as st
import pandas as pd
import os

# --- 🔒 관리자 비밀번호 설정 ---
# 이 곳의 "1234"를 조장님만 아는 비밀번호로 변경하세요!
ADMIN_PASSWORD = "1234"

# 데이터 저장용 파일 이름
FILE_NAME = "lol_dynamic_points.csv"

# 1. 데이터 불러오기 및 마이그레이션 함수
def load_data():
    if os.path.exists(FILE_NAME):
        df = pd.read_csv(FILE_NAME)
        if 'Total_Points' not in df.columns:
            df['Total_Points'] = df['Points'].astype(float) if 'Points' in df.columns else 0.0
            df['Total_Wins'] = df['Wins'] if 'Wins' in df.columns else 0
            df['Total_Losses'] = df['Losses'] if 'Losses' in df.columns else 0
            df['Today_Points'] = 0.0
            df['Today_Wins'] = 0
            df['Today_Losses'] = 0
            df = df.drop(columns=['Points', 'Wins', 'Losses'], errors='ignore')
        return df
    else:
        return pd.DataFrame(columns=[
            "Player", "Total_Points", "Total_Wins", "Total_Losses",
            "Today_Points", "Today_Wins", "Today_Losses"
        ])

def save_data(df):
    df.to_csv(FILE_NAME, index=False)

# 2. 랭킹 표 출력을 위한 헬퍼 함수
def display_ranking(df_source, prefix="Total"):
    if df_source.empty:
        st.info("데이터가 없습니다. 선수를 추가해주세요.")
        return

    df_display = df_source.copy()
    
    matches = df_display[f'{prefix}_Wins'] + df_display[f'{prefix}_Losses']
    
    # ZeroDivisionError 방지
    df_display['Win Rate'] = 0.0 
    mask = matches > 0 
    df_display.loc[mask, 'Win Rate'] = (df_display.loc[mask, f'{prefix}_Wins'] / matches[mask]) * 100
    
    df_display = df_display.sort_values(by=f"{prefix}_Points", ascending=False).reset_index(drop=True)
    df_display.insert(0, 'Rank', df_display.index + 1)
    
    df_out = df_display[['Rank', 'Player', f'{prefix}_Points', f'{prefix}_Wins', f'{prefix}_Losses', 'Win Rate']]
    
    st.dataframe(
        df_out,
        hide_index=True,
        use_container_width=True,
        column_config={
            "Rank": st.column_config.NumberColumn("순위", format="%d위"),
            "Player": st.column_config.TextColumn("소환사명", width="medium"),
            f"{prefix}_Points": st.column_config.NumberColumn("LP (포인트)", format="%.1f 점"),
            f"{prefix}_Wins": st.column_config.NumberColumn("승리", format="%d W"),
            f"{prefix}_Losses": st.column_config.NumberColumn("패배", format="%d L"),
            "Win Rate": st.column_config.ProgressColumn("승률", format="%.1f %%", min_value=0, max_value=100)
        }
    )

st.set_page_config(page_title="🔥 롤 내전 통합 관리 시스템", layout="wide")
st.title("🎮 롤 내전 커스텀 랭킹 시스템")

if 'df' not in st.session_state:
    st.session_state.df = load_data()

df = st.session_state.df

# --- 좌측 사이드바: 선수 관리 및 초기화 ---
with st.sidebar:
    st.header("👤 선수 명단 추가")
    new_player = st.text_input("새로운 선수 이름")
    if st.button("선수 추가"):
        if new_player and new_player not in df["Player"].values:
            new_row = pd.DataFrame({
                "Player": [new_player], 
                "Total_Points": [0.0], "Total_Wins": [0], "Total_Losses": [0],
                "Today_Points": [0.0], "Today_Wins": [0], "Today_Losses": [0]
            })
            st.session_state.df = pd.concat([df, new_row], ignore_index=True)
            save_data(st.session_state.df)
            st.rerun()
        elif new_player in df["Player"].values:
            st.error("이미 존재하는 이름입니다.")
            
    st.divider()
    
    # ==========================================
    # 🔒 관리자 전용 구역 (비밀번호 입력)
    # ==========================================
    st.subheader("🔐 관리자 전용 메뉴")
    entered_password = st.text_input("관리자 비밀번호를 입력하세요", type="password")
    
    if entered_password == ADMIN_PASSWORD:
        st.success("✅ 관리자 권한 확인됨")
        
        # 1. 하루 마감 메뉴
        st.subheader("🌙 하루 마감 (Today 리셋)")
        if st.button("오늘 기록 0점으로 초기화", help="누적 기록은 유지하고 오늘의 스코어만 0으로 만듭니다."):
            st.session_state.df["Today_Points"] = 0.0
            st.session_state.df["Today_Wins"] = 0
            st.session_state.df["Today_Losses"] = 0
            save_data(st.session_state.df)
            st.success("오늘의 기록이 초기화되었습니다! (누적 기록 유지)")
            st.rerun()

        st.divider()
        
        # 2. 명단 삭제 메뉴
        st.subheader("🗑️ 명단 삭제")
        delete_player = st.selectbox("삭제할 선수 선택", ["선택하세요"] + df["Player"].tolist())
        if st.button("선수 삭제") and delete_player != "선택하세요":
            st.session_state.df = df[df["Player"] != delete_player]
            save_data(st.session_state.df)
            st.rerun()
            
        st.divider()
        
        # 3. 전체 전적 초기화 (위험 구역)
        st.subheader("⚠️ 위험 구역 (전체 Reset)")
        with st.expander("전체 전적 초기화 메뉴"):
            st.error("오늘 기록과 누적 기록이 모두 0으로 초기화됩니다!")
            if st.checkbox("위험성을 인지했습니다."):
                if st.button("🚨 전체 전적 초기화", type="primary", use_container_width=True):
                    st.session_state.df["Total_Points"] = 0.0
                    st.session_state.df["Total_Wins"] = 0
                    st.session_state.df["Total_Losses"] = 0
                    st.session_state.df["Today_Points"] = 0.0
                    st.session_state.df["Today_Wins"] = 0
                    st.session_state.df["Today_Losses"] = 0
                    save_data(st.session_state.df)
                    st.success("모든 선수의 전적이 0으로 초기화되었습니다!")
                    st.rerun()
                    
    elif entered_password != "":
        st.error("❌ 비밀번호가 일치하지 않습니다.")


# --- 메인 화면: 랭킹 및 경기 입력 ---
col_rank, col_input = st.columns([1.2, 1])

with col_rank:
    st.subheader("🏆 실시간 랭킹보드")
    tab1, tab2 = st.tabs(["🌟 전체 누적 랭킹", "🔥 오늘(Daily) 랭킹"])
    with tab1:
        display_ranking(st.session_state.df, prefix="Total")
    with tab2:
        display_ranking(st.session_state.df, prefix="Today")

with col_input:
    st.subheader("⚔️ 개별 점수 및 전적 반영")
    player_list = df["Player"].tolist()
    
    selected_players = st.multiselect("대상 선수 선택", player_list, help="포인트를 조정할 선수를 한 명 또는 여러 명 선택하세요.")
    
    match_point = st.number_input(
        "부여할 포인트 (감점은 - 입력)", 
        value=0.0, step=0.5, format="%.1f"
    )
    
    match_result = st.radio(
        "전적 변동", 
        ["승리 추가 (+1W)", "패배 추가 (+1L)", "전적 변동 없음 (포인트만 조정)"], 
        horizontal=False
    )

    if st.button("결과 반영하기", type="primary"):
        if not selected_players:
            st.warning("선수를 최소 한 명 이상 선택해주세요.")
        else:
            for p in selected_players:
                mask = st.session_state.df["Player"] == p
                st.session_state.df.loc[mask, "Total_Points"] += match_point
                st.session_state.df.loc[mask, "Today_Points"] += match_point
                
                if "승리" in match_result:
                    st.session_state.df.loc[mask, "Total_Wins"] += 1
                    st.session_state.df.loc[mask, "Today_Wins"] += 1
                elif "패배" in match_result:
                    st.session_state.df.loc[mask, "Total_Losses"] += 1
                    st.session_state.df.loc[mask, "Today_Losses"] += 1
            
            save_data(st.session_state.df)
            st.success(f"선택한 선수들에게 포인트 및 전적이 반영되었습니다!")
            st.rerun()
