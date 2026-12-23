from datetime import date
import json
import os
from pathlib import Path
import re

from google import genai
from google.genai import types
import streamlit as st

# =============================
# 1. 画面の基本設定（Coocbot）
# =============================
st.set_page_config(
    page_title="Coocbot",
    page_icon="🍳",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .stApp {
        background: linear-gradient(180deg, #fff7ef 0%, #faf5ee 48%, #f3ece2 100%);
    }
    [data-testid="stHeader"] {
        background: transparent;
    }
    .block-container {
        max-width: 560px;
        padding-top: calc(env(safe-area-inset-top) + 2.4rem);
        padding-bottom: 3.2rem;
    }
    .header-style {
        background: linear-gradient(135deg, #e86a33 0%, #ff8c5a 58%, #1f6f68 155%);
        padding: 16px 20px;
        border-radius: 20px;
        color: #ffffff;
        text-align: center;
        font-weight: 800;
        font-size: 20px;
        letter-spacing: 0.02em;
        box-shadow: 0 10px 24px rgba(31, 41, 55, 0.14);
        margin-bottom: 14px;
    }
    .header-sub {
        font-size: 11.5px;
        font-weight: 500;
        opacity: 0.95;
        margin-top: 3px;
    }
    .stTabs [data-baseweb="tab-list"] {
        gap: 6px;
        background-color: #ebe1d5;
        padding: 4px;
        border-radius: 14px;
        margin-bottom: 14px;
    }
    .stTabs [data-baseweb="tab"] {
        flex: 1;
        border-radius: 10px;
        padding: 8px 6px;
        font-weight: 700;
        font-size: 13px;
        color: #5c4f46;
    }
    .stTabs [aria-selected="true"] {
        background-color: #ffffff !important;
        color: #c84b1b !important;
        box-shadow: 0 2px 8px rgba(45, 30, 20, 0.08);
    }

    /* プライマリボタン（通常操作＝オレンジ） */
    .stButton>button[kind="primary"],
    .stFormSubmitButton>button {
        background: linear-gradient(135deg, #e86a33 0%, #f47d47 100%);
        color: #ffffff;
        border-radius: 13px;
        font-weight: 700;
        border: none;
        min-height: 45px;
        width: 100%;
        box-shadow: 0 4px 12px rgba(232, 106, 51, 0.24);
        transition: transform 0.12s ease, filter 0.15s ease;
    }
    .stButton>button[kind="primary"]:hover,
    .stFormSubmitButton>button:hover {
        filter: brightness(0.95);
        color: #ffffff;
    }

    /* AIアクション専用ボタン（青緑＝AIの入口を明確化） */
    .ai-cta .stButton>button {
        background: linear-gradient(135deg, #175c56 0%, #248279 100%) !important;
        color: #ffffff !important;
        border-radius: 14px !important;
        font-weight: 800 !important;
        min-height: 50px !important;
        box-shadow: 0 6px 16px rgba(23, 92, 86, 0.28) !important;
    }
    .ai-cta .stButton>button:hover {
        filter: brightness(0.94) !important;
        color: #ffffff !important;
    }

    /* セカンダリボタン */
    .stButton>button[kind="secondary"] {
        background-color: #ffffff;
        color: #5c4f46;
        border: 1px solid #dfd2c3;
        border-radius: 11px;
        font-weight: 600;
        font-size: 12.5px;
        min-height: 36px;
        width: 100%;
        box-shadow: none;
    }
    .stButton>button[kind="secondary"]:hover {
        background-color: #fff6f0;
        color: #c84b1b;
        border-color: #f39d75;
    }

    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #ffffff;
        border: 1px solid #e9dccd !important;
        border-radius: 18px !important;
        padding: 4px 6px;
        margin-bottom: 12px;
        box-shadow: 0 4px 14px rgba(45, 30, 20, 0.04);
    }

    .ai-hero {
        background: linear-gradient(135deg, #153e3b 0%, #1f6f68 100%);
        color: #ffffff;
        border-radius: 18px;
        padding: 16px 18px;
        margin-bottom: 12px;
        box-shadow: 0 8px 20px rgba(21, 62, 59, 0.18);
    }
    .ai-hero-tag {
        display: inline-block;
        font-size: 10.5px;
        font-weight: 800;
        letter-spacing: 0.06em;
        background: rgba(255, 255, 255, 0.18);
        padding: 3px 9px;
        border-radius: 999px;
        margin-bottom: 6px;
    }
    .ai-hero-title {
        font-size: 18px;
        font-weight: 800;
        line-height: 1.3;
    }
    .ai-hero-sub {
        font-size: 12px;
        opacity: 0.92;
        margin-top: 4px;
    }
    .ai-pill-row {
        margin-top: 10px;
    }
    .ai-pill {
        display: inline-block;
        font-size: 11.5px;
        font-weight: 700;
        background: #ffffff;
        color: #153e3b;
        border-radius: 999px;
        padding: 3px 10px;
        margin: 0 5px 4px 0;
    }

    .summary-strip {
        display: flex;
        gap: 8px;
        margin-bottom: 12px;
    }
    .summary-pill {
        flex: 1;
        background: #ffffff;
        border: 1px solid #e9dccd;
        border-radius: 14px;
        padding: 10px;
        text-align: center;
    }
    .summary-num {
        font-size: 19px;
        font-weight: 800;
        color: #1f1a17;
        line-height: 1.15;
    }
    .summary-lbl {
        font-size: 11px;
        color: #6e6259;
        margin-top: 2px;
    }
    .food-card {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 10px;
        padding: 12px 14px;
        border-radius: 15px;
        background-color: #ffffff;
        border: 1px solid #e9dccd;
        border-left-width: 5px;
    }
    .food-name {
        font-size: 15.5px;
        font-weight: 800;
        color: #1f1a17;
    }
    .food-meta {
        font-size: 12px;
        color: #6e6259;
        margin-top: 2px;
    }
    .food-badge {
        flex-shrink: 0;
        font-size: 11.5px;
        font-weight: 700;
        padding: 5px 10px;
        border-radius: 999px;
        white-space: nowrap;
    }
    .ing-chip {
        display: inline-block;
        background-color: #eef7f6;
        border: 1px solid #b8dbd7;
        color: #153e3b;
        border-radius: 999px;
        padding: 5px 12px;
        font-size: 13px;
        margin: 0 6px 8px 0;
    }
    [data-testid="stExpander"] {
        background-color: #ffffff;
        border: 1px solid #e9dccd;
        border-radius: 16px;
        margin-bottom: 12px;
        box-shadow: 0 4px 12px rgba(45, 30, 20, 0.04);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="header-style">
        🍳 Coocbot
        <div class="header-sub">期限管理 × AI写真OCR × AI献立</div>
    </div>
    """,
    unsafe_allow_html=True,
)

# =============================
# 2. 永続化ファイル・表記ゆれ辞書
# =============================
DATA_FILE = Path(__file__).with_name("inventory.json")

INGREDIENT_ALIASES = {
    "たまご": "卵",
    "玉子": "卵",
    "生卵": "卵",
    "ゆで卵": "卵",
    "豚バラ": "豚肉",
    "豚こま": "豚肉",
    "豚ロース": "豚肉",
    "合いびき肉": "ひき肉",
    "合挽き肉": "ひき肉",
    "豚ひき肉": "ひき肉",
    "牛ひき肉": "ひき肉",
    "人参": "にんじん",
    "ニンジン": "にんじん",
    "たまねぎ": "玉ねぎ",
    "タマネギ": "玉ねぎ",
    "キャベツ玉": "キャベツ",
    "カットキャベツ": "キャベツ",
    "ミルク": "牛乳",
    "低脂肪乳": "牛乳",
    "ねぎ": "長ねぎ",
    "ネギ": "長ねぎ",
    "青ねぎ": "長ねぎ",
    "鶏もも": "鶏肉",
    "鶏むね": "鶏肉",
    "鶏ささみ": "鶏肉",
}

DEFAULT_INVENTORY = [
    {"name": "豚肉", "limit": "今日まで"},
    {"name": "キャベツ", "limit": "明日まで"},
    {"name": "卵", "limit": "2026/12/25"},
]

MODEL_CANDIDATES = [
    "gemini-3.5-flash-lite",
    "gemini-2.5-flash-lite",
]


# =============================
# 3. ヘルパー関数
# =============================
def normalize_ingredient(name: str) -> str:
    cleaned = name.strip()
    return INGREDIENT_ALIASES.get(cleaned, cleaned)


def format_diff_label(diff: int) -> str:
    if diff < 0:
        return f"期限切れ（{-diff}日超過）"
    if diff == 0:
        return "今日まで"
    if diff == 1:
        return "明日まで"
    return f"あと{diff}日"


def parse_limit_days(limit_text: str) -> tuple[int | None, str]:
    text = (limit_text or "").strip()
    today = date.today()

    if not text:
        return None, "期限未設定"
    if any(k in text for k in ["期限切れ", "昨日"]):
        return -1, "期限切れ"
    if any(k in text for k in ["今日", "本日", "当日"]):
        return 0, "今日まで"
    if "明後日" in text:
        return 2, "明後日まで"
    if "明日" in text:
        return 1, "明日まで"

    m_weeks = re.search(r"(\d+)\s*週間後", text)
    if m_weeks:
        diff = int(m_weeks.group(1)) * 7
        return diff, format_diff_label(diff)

    m_days = re.search(r"(\d+)\s*日後", text)
    if m_days:
        diff = int(m_days.group(1))
        return diff, format_diff_label(diff)

    m_full = re.search(
        r"(\d{4})\s*(?:[/-]|年)\s*(\d{1,2})\s*(?:[/-]|月)\s*(\d{1,2})日?",
        text,
    )
    if m_full:
        try:
            target = date(
                int(m_full.group(1)),
                int(m_full.group(2)),
                int(m_full.group(3)),
            )
            diff = (target - today).days
            return diff, format_diff_label(diff)
        except ValueError:
            return None, "日付形式を確認"

    m_md = re.search(r"(\d{1,2})\s*(?:[/-]|月)\s*(\d{1,2})日?", text)
    if m_md:
        month, day = int(m_md.group(1)), int(m_md.group(2))
        year = today.year
        try:
            target = date(year, month, day)
            if (target - today).days < -180:
                target = date(year + 1, month, day)
            diff = (target - today).days
            return diff, format_diff_label(diff)
        except ValueError:
            return None, "日付形式を確認"

    return None, "期限メモ"


def get_badge_style(days: int | None) -> tuple[str, str, str, str]:
    if days is not None and days < 0:
        return "#d93025", "#fce8e6", "#b3261e", "期限切れ"
    if days == 0:
        return "#e86a33", "#fff0e8", "#b94616", "今日まで"
    if days == 1:
        return "#d97706", "#fef7e0", "#a16207", "明日まで"
    return "#1f6f68", "#e6f3f1", "#15524c", "余裕あり"


def load_inventory() -> list[dict]:
    if DATA_FILE.exists():
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
        except (json.JSONDecodeError, OSError):
            pass
    save_inventory(DEFAULT_INVENTORY)
    return [dict(item) for item in DEFAULT_INVENTORY]


def save_inventory(items: list[dict]) -> None:
    DATA_FILE.write_text(
        json.dumps(items, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def upsert_inventory_item(name_raw: str, limit_text: str) -> tuple[bool, str]:
    name = normalize_ingredient(name_raw)
    cleaned_limit = limit_text.strip()
    if not name:
        return False, "食材名を入力してください。"
    if not cleaned_limit:
        return False, "賞味期限を入力してください。"
    if len(name) > 30 or len(cleaned_limit) > 30:
        return False, "入力は30文字以内でお願いします。"

    existing = next(
        (
            row
            for row in st.session_state["inventory"]
            if normalize_ingredient(row["name"]) == name
        ),
        None,
    )
    if existing:
        existing["name"] = name
        existing["limit"] = cleaned_limit
        save_inventory(st.session_state["inventory"])
        return True, f"「{name}」の賞味期限を「{cleaned_limit}」に更新しました！"

    st.session_state["inventory"].append({"name": name, "limit": cleaned_limit})
    save_inventory(st.session_state["inventory"])
    return True, f"「{name}」を登録しました！"


def register_ingredients_bulk(name_raw: str, limit_text: str) -> tuple[bool, str]:
    parts = [p.strip() for p in re.split(r"[、,，]", name_raw or "") if p.strip()]
    if not parts:
        return False, "食材名を入力してください。"
    cleaned_limit = (limit_text or "").strip()
    if not cleaned_limit:
        return False, "賞味期限を入力してください。"

    messages = []
    for part in parts:
        ok, msg = upsert_inventory_item(part, cleaned_limit)
        if not ok:
            return False, msg
        messages.append(msg)

    if len(parts) == 1:
        return True, messages[0]
    return True, f"{len(parts)}件の食材を登録・更新しました！"


def get_api_key() -> str:
    env_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if env_key:
        return env_key
    try:
        secret_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
        if secret_key:
            return secret_key
    except Exception:
        pass
    return st.session_state.get("runtime_api_key", "").strip()


def to_text_list(values: list) -> list[str]:
    result = []
    for v in values or []:
        if isinstance(v, dict):
            text = str(
                v.get("name")
                or v.get("step")
                or v.get("text")
                or next(iter(v.values()), "")
            ).strip()
        else:
            text = str(v).strip()
        if text:
            result.append(text)
    return result


def is_transient_error(err: Exception) -> bool:
    msg = str(err).upper()
    return any(
        code in msg
        for code in ["503", "UNAVAILABLE", "HIGH DEMAND", "429", "RESOURCE_EXHAUSTED"]
    )


def generate_with_fallback(client: genai.Client, contents: list | str) -> str:
    last_err = None
    for model_name in MODEL_CANDIDATES:
        try:
            response = client.models.generate_content(
                model=model_name,
                contents=contents,
                config={"response_mime_type": "application/json"},
            )
            return (response.text or "").strip()
        except Exception as e:
            last_err = e
            if not is_transient_error(e):
                raise
    raise last_err


def format_friendly_ai_error(err: Exception) -> str:
    if is_transient_error(err):
        return "現在Geminiサーバーが混み合っています。数十秒ほど待ってからもう一度試してください。"
    return f"AI呼び出しでエラーが出ました: {err}"


def extract_ingredients_from_photo(
    api_key: str,
    image_bytes: bytes,
    mime_type: str,
) -> list[dict]:
    client = genai.Client(api_key=api_key)
    prompt = """
冷蔵庫の中身を写した写真、または商品パッケージの賞味期限表示から、確認できる食材をリストアップしてください。
不鮮明で確信が持てないものは無理に含めないでください。
賞味期限が書かれていれば「YYYY/MM/DD」（例: 2026/12/25）で記載し、書かれていなければ一般的な目安を「明日まで」「3日後」「1週間後」などの短いメモで入れてください。

出力は必ず次のJSON形式のみで返してください（コードブロックや前置きは不要）:
{
  "items": [
    {"name": "食材名", "limit": "賞味期限または目安"}
  ]
}
"""
    raw_text = generate_with_fallback(
        client=client,
        contents=[
            types.Part.from_bytes(data=image_bytes, mime_type=mime_type or "image/jpeg"),
            prompt,
        ],
    )
    parsed = json.loads(raw_text)
    items = parsed.get("items", []) if isinstance(parsed, dict) else []

    cleaned = []
    for item in items:
        if not isinstance(item, dict):
            continue
        name = normalize_ingredient(str(item.get("name", "")))
        limit_text = str(item.get("limit", "3日後")).strip() or "3日後"
        if name:
            cleaned.append({"register": True, "name": name[:30], "limit": limit_text[:30]})
    return cleaned


def generate_ai_recipes(
    api_key: str,
    inventory: list[dict],
    category: str,
    servings: str,
    max_missing: int,
    dish_hint: str,
) -> dict:
    client = genai.Client(api_key=api_key)

    sorted_items = []
    for item in inventory:
        norm_name = normalize_ingredient(item["name"])
        days, label = parse_limit_days(item.get("limit", ""))
        sorted_items.append(
            {
                "name": norm_name,
                "limit": item.get("limit", ""),
                "status": label,
                "days_left": days,
            }
        )
    sorted_items.sort(key=lambda x: x["days_left"] if x["days_left"] is not None else 9999)

    hint_line = f"希望メニューのヒント: {dish_hint}" if dish_hint.strip() else "希望メニューのヒント: なし"
    prompt = f"""
あなたは優秀な家庭料理アドバイザーです。
以下の冷蔵庫の食材リストをもとに、賞味期限が近い食材を優先して活かせるレシピを3つ提案してください。

ジャンル指定: {category}
分量目安: {servings}
買い足しOKな不足食材数の上限: {max_missing}品まで
{hint_line}

分量ルール:
- 材料・調味料はすべて「{servings}」基準で具体的に書いてください。
- グラム数（例: 150g）、個数（例: 2個）、大さじ（例: 大さじ1.5）、小さじ（例: 小さじ1）、適量・少々など、調理時に迷わない単位を必ず明記してください。

冷蔵庫の食材:
{json.dumps(sorted_items, ensure_ascii=False, indent=2)}

出力は必ず次のJSON形式のみで返してください（コードブロックや前置きは不要）:
{{
  "recipes": [
    {{
      "title": "料理名",
      "category": "ジャンル",
      "servings": "{servings}",
      "cooking_time": "約15分",
      "ingredients": [
        {{"name": "食材または調味料名", "amount": "150g / 大さじ1 など"}}
      ],
      "used_ingredients": ["使う手持ち食材"],
      "missing_ingredients": ["買い足し候補（上限以内）"],
      "reason": "期限優先や希望に合う理由を1文で",
      "steps": ["手順1（火加減や分量の目安を含める）", "手順2", "手順3"]
    }}
  ]
}}
"""
    raw_text = generate_with_fallback(client=client, contents=prompt)
    return json.loads(raw_text)


if "inventory" not in st.session_state:
    st.session_state["inventory"] = load_inventory()
if "confirm_delete_idx" not in st.session_state:
    st.session_state["confirm_delete_idx"] = None
if "scanned_items" not in st.session_state:
    st.session_state["scanned_items"] = []
if "photo_box_open" not in st.session_state:
    st.session_state["photo_box_open"] = False
if "flash_message" not in st.session_state:
    st.session_state["flash_message"] = ""
if "dish_hint_preset" not in st.session_state:
    st.session_state["dish_hint_preset"] = ""

# =============================
# 4. タブ構成
# =============================
tab1, tab2, tab3 = st.tabs(["➕ 食材登録", "📋 食材一覧", "✨ AIレシピ"])

# --- タブ1: 食材登録 ---
with tab1:
    if st.session_state["flash_message"]:
        st.success(st.session_state["flash_message"])
        st.session_state["flash_message"] = ""

    top_left, top_right = st.columns([3.1, 1.5], vertical_alignment="center")
    with top_left:
        st.subheader("食材を登録")
    with top_right:
        label_btn = "閉じる" if st.session_state["photo_box_open"] else "AI写真登録"
        if st.button(label_btn, key="toggle_photo_box", type="secondary"):
            st.session_state["photo_box_open"] = not st.session_state["photo_box_open"]
            st.rerun()

    with st.container(border=True):
        with st.form("add_food_form", clear_on_submit=True):
            food_name_raw = st.text_input("食材名（例: 卵、たまご、ひき肉）")
            food_limit = st.text_input("賞味期限（例: 今日まで、明日まで、2026/12/25）")
            submitted = st.form_submit_button("登録する", type="primary")

            if submitted:
                ok, msg = register_ingredients_bulk(food_name_raw, food_limit)
                if ok:
                    st.session_state["flash_message"] = msg
                    st.toast(msg)
                    st.rerun()
                else:
                    st.warning(msg)

    if st.session_state["photo_box_open"]:
        with st.container(border=True):
            st.markdown("**AI写真読み取り（撮影・選択）**")

            uploaded_photo = st.file_uploader(
                "写真を撮る、またはライブラリから選択",
                type=["jpg", "jpeg", "png", "webp"],
                key="fridge_upload",
            )

            api_key_for_scan = get_api_key()
            if uploaded_photo is not None:
                st.markdown('<div class="ai-cta">', unsafe_allow_html=True)
                scan_clicked = st.button("AIでこの写真から食材を読み取る")
                st.markdown("</div>", unsafe_allow_html=True)
                if scan_clicked:
                    if not api_key_for_scan:
                        st.error("先に「AIレシピ」タブ（またはシークレット設定）でGemini APIキーを設定してください。")
                    else:
                        with st.spinner("Geminiが冷蔵庫の食材を解析中..."):
                            try:
                                img_bytes = uploaded_photo.getvalue()
                                mime = getattr(uploaded_photo, "type", None) or "image/jpeg"
                                detected = extract_ingredients_from_photo(
                                    api_key=api_key_for_scan,
                                    image_bytes=img_bytes,
                                    mime_type=mime,
                                )
                                st.session_state["scanned_items"] = detected
                                if not detected:
                                    st.info("食材を特定できませんでした。明るい場所で撮り直してみてください。")
                            except json.JSONDecodeError:
                                st.error("解析結果の読み取りに失敗しました。もう一度試してください。")
                            except Exception as e:
                                st.error(format_friendly_ai_error(e))

    if st.session_state["scanned_items"]:
        with st.container(border=True):
            st.markdown("**読み取り候補（チェック・修正して登録）**")
            edited_rows = st.data_editor(
                st.session_state["scanned_items"],
                num_rows="dynamic",
                use_container_width=True,
                column_config={
                    "register": st.column_config.CheckboxColumn("登録", default=True),
                    "name": st.column_config.TextColumn("食材名"),
                    "limit": st.column_config.TextColumn("賞味期限の目安"),
                },
                key="scanned_editor",
            )
            if st.button("選択した食材を一覧に追加", type="primary"):
                added_count = 0
                for row in edited_rows:
                    if not isinstance(row, dict) or not row.get("register", True):
                        continue
                    ok, _ = upsert_inventory_item(
                        str(row.get("name", "")),
                        str(row.get("limit", "")),
                    )
                    if ok:
                        added_count += 1
                if added_count > 0:
                    msg = f"{added_count}件の食材を反映しました！「食材一覧」タブで確認できます。"
                    st.session_state["scanned_items"] = []
                    st.session_state["photo_box_open"] = False
                    st.session_state["flash_message"] = msg
                    st.toast(msg)
                    st.rerun()
                else:
                    st.warning("登録できる有効な食材がありませんでした。")

# --- タブ2: 食材一覧 ---
with tab2:
    st.subheader("冷蔵庫の中身")
    inventory = st.session_state["inventory"]

    if not inventory:
        st.info("登録されている食材はありません。")
    else:
        indexed = []
        for idx, item in enumerate(inventory):
            days, label = parse_limit_days(item.get("limit", ""))
            sort_key = days if days is not None else 9999
            indexed.append((sort_key, days, label, idx, item))
        indexed.sort(key=lambda x: (x[0], x[3]))

        expired_count = sum(1 for _, days, _, _, _ in indexed if days is not None and days < 0)
        urgent_count = sum(1 for _, days, _, _, _ in indexed if days is not None and 0 <= days <= 1)

        st.markdown(
            f"""
            <div class="summary-strip">
                <div class="summary-pill">
                    <div class="summary-num">{len(indexed)}</div>
                    <div class="summary-lbl">登録数</div>
                </div>
                <div class="summary-pill">
                    <div class="summary-num" style="color:#d93025;">{expired_count}</div>
                    <div class="summary-lbl">期限切れ</div>
                </div>
                <div class="summary-pill">
                    <div class="summary-num" style="color:#c84b1b;">{urgent_count}</div>
                    <div class="summary-lbl">今日・明日</div>
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        for _, days, label, orig_idx, item in indexed:
            border_color, badge_bg, badge_fg, badge_text = get_badge_style(days)
            with st.container(border=True):
                st.markdown(
                    f"""
                    <div class="food-card" style="border:none; border-left:5px solid {border_color}; padding:6px 8px;">
                        <div>
                            <div class="food-name">{item['name']}</div>
                            <div class="food-meta">{item['limit']}（{label}）</div>
                        </div>
                        <div class="food-badge" style="background-color: {badge_bg}; color: {badge_fg};">
                            {badge_text}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
                if st.session_state["confirm_delete_idx"] == orig_idx:
                    c_yes, c_no = st.columns(2)
                    with c_yes:
                        if st.button("削除を確定", key=f"yes_{orig_idx}", type="primary"):
                            st.session_state["inventory"].pop(orig_idx)
                            st.session_state["confirm_delete_idx"] = None
                            save_inventory(st.session_state["inventory"])
                            st.rerun()
                    with c_no:
                        if st.button("キャンセル", key=f"no_{orig_idx}", type="secondary"):
                            st.session_state["confirm_delete_idx"] = None
                            st.rerun()
                else:
                    if st.button("削除", key=f"del_{orig_idx}", type="secondary"):
                        st.session_state["confirm_delete_idx"] = orig_idx
                        st.rerun()

    st.divider()
    if st.button("初期サンプルデータに戻す", type="secondary"):
        st.session_state["inventory"] = [dict(x) for x in DEFAULT_INVENTORY]
        st.session_state["confirm_delete_idx"] = None
        save_inventory(st.session_state["inventory"])
        st.rerun()

# --- タブ3: AIレシピ ---
with tab3:
    inventory = st.session_state["inventory"]
    urgent_items = []
    for item in inventory:
        days, _ = parse_limit_days(item.get("limit", ""))
        if days is not None and days <= 1:
            norm = normalize_ingredient(item.get("name", ""))
            if norm and norm not in urgent_items:
                urgent_items.append(norm)

    pills_html = "".join(f'<span class="ai-pill">優先: {n}</span>' for n in urgent_items[:4])
    if not pills_html and inventory:
        sample_names = [normalize_ingredient(x.get("name", "")) for x in inventory[:3]]
        pills_html = "".join(f'<span class="ai-pill">{n}</span>' for n in sample_names if n)

    st.markdown(
        f"""
        <div class="ai-hero">
            <div class="ai-hero-tag">GEMINI RECIPE ENGINE</div>
            <div class="ai-hero-title">冷蔵庫の食材から、今すぐ作れる3案を提案</div>
            <div class="ai-hero-sub">期限が近い食材を自動で最優先。分量・手順・買い足し候補まで出力します。</div>
            <div class="ai-pill-row">{pills_html or '<span class="ai-pill">食材を登録すると自動連動</span>'}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    api_key = get_api_key()
    if not api_key:
        st.info("環境変数 `GEMINI_API_KEY` が未設定のため、ここで一時入力して試せます。")
        temp_key = st.text_input("Gemini APIキー（このセッションのみ）", type="password")
        if temp_key:
            st.session_state["runtime_api_key"] = temp_key.strip()
            api_key = temp_key.strip()

    p1, p2, p3 = st.columns(3)
    with p1:
        if st.button("炒め物系", key="preset_stir", type="secondary"):
            st.session_state["dish_hint_preset"] = "炒め物"
            st.rerun()
    with p2:
        if st.button("丼・ご飯もの", key="preset_bowl", type="secondary"):
            st.session_state["dish_hint_preset"] = "丼もの"
            st.rerun()
    with p3:
        if st.button("スープ・鍋", key="preset_soup", type="secondary"):
            st.session_state["dish_hint_preset"] = "スープ"
            st.rerun()

    with st.container(border=True):
        col_cat, col_srv = st.columns(2)
        with col_cat:
            category = st.selectbox(
                "作りたいジャンル",
                ["おまかせ", "和食", "洋食", "中華", "時短・簡単", "ヘルシー"],
            )
        with col_srv:
            servings = st.selectbox(
                "分量目安",
                ["1人前", "2人前", "3〜4人前"],
            )

        max_missing = st.slider("買い足しOKな不足食材数の上限", 0, 5, 2)
        dish_hint = st.text_input(
            "作りたい料理の希望（任意・例: ハンバーグ、カレー）",
            value=st.session_state["dish_hint_preset"],
        )

    st.markdown('<div class="ai-cta">', unsafe_allow_html=True)
    ai_submit = st.button("AIにレシピを提案してもらう")
    st.markdown("</div>", unsafe_allow_html=True)

    if ai_submit:
        if not inventory:
            st.warning("まずは「食材登録」タブから食材を追加してください。")
        elif not api_key:
            st.error("APIキーを入力するか、環境変数 `GEMINI_API_KEY` を設定してください。")
        else:
            with st.spinner("Geminiが分量つきレシピを考えています..."):
                try:
                    result = generate_ai_recipes(
                        api_key=api_key,
                        inventory=inventory,
                        category=category,
                        servings=servings,
                        max_missing=max_missing,
                        dish_hint=dish_hint,
                    )
                    recipes = result.get("recipes", [])
                    if not recipes:
                        st.info("提案が返りませんでした。条件を緩めてもう一度試してみてください。")
                    else:
                        st.success(f"{len(recipes)}件のAIレシピを提案しました！")
                        for rec in recipes:
                            title = rec.get("title", "おすすめレシピ")
                            rec_cat = rec.get("category", category)
                            rec_srv = rec.get("servings", servings)
                            cook_time = rec.get("cooking_time", "")
                            ingredients = rec.get("ingredients", [])
                            used = to_text_list(rec.get("used_ingredients", []))
                            missing = to_text_list(rec.get("missing_ingredients", []))
                            reason = str(rec.get("reason", "")).strip()
                            steps = to_text_list(rec.get("steps", []))

                            meta_parts = [rec_cat, rec_srv]
                            if cook_time:
                                meta_parts.append(str(cook_time))

                            with st.expander(f"✨ {title}（{' / '.join(meta_parts)}）", expanded=True):
                                if reason:
                                    st.caption(reason)

                                if ingredients:
                                    st.markdown("**材料・調味料**")
                                    chips_html = "".join(
                                        f'<span class="ing-chip">{ing.get("name", "")}：<b>{ing.get("amount", "")}</b></span>'
                                        for ing in ingredients
                                        if isinstance(ing, dict)
                                    )
                                    st.markdown(chips_html, unsafe_allow_html=True)

                                if used:
                                    st.write(f"**手持ちで使う食材:** {', '.join(used)}")
                                if missing:
                                    st.write(f"**買い足し候補:** {', '.join(missing)}")
                                if steps:
                                    formatted_steps = []
                                    for i, s in enumerate(steps):
                                        cleaned_step = re.sub(r"^\s*\d+[.)．]\s*", "", s).lstrip()
                                        formatted_steps.append(f"{i + 1}. {cleaned_step}")
                                    st.markdown("**作り方:**\n" + "\n".join(formatted_steps))
                except json.JSONDecodeError:
                    st.error("AIの返答をJSONとして読み取れませんでした。もう一度押してみてください。")
                except Exception as e:
                    st.error(format_friendly_ai_error(e))
