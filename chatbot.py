import streamlit as st
import streamlit.components.v1 as components
import pandas as pd
import re
from pathlib import Path

st.set_page_config(page_title="E-Commerce Chatbot", page_icon="🛍️", layout="wide")

def _find_data_file():
    candidates = [
        Path(__file__).parent / "Comprehensive_Ecommerce_BI_Dataset.xlsx",
        Path.cwd() / "Comprehensive_Ecommerce_BI_Dataset.xlsx",
        Path(__file__).parent.parent / "Comprehensive_Ecommerce_BI_Dataset.xlsx",
    ]
    for p in candidates:
        if p.exists():
            return p
    return candidates[0]

DATA_FILE = _find_data_file()

@st.cache_data
def load_data():
    sheets = pd.read_excel(DATA_FILE, sheet_name=None)
    for k, df in sheets.items():
        if "OrderDate" in df.columns:
            df["OrderDate"] = pd.to_datetime(df["OrderDate"], errors="coerce")
        if "PaymentDate" in df.columns:
            df["PaymentDate"] = pd.to_datetime(df["PaymentDate"], errors="coerce")
        if "ShippingDate" in df.columns:
            df["ShippingDate"] = pd.to_datetime(df["ShippingDate"], errors="coerce")
        if "ReturnDate" in df.columns:
            df["ReturnDate"] = pd.to_datetime(df["ReturnDate"], errors="coerce")
    return sheets

data = load_data()
customers = data["Customers"]
categories = data["Categories"]
products = data["Products"]
discounts = data["Discounts"]
orders = data["Orders"]
details = data["OrderDetails"]
payments = data["Payments"]
shipping = data["Shipping"]
returns = data["Returns"]

cat_map = dict(zip(categories["CategoryID"], categories["CategoryName"]))

# نگاشت کامل فارسی ↔ انگلیسی برای جست‌وجوی قوی‌تر
CAT_ALIASES = {
    "electronics": ["الکترونیک", "الکترونیکی", "لوازم الکترونیکی", "دیجیتال", "گجت"],
    "clothing": ["پوشاک", "لباس", "لباسی", "مد", "لباس و پوشاک"],
    "home & kitchen": ["خانه", "آشپزخانه", "خانه و آشپزخانه", "وسایل خانه", "لوازم خانگی"],
    "books": ["کتاب", "کتاب‌ها", "کتابخانه", "مطالعه"],
    "sports": ["ورزشی", "ورزش", "ورزشی‌ها", "لوازم ورزشی", "اسپرت"],
    "beauty": ["زیبایی", "آرایشی", "بهداشتی", "آرایشی بهداشتی", "مراقبت پوست"],
    "toys": ["اسباب بازی", "اسباب‌بازی", "اسباب بازی‌ها", "بازی", "کودک"],
    "automotive": ["خودرو", "اتومبیل", "ماشین", "لوازم خودرو", "قطعات خودرو"],
    "health": ["سلامت", "بهداشت", "دارو", "لوازم بهداشتی", "مراقبت"],
    "groceries": ["مواد غذایی", "خوراکی", "غذا", "مواد خوراکی", "سوپرمارکت"],
}

products = products.copy()
products["CategoryName"] = products["CategoryID"].map(cat_map)

# محاسبه محبوب‌ترین محصولات (بر اساس تعداد فروش)
@st.cache_data
def get_top_products(n=15):
    top = (
        details.groupby("ProductID")
        .agg(TotalQty=("Quantity", "sum"), OrderCount=("OrderID", "nunique"))
        .reset_index()
    )
    top = top.merge(
        products[["ProductID", "ProductName", "UnitPrice", "CategoryName"]],
        on="ProductID",
        how="left",
    )
    return top.sort_values("TotalQty", ascending=False).head(n)

def toman(n):
    try:
        return f"{int(n):,} تومان"
    except:
        return str(n)

def find_order(order_id):
    row = orders[orders["OrderID"] == int(order_id)]
    return row.iloc[0] if len(row) else None

def find_category_id(q: str):
    """پیدا کردن CategoryID از روی متن فارسی یا انگلیسی"""
    q = q.lower()
    for cid, cname in cat_map.items():
        cname_l = cname.lower()
        # نام انگلیسی
        if cname_l in q:
            return cid, cname
        # نام‌های مستعار فارسی
        aliases = CAT_ALIASES.get(cname_l, [])
        for alias in aliases:
            if alias in q:
                return cid, cname
    return None, None

