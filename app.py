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
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=Noto+Sans+JP:wght@400;500;700;800&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', 'Noto Sans JP', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    .stApp {
        background: #faf7f3;
    }
    [data-testid="stHeader"] {
        background: transparent;
    }
    .block-container {
        max-width: 540px;
        padding-top: calc(env(safe-area-inset-top) + 2.2rem);
        padding-bottom: 3.5rem;
    }

    .brand-eyebrow {
        font-size: 12.5px;
        font-weight: 700;
        color: #e05a2b;
        letter-spacing: 0.02em;
        margin-bottom: 2px;
    }
    .page-title {
        font-size: 26px;
        font-weight: 800;
        color: #1c1917;
        letter-spacing: -0.02em;
        line-height: 1.2;
        margin: 0;
    }
    .page-subtitle {
        font-size: 13px;
        color: #78716c;
        margin-top: 4px;
        margin-bottom: 14px;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
        background-color: #efe8df;
        padding: 4px;
        border-radius: 12px;
        margin-bottom: 16px;
    }
    .stTabs [data-baseweb="tab"] {
        flex: 1;
        border-radius: 9px;
        padding: 8px 6px;
        font-weight: 700;
        font-size: 13px;
        color: #57534e;
    }
    .stTabs [aria-selected="true"] {
        background-color: #ffffff !important;
        color: #1c1917 !important;
        box-shadow: 0 1px 4px rgba(28, 25, 23, 0.08);
    }

    /* スマホでも横並びを維持しやすくする */
    [data-testid="stHorizontalBlock"] {
        flex-wrap: nowrap !important;
        gap: 8px !important;
        align-items: center !important;
    }

    .stButton>button[kind="primary"],
    .stFormSubmitButton>button {
        background-color: #e05a2b;
        color: #ffffff;
        border-radius: 12px;
        font-weight: 700;
        font-size: 14px;
        border: none;
        min-height: 46px;
        width: 100%;
        box-shadow: 0 4px 12px rgba(224, 90, 43, 0.18);
        transition: background-color 0.15s ease, transform 0.1s ease;
    }
    .stButton>button[kind="primary"]:hover,
    .stFormSubmitButton>button:hover {
        background-color: #c94b20;
        color: #ffffff;
    }
    .stButton>button[kind="primary"]:active,
    .stFormSubmitButton>button:active {
        transform: scale(0.99);
    }

    .stButton>button[kind="secondary"] {
        background-color: #ffffff;
        color: #44403c;
        border: 1px solid #e7dfd5;
        border-radius: 10px;
        font-weight: 600;
        font-size: 12px;
        min-height: 36px;
        padding: 0 8px;
        width: 100%;
        white-space: nowrap;
        box-shadow: none;
    }
    .stButton>button[kind="secondary"]:hover {
        background-color: #fff6f1;
        color: #c94b20;
        border-color: #f3b59b;
    }

    .flat-row {
        display: flex;
        justify-content: space-between;
        align-items: center;
        gap: 8px;
        padding: 11px 12px;
        background-color: #ffffff;
        border: 1px solid #ece4da;
        border-left-width: 4px;
        border-radius: 12px;
    }
    .flat-name {
        font-size: 15px;
        font-weight: 700;
        color: #1c1917;
        line-height: 1.25;
    }
    .flat-sub {
        font-size: 11px;
        color: #78716c;
        margin-top: 2px;
    }
    .flat-badge {
        flex-shrink: 0;
        font-size: 11px;
        font-weight: 700;
        padding: 4px 8px;
        border-radius: 999px;
        white-space: nowrap;
    }

    .ing-chip {
        display: inline-block;
        background-color: #faf7f3;
        border: 1px solid #e7dfd5;
        color: #292524;
        border-radius: 999px;
        padding: 4px 11px;
        font-size: 12.5px;
        margin: 0 6px 6px 0;
    }
    [data-testid="stVerticalBlockBorderWrapper"] {
        background-color: #ffffff;
        border: 1px solid #ece4da !important;
        border-radius: 14px !important;
        margin-bottom: 10px;
    }
    [data-testid="stExpander"] {
        background-color: #ffffff;
        border: 1px solid #ece4da;
        border-radius: 14px;
        margin-bottom: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# =============================
# 2. 永続化ファイル・表記ゆれ辞書・モデル候補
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
    cleaned = (name or "").strip()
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
        return "#dc2626", "#fef2f2", "#b91c1c", "期限切れ"
    if days == 0:
        return "#e05a2b", "#fff3ec", "#c2410c", "今日まで"
    if days == 1:
        return "#d97706", "#fffbeb", "#b45309", "明日まで"
    return "#16a34a", "#f0fdf4", "#15803d", "余裕あり"


def load_inventory() -> list[dict]:
    if DATA_FILE.exists():
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return [row for row in data if isinstance(row, dict)]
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
    cleaned_limit = (limit_text or "").strip()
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
            if normalize_ingredient(str(row.get("name", ""))) == name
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
        norm_name = normalize_ingredient(str(item.get("name", "")))
        days, label = parse_limit_days(str(item.get("limit", "")))
        sorted_items.append(
            {
                "name": norm_name,
                "limit": str(item.get("limit", "")),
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


# セッション状態初期化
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
if "draft_limit" not in st.session_state:
    st.session_state["draft_limit"] = ""

st.markdown('<div class="brand-eyebrow">Coocbot</div>', unsafe_allow_html=True)

# =============================
# 4. タブ構成（左から：食材登録 / 中身 / AI）
# =============================
tab_add, tab_list, tab_recipe = st.tabs(["食材登録", "中身", "AI"])

# --- タブ1: 食材登録 ---
with tab_add:
    st.markdown('<h1 class="page-title">食材を登録</h1>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">読点で複数入力OK。写真からラベル読み取りもできます</div>', unsafe_allow_html=True)

    if st.session_state["flash_message"]:
        st.success(st.session_state["flash_message"])
        st.session_state["flash_message"] = ""

    top_l, top_r = st.columns([2.6, 1.4], vertical_alignment="center")
    with top_l:
        st.markdown("**写真から読み取る**")
    with top_r:
        photo_btn_label = "閉じる" if st.session_state["photo_box_open"] else "＋ 写真登録"
        if st.button(photo_btn_label, key="toggle_photo", type="secondary"):
            st.session_state["photo_box_open"] = not st.session_state["photo_box_open"]
            st.rerun()

    if st.session_state["photo_box_open"]:
        with st.container(border=True):
            uploaded_photo = st.file_uploader(
                "写真を撮る、またはライブラリから選択",
                type=["jpg", "jpeg", "png", "webp"],
                key="fridge_upload",
            )
            api_key_for_scan = get_api_key()
            if uploaded_photo is not None:
                if st.button("この写真から食材を読み取る", type="primary"):
                    if not api_key_for_scan:
                        st.error("先に「AI」タブでGemini APIキーを設定してください。")
                    else:
                        with st.spinner("写真を解析中..."):
                            try:
                                detected = extract_ingredients_from_photo(
                                    api_key=api_key_for_scan,
                                    image_bytes=uploaded_photo.getvalue(),
                                    mime_type=getattr(uploaded_photo, "type", None) or "image/jpeg",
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
                    msg = f"{added_count}件の食材を反映しました！"
                    st.session_state["scanned_items"] = []
                    st.session_state["photo_box_open"] = False
                    st.session_state["flash_message"] = msg
                    st.toast(msg)
                    st.rerun()
                else:
                    st.warning("登録できる有効な食材がありませんでした。")

    q1, q2, q3 = st.columns(3)
    with q1:
        if st.button("今日", key="quick_today", type="secondary"):
            st.session_state["draft_limit"] = "今日まで"
            st.rerun()
    with q2:
        if st.button("明日", key="quick_tomorrow", type="secondary"):
            st.session_state["draft_limit"] = "明日まで"
            st.rerun()
    with q3:
        if st.button("1週間後", key="quick_week", type="secondary"):
            st.session_state["draft_limit"] = "1週間後"
            st.rerun()

    with st.container(border=True):
        with st.form("add_food_form", clear_on_submit=True):
            food_name_raw = st.text_input("食材名（例: 卵、たまご、ひき肉）")
            food_limit = st.text_input(
                "賞味期限",
                value=st.session_state["draft_limit"],
                placeholder="今日まで、明日まで、2026/12/25",
            )
            submitted = st.form_submit_button("登録する", type="primary")

            if submitted:
                ok, msg = register_ingredients_bulk(food_name_raw, food_limit)
                if ok:
                    st.session_state["draft_limit"] = ""
                    st.session_state["flash_message"] = msg
                    st.toast(msg)
                    st.rerun()
                else:
                    st.warning(msg)

# --- タブ2: 中身 ---
with tab_list:
    inventory = [x for x in st.session_state["inventory"] if isinstance(x, dict)]
    indexed = []
    for idx, item in enumerate(inventory):
        days, label = parse_limit_days(str(item.get("limit", "")))
        sort_key = days if days is not None else 9999
        indexed.append((sort_key, days, label, idx, item))
    indexed.sort(key=lambda x: (x[0], x[3]))

    urgent_total = sum(1 for _, days, _, _, _ in indexed if days is not None and days <= 1)
    subtitle = (
        f"{len(indexed)}品のうち{urgent_total}品は、明日までに使い切ろう"
        if indexed
        else "まだ食材が登録されていません"
    )
    st.markdown('<h1 class="page-title">冷蔵庫の中身</h1>', unsafe_allow_html=True)
    st.markdown(f'<div class="page-subtitle">{subtitle}</div>', unsafe_allow_html=True)

    if not indexed:
        st.info("「食材登録」タブから食材を追加してください。")
    else:
        for _, days, label, orig_idx, item in indexed:
            border_color, badge_bg, badge_fg, badge_text = get_badge_style(days)
            item_name = str(item.get("name", "食材"))
            item_limit = str(item.get("limit", ""))
            col_item, col_act = st.columns([4.4, 1.3], vertical_alignment="center")

            with col_item:
                st.markdown(
                    f"""
                    <div class="flat-row" style="border-left-color: {border_color};">
                        <div>
                            <div class="flat-name">{item_name}</div>
                            <div class="flat-sub">{item_limit} · {label}</div>
                        </div>
                        <div class="flat-badge" style="background-color: {badge_bg}; color: {badge_fg};">
                            {badge_text}
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )

            with col_act:
                if st.session_state["confirm_delete_idx"] == orig_idx:
                    c_yes, c_no = st.columns(2)
                    with c_yes:
                        if st.button("確定", key=f"yes_{orig_idx}", type="primary"):
                            st.session_state["inventory"].pop(orig_idx)
                            st.session_state["confirm_delete_idx"] = None
                            save_inventory(st.session_state["inventory"])
                            st.rerun()
                    with c_no:
                        if st.button("取消", key=f"no_{orig_idx}", type="secondary"):
                            st.session_state["confirm_delete_idx"] = None
                            st.rerun()
                else:
                    if st.button("削除", key=f"del_{orig_idx}", type="secondary"):
                        st.session_state["confirm_delete_idx"] = orig_idx
                        st.rerun()

        st.markdown("")
        if st.button("期限の近い食材でレシピを見る（AIタブへ）", type="primary"):
            st.toast("上の「AI」タブを押して献立を作ろう！")

    st.divider()
    if st.button("初期サンプルデータに戻す", type="secondary"):
        st.session_state["inventory"] = [dict(x) for x in DEFAULT_INVENTORY]
        st.session_state["confirm_delete_idx"] = None
        save_inventory(st.session_state["inventory"])
        st.rerun()

# --- タブ3: AI ---
with tab_recipe:
    inventory = [x for x in st.session_state["inventory"] if isinstance(x, dict)]
    urgent_names = []
    for item in inventory:
        days, _ = parse_limit_days(str(item.get("limit", "")))
        if days is not None and days <= 1:
            norm = normalize_ingredient(str(item.get("name", "")))
            if norm:
                urgent_names.append(norm)

    unique_urgent = []
    for n in urgent_names:
        if n not in unique_urgent:
            unique_urgent.append(n)
    urgent_preview = "、".join(unique_urgent[:3])

    sub_recipe = (
        f"{urgent_preview}を優先して使います"
        if urgent_preview
        else "手持ち食材の期限順に献立を作ります"
    )

    st.markdown('<h1 class="page-title">献立を提案</h1>', unsafe_allow_html=True)
    st.markdown(f'<div class="page-subtitle">{sub_recipe}</div>', unsafe_allow_html=True)

    api_key = get_api_key()
    if not api_key:
        st.info("環境変数 `GEMINI_API_KEY` が未設定のため、ここで一時入力して試せます。")
        temp_key = st.text_input("Gemini APIキー（このセッションのみ）", type="password")
        if temp_key:
            st.session_state["runtime_api_key"] = temp_key.strip()
            api_key = temp_key.strip()

    with st.container(border=True):
        col_cat, col_srv = st.columns(2)
        with col_cat:
            category = st.selectbox(
                "ジャンル",
                ["おまかせ", "和食", "洋食", "中華", "時短・簡単", "ヘルシー"],
            )
        with col_srv:
            servings = st.selectbox(
                "分量目安",
                ["1人前", "2人前", "3〜4人前"],
            )

        st.markdown("**買い足しOKな不足食材数**")
        missing_options = [0, 1, 2, 3, 4, 5]
        if hasattr(st, "segmented_control"):
            selected_missing = st.segmented_control(
                "買い足し上限",
                options=missing_options,
                default=2,
                format_func=lambda n: f"{n}品",
                label_visibility="collapsed",
            )
            max_missing = 2 if selected_missing is None else int(selected_missing)
        else:
            max_missing = st.slider("買い足しOKな不足食材数の上限", 0, 5, 2)

        dish_hint = st.text_input("作りたい料理の希望（任意）", placeholder="例: ハンバーグ、カレー")

    if st.button("レシピを3案つくる", type="primary"):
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
                            if not isinstance(rec, dict):
                                continue
                            title = str(rec.get("title", "おすすめレシピ"))
                            rec_cat = str(rec.get("category", category))
                            rec_srv = str(rec.get("servings", servings))
                            cook_time = str(rec.get("cooking_time", ""))
                            ingredients = rec.get("ingredients", [])
                            used = to_text_list(rec.get("used_ingredients", []))
                            missing = to_text_list(rec.get("missing_ingredients", []))
                            reason = str(rec.get("reason", "")).strip()
                            steps = to_text_list(rec.get("steps", []))

                            meta_parts = [rec_cat, rec_srv]
                            if cook_time:
                                meta_parts.append(cook_time)

                            with st.expander(f"{title}（{' / '.join(meta_parts)}）", expanded=True):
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
