import streamlit as st


def apply_custom_css() -> None:
    st.markdown(
        """
        <style>
            :root {
                --ap-blue: #0b63f6;
                --ap-blue-dark: #084bd8;
                --ap-blue-soft: #eef5ff;
                --ap-ink: #17213a;
                --ap-muted: #667085;
                --ap-line: #dfe5ef;
                --ap-bg: #f6f8fc;
            }

            .stApp {
                background: var(--ap-bg);
                color: var(--ap-ink);
                font-family: "Inter", "Pretendard", "Apple SD Gothic Neo", sans-serif;
            }

            header[data-testid="stHeader"] {
                background: transparent;
            }

            #MainMenu, footer {
                visibility: hidden;
            }

            [data-testid="stSidebarNav"] {
                display: none;
            }

            section[data-testid="stSidebar"] {
                width: 330px !important;
                background: #ffffff;
                border-right: 1px solid #e7ecf4;
                box-shadow: 8px 0 24px rgba(15, 23, 42, 0.04);
            }

            section[data-testid="stSidebar"] > div {
                padding: 30px 18px 22px;
                background: #ffffff;
            }

            div[data-testid="stSidebarUserContent"] {
                height: calc(100vh - 48px);
                display: flex;
                flex-direction: column;
            }

            .alpha-brand {
                display: flex;
                align-items: center;
                gap: 12px;
                padding: 2px 8px 28px;
            }

            .alpha-mark {
                width: 26px;
                height: 26px;
                position: relative;
                border-radius: 8px;
                background: linear-gradient(135deg, #0b63f6 0%, #74a9ff 100%);
                box-shadow: 0 8px 18px rgba(11, 99, 246, 0.25);
            }

            .alpha-mark::after {
                content: "";
                position: absolute;
                top: 6px;
                left: 6px;
                width: 11px;
                height: 11px;
                border-top: 3px solid #ffffff;
                border-right: 3px solid #ffffff;
                transform: rotate(45deg);
            }

            .alpha-brand-name {
                color: var(--ap-ink);
                font-size: 26px;
                font-weight: 800;
                letter-spacing: 0;
            }

            .sidebar-label {
                margin: 28px 0 10px;
                color: var(--ap-ink);
                font-size: 15px;
                font-weight: 800;
            }

            .sidebar-label .hint {
                color: #98a2b3;
                font-size: 13px;
                font-weight: 700;
            }

            .sidebar-empty {
                margin: 4px 0 2px;
                padding: 18px 14px;
                border: 1px dashed #d7deea;
                border-radius: 12px;
                background: #fbfcff;
                color: #667085;
                font-size: 13px;
                line-height: 1.55;
            }

            .sidebar-bottom {
                margin-top: auto;
                padding-top: 20px;
                border-top: 1px solid #edf1f7;
            }

            .mypage-row {
                display: flex;
                align-items: center;
                gap: 10px;
                padding: 10px 12px;
                color: #667085;
                font-size: 14px;
                font-weight: 700;
            }

            .mypage-icon {
                width: 24px;
                height: 24px;
                border: 1px solid #cfd8e6;
                border-radius: 50%;
                display: inline-flex;
                align-items: center;
                justify-content: center;
                color: #7b8798;
                font-size: 12px;
                font-weight: 800;
            }

            div[data-testid="stSidebar"] .stButton,
            section[data-testid="stSidebar"] .stButton {
                margin-bottom: 10px;
            }

            section[data-testid="stSidebar"] .stButton > button {
                width: 100%;
                min-height: 48px;
                justify-content: flex-start;
                border-radius: 11px;
                border: 1px solid var(--ap-line);
                background: #ffffff;
                color: #344054;
                padding: 0 16px;
                font-size: 15px;
                font-weight: 800;
                box-shadow: 0 8px 20px rgba(15, 23, 42, 0.035);
                transition: all 120ms ease;
            }

            section[data-testid="stSidebar"] .stButton > button:hover {
                border-color: #a9c7ff;
                background: #f8fbff;
                color: var(--ap-blue-dark);
                box-shadow: 0 10px 22px rgba(11, 99, 246, 0.10);
            }

            section[data-testid="stSidebar"] .stButton > button[kind="primary"] {
                border-color: var(--ap-blue);
                background: linear-gradient(180deg, #1167ff 0%, #0557ea 100%);
                color: #ffffff;
                box-shadow: 0 12px 24px rgba(11, 99, 246, 0.24);
            }

            section[data-testid="stSidebar"] .stButton > button[kind="primary"]:hover {
                border-color: var(--ap-blue-dark);
                background: linear-gradient(180deg, #0f61f0 0%, #034fdb 100%);
                color: #ffffff;
            }

            section[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] {
                gap: 8px;
            }

            section[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] > div {
                flex: 1 1 0;
                min-width: 0;
            }

            section[data-testid="stSidebar"] [data-testid="stHorizontalBlock"] .stButton > button {
                min-height: 34px;
                justify-content: center;
                padding: 0 10px;
                border-radius: 10px;
                font-size: 13px;
                box-shadow: none;
            }

            section[data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] {
                border: 0;
                border-radius: 12px;
                background: transparent;
                box-shadow: none;
            }

            section[data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"] > div {
                padding: 0 5px 0 0;
            }

            section[data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"]::-webkit-scrollbar,
            section[data-testid="stSidebar"] [data-testid="stVerticalBlock"]::-webkit-scrollbar {
                width: 8px;
            }

            section[data-testid="stSidebar"] [data-testid="stVerticalBlockBorderWrapper"]::-webkit-scrollbar-thumb,
            section[data-testid="stSidebar"] [data-testid="stVerticalBlock"]::-webkit-scrollbar-thumb {
                background: #c9d2df;
                border-radius: 999px;
            }

            .main-shell {
                max-width: 1160px;
                margin: 22px auto 0;
                padding: 34px 38px;
                border: 1px solid #e2e8f0;
                border-radius: 18px;
                background: rgba(255, 255, 255, 0.88);
                box-shadow: 0 18px 50px rgba(15, 23, 42, 0.05);
            }

            .selection-row {
                display: flex;
                flex-wrap: wrap;
                gap: 8px;
                margin-bottom: 24px;
            }

            .selection-pill {
                display: inline-flex;
                align-items: center;
                min-height: 34px;
                padding: 0 14px;
                border-radius: 10px;
                background: #eef5ff;
                color: var(--ap-blue-dark);
                font-size: 14px;
                font-weight: 800;
            }

            .page-title {
                margin: 0 0 8px;
                color: var(--ap-ink);
                font-size: 32px;
                line-height: 1.25;
                font-weight: 850;
                letter-spacing: 0;
            }

            .page-copy {
                color: #475467;
                font-size: 17px;
                font-weight: 600;
            }
            .chair-report-header {
                display: flex;
                align-items: flex-start;
                justify-content: space-between;
                gap: 18px;
                margin-bottom: 18px;
            }
            .chair-report-pills {
                justify-content: flex-end;
                margin: 0;
            }
            .chair-report-body {
                margin-top: 18px;
                padding-top: 24px;
                border-top: 1px solid #e2e8f0;
                color: #344054;
                font-size: 15px;
                line-height: 1.78;
            }
            .chair-report-empty {
                margin-top: 18px;
                padding: 18px 16px;
                border: 1px dashed #d7deea;
                border-radius: 12px;
                background: #fbfcff;
                color: #667085;
                font-size: 14px;
                font-weight: 700;
            }
            .chair-report-body h2,
            .chair-report-body h3,
            .chair-report-body h4,
            .chair-report-body h5,
            .chair-report-body h6 {
                color: var(--ap-ink);
                letter-spacing: 0;
            }
            .chair-report-body h2 {
                margin: 4px 0 18px;
                font-size: 26px;
                line-height: 1.35;
                font-weight: 850;
            }
            .chair-report-body h3 {
                margin: 30px 0 12px;
                padding-top: 18px;
                border-top: 1px solid #edf1f7;
                font-size: 21px;
                line-height: 1.4;
                font-weight: 830;
            }
            .chair-report-body h4 {
                margin: 24px 0 10px;
                font-size: 17px;
                line-height: 1.45;
                font-weight: 800;
            }
            .chair-report-body p {
                margin: 0 0 14px;
            }
            .chair-report-body strong {
                color: #17213a;
                font-weight: 850;
            }
            .chair-report-body code {
                padding: 2px 6px;
                border-radius: 6px;
                background: #eef5ff;
                color: #084bd8;
                font-size: 0.92em;
            }
            .chair-report-body pre {
                overflow: auto;
                padding: 14px 16px;
                border: 1px solid #dfe5ef;
                border-radius: 10px;
                background: #f8fbff;
            }
            .chair-report-list {
                margin: 0 0 16px 0;
                padding-left: 22px;
            }
            .chair-report-list li {
                margin: 7px 0;
                padding-left: 3px;
            }
            .chair-report-body hr {
                border: 0;
                border-top: 1px solid #edf1f7;
                margin: 24px 0;
            }
            .metric-card {
                flex: 1 1 160px;
                padding: 16px 20px;
                border: 1px solid #e2e8f0;
                border-radius: 12px;
                background: #ffffff;
            }
            .metric-label {
                color: #667085;
                font-size: 13px;
                font-weight: 600;
                margin-bottom: 6px;
            }
            .metric-value {
                color: #17213a;
                font-size: 22px;
                font-weight: 800;
            }
            .metric-sub {
                color: #98a2b3;
                font-size: 12px;
                margin-top: 4px;
            }

            @media (max-width: 760px) {
                section[data-testid="stSidebar"] {
                    width: 300px !important;
                }

                .main-shell {
                    margin-top: 10px;
                    padding: 26px 22px;
                    border-radius: 14px;
                }

                .page-title {
                    font-size: 26px;
                }

                .chair-report-header {
                    display: block;
                }

                .chair-report-pills {
                    justify-content: flex-start;
                    margin-top: 12px;
                }
            }
        </style>
        """,
        unsafe_allow_html=True,
    )