def product_search(q):
    q = q.strip().lower()

    # جست‌وجوی دقیق با شماره محصول
    m = re.search(r"(?:محصول|product|کالا)?\s*#?(\d{1,4})\b", q)
    if m:
        pid = int(m.group(1))
        x = products[products["ProductID"] == pid]
        if len(x):
            return x

    # جست‌وجو بر اساس نام محصول
    mask = products["ProductName"].astype(str).str.lower().str.contains(q, regex=False, na=False)
    x = products[mask]
    if len(x):
        return x

    # جست‌وجو بر اساس دسته‌بندی (فارسی/انگلیسی)
    cid, cname = find_category_id(q)
    if cid is not None:
        return products[products["CategoryID"] == cid].sort_values("UnitPrice")

    return pd.DataFrame()

def list_all_categories():
    """لیست کامل دسته‌ها با تعداد محصول هر کدام"""
    counts = products.groupby("CategoryName").size().sort_values(ascending=False)
    lines = ["📂 **دسته‌بندی‌های فروشگاه ما:**\n"]
    for cname, cnt in counts.items():
        lines.append(f"• **{cname}** — {cnt} محصول")
    lines.append("\nبرای دیدن محصولات یک دسته بگو مثلاً:")
    lines.append("«محصولات الکترونیک» یا «محصولات ورزشی» یا «Electronics»")
    return "\n".join(lines)

def list_sample_products(limit=20):
    """نمونه‌ای از محصولات از همه دسته‌ها (تعداد بیشتر)"""
    lines = [
        f"🛍️ ما **{len(products)}** محصول در **{len(cat_map)}** دسته داریم.\n",
        "نمونه‌ای از محصولات فروشگاه:\n",
    ]
    # از هر دسته چند محصول بگیر تا تنوع داشته باشه
    samples = []
    for cname in products["CategoryName"].unique():
        cat_prods = products[products["CategoryName"] == cname].sample(
            n=min(2, len(products[products["CategoryName"] == cname])),
            random_state=42,
        )
        samples.append(cat_prods)
    sample = pd.concat(samples).head(limit)

    for _, r in sample.iterrows():
        lines.append(f"• {r['ProductName']} — {toman(r['UnitPrice'])} — دسته: {r['CategoryName']}")

    lines.append("\n📌 می‌تونی بگی:")
    lines.append("• «محبوب‌ترین محصولات»")
    lines.append("• «محصولات الکترونیک»")
    lines.append("• «قیمت محصول ۲۵»")
    return "\n".join(lines)

def list_top_products(n=12):
    """محبوب‌ترین محصولات بر اساس تعداد فروش"""
    top = get_top_products(n)
    lines = [f"🔥 **محبوب‌ترین محصولات** (بر اساس تعداد فروش):\n"]
    for i, (_, r) in enumerate(top.iterrows(), 1):
        lines.append(
            f"{i}. **{r['ProductName']}** — {toman(r['UnitPrice'])}\n"
            f"   دسته: {r['CategoryName']} | فروخته‌شده: {int(r['TotalQty'])} عدد در {int(r['OrderCount'])} سفارش"
        )
    lines.append("\nبرای دیدن جزئیات بیشتر بگو «قیمت محصول XXX»")
    return "\n".join(lines)

