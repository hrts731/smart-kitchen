from datetime import date
import json
import os
from pathlib import Path
import re

from google import genai
import streamlit as st

# =============================
# 1. 画面の基本設定
# =============================
st.set_page_config(
    page_title="スマート献立＆食材管理（AI版）",
    page_icon="🍳",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
    .main {
        background-color: #fdfbf7;
    }
    .stButton>button {
        background-color: #ff7f50;
        color: white;
        border-radius: 20px;
        font-weight: bold;
        border: none;
        width: 100%;
    }
    .stButton>button:hover {
        background-color: #ff6347;
        color: white;
    }
    .header-style {
        background-color: #ff7f50;
        padding: 15px;
        border-radius: 10px;
        color: white;
        text-align: center;
        font-weight: bold;
        font-size: 20px;
        margin-bottom: 16px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    '<div class="header-style">🍳 スマートキッチン（AI版）</div>',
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

    m_full = re.search(r"(\d{4})[/-](\d{1,2})[/-](\d{1,2})", text)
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

    m_md = re.search(r"(\d{1,2})[/-](\d{1,2})", text)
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


def generate_ai_recipes(
    api_key: str,
    inventory: list[dict],
    category: str,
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
買い足しOKな不足食材数の上限: {max_missing}品まで
{hint_line}

冷蔵庫の食材:
{json.dumps(sorted_items, ensure_ascii=False, indent=2)}

出力は必ず次のJSON形式のみで返してください（コードブロックや前置きは不要）:
{{
  "recipes": [
    {{
      "title": "料理名",
      "category": "ジャンル",
      "used_ingredients": ["使う手持ち食材"],
      "missing_ingredients": ["買い足し候補（上限以内）"],
      "reason": "期限優先や希望に合う理由を1文で",
      "steps": ["手順1", "手順2", "手順3"]
    }}
  ]
}}
"""
    response = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=prompt,
        config={"response_mime_type": "application/json"},
    )
    raw_text = (response.text or "").strip()
    return json.loads(raw_text)


if "inventory" not in st.session_state:
    st.session_state["inventory"] = load_inventory()
if "confirm_delete_idx" not in st.session_state:
    st.session_state["confirm_delete_idx"] = None

# =============================
# 4. タブ構成
# =============================
tab1, tab2, tab3 = st.tabs(["➕ 食材登録", "📋 食材一覧", "✨ AIレシピ"])

# --- タブ1: 食材登録 ---
with tab1:
    st.subheader("食材を登録する")
    with st.form("add_food_form", clear_on_submit=True):
        food_name_raw = st.text_input("食材名（例: たまご、合いびき肉、にんじん）")
        food_limit = st.text_input("賞味期限（例: 今日まで、明日まで、2026/12/25）")
        submitted = st.form_submit_button("登録する")

        if submitted:
            name = normalize_ingredient(food_name_raw)
            limit_text = food_limit.strip()

            if not name:
                st.warning("食材名を入力してください。")
            elif not limit_text:
                st.warning("賞味期限を入力してください。")
            elif len(name) > 30 or len(limit_text) > 30:
                st.warning("入力は30文字以内でお願いします。")
            else:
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
                    existing["limit"] = limit_text
                    save_inventory(st.session_state["inventory"])
                    st.success(f"「{name}」の賞味期限を「{limit_text}」に更新しました！")
                else:
                    st.session_state["inventory"].append({"name": name, "limit": limit_text})
                    save_inventory(st.session_state["inventory"])
                    st.success(f"「{name}」を登録しました！")

# --- タブ2: 食材一覧 ---
with tab2:
    st.subheader("冷蔵庫の中身（期限が近い順）")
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

        urgent_count = sum(1 for _, days, _, _, _ in indexed if days is not None and days <= 1)
        if urgent_count > 0:
            st.error(f"期限切れ・今日・明日の食材が {urgent_count} 件あります。優先的に使いましょう！")

        for _, days, label, orig_idx, item in indexed:
            col1, col2 = st.columns([3.2, 1])
            with col1:
                if days is not None and days < 0:
                    badge = "🔴 期限切れ"
                elif days == 0:
                    badge = "🟠 今日まで"
                elif days == 1:
                    badge = "🟡 明日まで"
                else:
                    badge = "🟢 余裕あり"
                st.write(f"{badge} **{item['name']}** — {item['limit']}（{label}）")
            with col2:
                if st.session_state["confirm_delete_idx"] == orig_idx:
                    c_yes, c_no = st.columns(2)
                    with c_yes:
                        if st.button("確定", key=f"yes_{orig_idx}"):
                            st.session_state["inventory"].pop(orig_idx)
                            st.session_state["confirm_delete_idx"] = None
                            save_inventory(st.session_state["inventory"])
                            st.rerun()
                    with c_no:
                        if st.button("取消", key=f"no_{orig_idx}"):
                            st.session_state["confirm_delete_idx"] = None
                            st.rerun()
                else:
                    if st.button("削除", key=f"del_{orig_idx}"):
                        st.session_state["confirm_delete_idx"] = orig_idx
                        st.rerun()

    st.divider()
    if st.button("初期サンプルデータに戻す"):
        st.session_state["inventory"] = [dict(x) for x in DEFAULT_INVENTORY]
        st.session_state["confirm_delete_idx"] = None
        save_inventory(st.session_state["inventory"])
        st.rerun()

# --- タブ3: AIレシピ ---
with tab3:
    st.subheader("Geminiで献立を提案")

    api_key = get_api_key()
    if not api_key:
        st.info("環境変数 `GEMINI_API_KEY` が未設定のため、ここで一時入力して試せます。")
        temp_key = st.text_input("Gemini APIキー（このセッションのみ）", type="password")
        if temp_key:
            st.session_state["runtime_api_key"] = temp_key.strip()
            api_key = temp_key.strip()

    category = st.selectbox(
        "作りたいジャンル",
        ["おまかせ", "和食", "洋食", "中華", "時短・簡単", "ヘルシー"],
    )
    max_missing = st.slider("買い足しOKな不足食材数の上限", 0, 5, 2)
    dish_hint = st.text_input("作りたい料理の希望（任意・例: ハンバーグ、カレー）")

    if st.button("AIにレシピを提案してもらう"):
        inventory = st.session_state["inventory"]
        if not inventory:
            st.warning("まずは「食材登録」タブから食材を追加してください。")
        elif not api_key:
            st.error("APIキーを入力するか、環境変数 `GEMINI_API_KEY` を設定してください。")
        else:
            with st.spinner("Geminiが献立を考えています..."):
                try:
                    result = generate_ai_recipes(
                        api_key=api_key,
                        inventory=inventory,
                        category=category,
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
                            used = rec.get("used_ingredients", [])
                            missing = rec.get("missing_ingredients", [])
                            reason = rec.get("reason", "")
                            steps = rec.get("steps", [])

                            with st.expander(f"✨ {title}（{rec_cat}）", expanded=True):
                                if reason:
                                    st.caption(reason)
                                if used:
                                    st.write(f"**手持ちで使う食材:** {', '.join(used)}")
                                if missing:
                                    st.write(f"**買い足し候補:** {', '.join(missing)}")
                                if steps:
                                    steps_text = "\n".join(
                                        f"{i + 1}. {s.lstrip('0123456789. ')}"
                                        for i, s in enumerate(steps)
                                    )
                                    st.markdown(f"**作り方:**\n{steps_text}")
                except json.JSONDecodeError:
                    st.error("AIの返答をJSONとして読み取れませんでした。もう一度押してみてください。")
                except Exception as e:
                    st.error(f"AI呼び出しでエラーが出ました: {e}")