def answer(user_text):
    original = user_text.strip()
    q = original.lower()

    # ---------- تشخیص سلام ----------
    # اگر فقط سلام گفت → خوش‌آمدگویی
    # اگر سلام + سوال گفت → سلام رو حذف کن و سوال رو جواب بده
    greet_words = ["سلام علیکم", "صبح بخیر", "عصر بخیر", "سلام", "hello", "hi", "درود"]
    has_greeting = False
    for w in greet_words:
        # فقط خودِ کلمه سلام، نه بخشی از «سلامت»
        if re.search(rf"(^|\s){re.escape(w)}(!|\?|؟|،|,|\s|$)", q):
            has_greeting = True
            q = re.sub(rf"(^|\s){re.escape(w)}(!|\?|؟|،|,|\s)*", " ", q).strip()
            q = re.sub(r"\s+", " ", q)
            break

    def with_greeting(msg: str) -> str:
        if has_greeting:
            return "سلام 👋\n\n" + msg
        return msg

    # فقط سلام (بدون سوال اضافه)
    if has_greeting and not q:
        return (
            "سلام 👋 خوش اومدی!\n"
            "می‌تونم این‌ها رو برات انجام بدم:\n"
            "• لیست و قیمت محصولات\n"
            "• محبوب‌ترین محصولات\n"
            "• وضعیت سفارش، پرداخت، ارسال و مرجوعی\n"
            "• کدهای تخفیف\n\n"
            "مثلاً بگو: «چه محصولاتی دارین؟» یا «محبوب‌ترین محصولات»"
        )

    # ---------- راهنما ----------
    if any(k in q for k in ["کمک", "چه کار", "help", "راهنما", "چیکار میتونی"]):
        return with_greeting("""می‌تونم این کارها رو انجام بدم:

**محصولات:**
• «چه محصولاتی دارین؟» یا «لیست محصولات»
• «محبوب‌ترین محصولات»
• «محصولات الکترونیک» / «محصولات ورزشی» / «محصولات پوشاک»
• «قیمت محصول 25 چقدره؟»
• «دسته‌بندی‌ها چی هستن؟»

**سفارش و پیگیری:**
• «وضعیت سفارش 10025 چیه؟»
• «سفارش‌های مشتری 1050 رو بگو»
• «پرداخت سفارش 10025 انجام شده؟»
• «ارسال سفارش 10025 کجاست؟»
• «مرجوعی سفارش 10077 رو بررسی کن»

**تخفیف:**
• «کدهای تخفیف رو نشون بده»""")

    # ---------- کد تخفیف ----------
    if any(k in q for k in ["تخفیف", "کد تخفیف", "discount", "promo", "پرومو"]):
        d = discounts[discounts["DiscountCode"].notna()].copy()
        lines = ["🎁 **کدهای تخفیف موجود:**\n"]
        for _, r in d.iterrows():
            lines.append(
                f"• **{r['DiscountCode']}** — {int(r['DiscountPercent'])}% تخفیف "
                f"(سقف: {toman(r['MaxDiscountAmount'])})"
            )
        return with_greeting("\n".join(lines))

    # ---------- وضعیت سفارش ----------
    order_match = re.search(r"(?:سفارش|order)\s*#?\s*(\d{4,6})", q)
    if order_match:
        oid = int(order_match.group(1))
        o = find_order(oid)
        if o is None:
            return with_greeting(f"❌ سفارش {oid} در اطلاعات فروشگاه پیدا نشد.")
        pay = payments[payments["OrderID"] == oid]
        ship = shipping[shipping["OrderID"] == oid]
        ret = returns[returns["OrderID"] == oid]
        total = details.loc[details["OrderID"] == oid, "LineTotal"].sum()

        msg = [
            f"📦 **سفارش #{oid}**",
            f"وضعیت سفارش: **{o['Status']}**",
            f"تاریخ ثبت: {o['OrderDate'].strftime('%Y-%m-%d') if pd.notna(o['OrderDate']) else '-'}",
            f"مبلغ سفارش: **{toman(total)}**",
        ]
        if len(pay):
            p = pay.iloc[0]
            msg.append(f"پرداخت: {p['Status']} با {p['PaymentMethod']} — {toman(p['Amount'])}")
        else:
            msg.append("پرداخت: اطلاعاتی ثبت نشده است.")
        if len(ship):
            s = ship.iloc[0]
            msg.append(
                f"ارسال: {s['Status']} با روش {s['ShippingMethod']} — هزینه {toman(s['ShippingCost'])}"
            )
        else:
            msg.append("ارسال: هنوز اطلاعات ارسال ثبت نشده است.")
        if len(ret):
            r = ret.iloc[0]
            msg.append(
                f"مرجوعی: ثبت شده — دلیل {r['Reason']} — مبلغ بازپرداخت {toman(r['RefundAmount'])}"
            )
        return with_greeting("\n".join(msg))

    # ---------- سفارش‌های مشتری ----------
    cm = re.search(r"(?:مشتری|customer)\s*#?\s*(\d{3,5})", q)
    if cm and any(k in q for k in ["سفارش", "order"]):
        cid = int(cm.group(1))
        c = customers[customers["CustomerID"] == cid]
        if not len(c):
            return with_greeting(f"❌ مشتری {cid} پیدا نشد.")
        os_ = orders[orders["CustomerID"] == cid].sort_values("OrderDate", ascending=False)
        if not len(os_):
            return with_greeting(f"مشتری {cid} سفارشی ثبت نکرده است.")
        lines = [f"🧾 سفارش‌های **{c.iloc[0]['CustomerName']}** (ID: {cid}):\n"]
        for _, r in os_.head(12).iterrows():
            lines.append(
                f"• #{int(r['OrderID'])} — {r['Status']} — {r['OrderDate'].strftime('%Y-%m-%d')}"
            )
        if len(os_) > 12:
            lines.append(f"… و {len(os_)-12} سفارش دیگر")
        return with_greeting("\n".join(lines))

    # ---------- مرجوعی ----------
    if any(k in q for k in ["مرجوع", "بازگشت", "return", "refund", "بازپرداخت"]):
        oidm = re.search(r"(\d{4,6})", q)
        if oidm:
            oid = int(oidm.group(1))
            r = returns[returns["OrderID"] == oid]
            if len(r):
                x = r.iloc[0]
                return with_greeting(
                    f"↩️ برای سفارش **#{oid}** مرجوعی ثبت شده است.\n"
                    f"دلیل: {x['Reason']}\n"
                    f"مبلغ بازپرداخت: **{toman(x['RefundAmount'])}**"
                )
            return with_greeting(f"برای سفارش #{oid} مرجوعی ثبت‌شده‌ای پیدا نشد.")
        return with_greeting("برای بررسی مرجوعی، شماره سفارش را هم بفرست؛ مثلاً: «مرجوعی سفارش 10077».")

    # ---------- ارسال ----------
    if any(k in q for k in ["ارسال", "پست", "تحویل", "shipping", "delivery"]):
        oidm = re.search(r"(\d{4,6})", q)
        if oidm:
            oid = int(oidm.group(1))
            s = shipping[shipping["OrderID"] == oid]
            if len(s):
                x = s.iloc[0]
                return with_greeting(
                    f"🚚 وضعیت ارسال سفارش **#{oid}**: **{x['Status']}**\n"
                    f"روش ارسال: {x['ShippingMethod']}\n"
                    f"تاریخ ارسال: {x['ShippingDate'].strftime('%Y-%m-%d') if pd.notna(x['ShippingDate']) else '-'}\n"
                    f"هزینه: {toman(x['ShippingCost'])}"
                )
            return with_greeting(f"برای سفارش #{oid} اطلاعات ارسال پیدا نشد.")
        return with_greeting("شماره سفارش را بفرست تا وضعیت ارسال را بررسی کنم.")

    # ========== بخش محصولات ==========

    # محبوب‌ترین محصولات
    if any(
        k in q
        for k in [
            "محبوب",
            "پرفروش",
            "پرطرفدار",
            "بهترین فروش",
            "top product",
            "best seller",
            "پرفروش‌ترین",
            "محبوب‌ترین",
        ]
    ):
        return with_greeting(list_top_products(n=12))

    # سوال کلی درباره دسته‌بندی‌ها
    if any(
        k in q
        for k in [
            "دسته بندی",
            "دسته‌بندی",
            "دسته ها",
            "دسته‌ها",
            "categories",
            "چه دسته",
            "دسته‌ها چی",
            "دسته بندی ها",
        ]
    ):
        return with_greeting(list_all_categories())

    # سوال کلی مثل «چه محصولاتی دارین؟»
    general_product_keywords = [
        "چه محصولاتی",
        "چه محصولی",
        "محصولاتتون",
        "محصولات شما",
        "لیست محصولات",
        "همه محصولات",
        "محصولات موجود",
        "چی دارید",
        "چی دارین",
        "چه چیزی دارید",
        "چه چیزی دارین",
        "محصولات چیه",
        "محصولات چی هست",
        "محصولات چی هستن",
        "what products",
        "list products",
        "show products",
        "all products",
        "محصولات فروشگاه",
        "کالاها",
        "کالاهاتون",
        "چیزایی که دارید",
        "چیزایی که دارین",
    ]
    if any(k in q for k in general_product_keywords):
        return with_greeting(list_sample_products(limit=20))

    # جست‌وجوی محصول با کلمات کلیدی
    if any(k in q for k in ["قیمت", "محصول", "product", "price", "چنده", "چند", "کالا"]):
        x = product_search(q)
        if len(x):
            lines = [f"🛍️ **{len(x)}** محصول پیدا شد:\n"]
            for _, r in x.head(20).iterrows():
                lines.append(
                    f"• {r['ProductName']} — {toman(r['UnitPrice'])} — دسته: {r['CategoryName']}"
                )
            if len(x) > 20:
                lines.append(f"… و {len(x)-20} مورد دیگر")
            return with_greeting("\n".join(lines))
        if any(k in q for k in ["محصول", "کالا", "product"]):
            return with_greeting(list_sample_products(limit=15))
        return with_greeting(
            "محصول موردنظر پیدا نشد.\n"
            "نام محصول، شماره محصول یا دسته‌بندی را دقیق‌تر بفرست.\n"
            "مثال: «قیمت محصول 25» یا «محصولات ورزشی»"
        )

    # جست‌وجوی دسته‌بندی مستقیم
    cid, cname = find_category_id(q)
    if cid is not None:
        x = products[products["CategoryID"] == cid].sort_values("UnitPrice")
        lines = [f"🛍️ محصولات دسته **{cname}** ({len(x)} مورد):\n"]
        for _, r in x.head(20).iterrows():
            lines.append(f"• {r['ProductName']} — {toman(r['UnitPrice'])}")
        if len(x) > 20:
            lines.append(f"… و {len(x)-20} محصول دیگر")
        return with_greeting("\n".join(lines))

    # درخواست وضعیت سفارش بدون شماره
    if "وضعیت سفارش" in q or "پیگیری سفارش" in q:
        return with_greeting("حتماً 📦 شماره سفارش را بفرست؛ مثلاً «وضعیت سفارش 10025 چیه؟»")

    # احوال‌پرسی کوتاه بعد از سلام (خوبی، چطوری، ...)
    smalltalk = ["خوبی", "خوبید", "چطوری", "چطورید", "چه خبر", "حالت چطوره", "خوبه", "خوبم"]
    if has_greeting and any(s in q for s in smalltalk):
        return (
            "سلام 👋 ممنون، خوبم!\n"
            "چطور می‌تونم کمکت کنم؟\n"
            "مثلاً بگو: «چه محصولاتی دارین؟» یا «محبوب‌ترین محصولات»"
        )

    # اگر سلام داشت ولی سوالش رو نفهمیدیم
    if has_greeting:
        return (
            "سلام 👋 خوش اومدی!\n"
            "متوجه سوالت نشدم. می‌تونی درباره محصولات، سفارش، ارسال یا تخفیف بپرسی.\n"
            "برای راهنما بنویس «کمک»."
        )

    return (
        "متوجه نشدم 🤔\n"
        "می‌تونی درباره **محصولات، محبوب‌ترین‌ها، قیمت، سفارش، پرداخت، ارسال، مرجوعی یا تخفیف** سوال کنی.\n"
        "برای راهنما بنویس «کمک» یا بگو «چه محصولاتی دارین؟»"
    )


# ===================== UI =====================
st.set_page_config(

    page_title="Business Intelligence Dashboard",

    page_icon="📊",

    layout="wide"

)

st.title("📊 Business Intelligence Dashboard")
st.markdown("### AI Chatbot + Looker Studio")
st.divider()

left_col, right_col = st.columns([1, 1.5])

st.caption("متصل به دیتاست واقعی پروژه فروشگاه اینترنتی")

with st.sidebar:
    st.header("📊 اطلاعات دیتاست")
    st.metric("مشتری", f"{len(customers):,}")
    st.metric("محصول", f"{len(products):,}")
    st.metric("سفارش", f"{len(orders):,}")
    st.metric("مرجوعی", f"{len(returns):,}")
    st.divider()
    st.write("**نمونه سؤال:**")
    st.write("• چه محصولاتی دارین؟")
    st.write("• محبوب‌ترین محصولات")
    st.write("• محصولات الکترونیک")
    st.write("• محصولات ورزشی")
    st.write("• قیمت محصول 25")
    st.write("• دسته‌بندی‌ها چی هستن؟")
    st.write("• وضعیت سفارش 10025")
    st.write("• سفارش‌های مشتری 1050")
    st.write("• کدهای تخفیف")
with left_col:
    if "messages" not in st.session_state:
      st.session_state.messages = [
          {
              "role": "assistant",
              "content": (
                  "سلام 👋 من چت‌بات فروشگاه هستم.\n"
                  "می‌تونی بپرسی:\n"
                  "• «چه محصولاتی دارین؟»\n"
                  "• «محبوب‌ترین محصولات»\n"
                  "• یا هر سوال دیگه‌ای درباره سفارش و محصولات"
              ),
          }
      ]

    for m in st.session_state.messages:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])

    user = st.chat_input("سؤالت را درباره فروشگاه بنویس…")
    if user:
        st.session_state.messages.append({"role": "user", "content": user})
        with st.chat_message("user"):
            st.markdown(user)
        response = answer(user)
        st.session_state.messages.append({"role": "assistant", "content": response})
        with st.chat_message("assistant"):
            st.markdown(response)
            
with right_col:
    st.header("📊 داشبورد هوش تجاری")

    components.html(
        """
        <iframe
        src="https://datastudio.google.com/embed/reporting/8b657d5a-17ec-4602-9e32-cd0dbd0a6227/page/p_p5nilppa6d"
        width="100%"
        height="900"
        frameborder="0"
        style="border:0;border-radius:10px;"
        allowfullscreen>
        </iframe>
        """,
        height=900,
    )