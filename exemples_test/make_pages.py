"""Test pair for PhishGuard: a legitimate online bookshop page and a discreet
phishing copy of it (fictional shop "Horizon Books").

Writes legitime.html / phishing.html (screenshots: legitime.png / phishing.png
via Edge headless) and legitime.txt / phishing.txt (page text for "Contenu").
"""
from pathlib import Path

HERE = Path(__file__).parent

BOOKS = [("The Lighthouse Keeper's Daughter", "a novel by Anna Reid", "Hardback £16.99", "#2f5d62,#5e8b7e"),
         ("A Short History of Rivers", "by Tom Walsh", "Paperback £9.99", "#7a4e2d,#c08552"),
         ("Cooking for the Seasons", "by Lea Martin", "Hardback £22.00", "#8c2f39,#d96c75")]

PAGE = """<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><style>
*{{box-sizing:border-box}} body{{margin:0;font-family:Georgia,'Segoe UI',serif;background:#faf7f2;color:#2b2622}}
.chrome{{background:#f1f3f4;border-bottom:1px solid #cfd4da;padding:8px 14px;display:flex;gap:10px;align-items:center;font-family:Segoe UI,Arial}}
.dots span{{display:inline-block;width:11px;height:11px;border-radius:50%;margin-right:5px}}
.bar{{flex:1;background:#fff;border-radius:18px;padding:7px 14px;font-size:14px;display:flex;gap:8px}}
.bar .rest{{color:#80868b}}
header{{display:flex;align-items:center;justify-content:space-between;padding:16px 44px;border-bottom:1px solid #e6dfd3;background:#fff}}
.logo{{font-size:25px;font-weight:700;color:#2f5d62}} .logo span{{color:#c08552}}
nav{{font-family:Segoe UI,Arial;font-size:14px}} nav a{{margin-left:22px;color:#4b443d}}
.acct{{font-family:Segoe UI,Arial;font-size:13px;color:#2f5d62;border:1px solid #2f5d62;border-radius:20px;padding:6px 14px;margin-left:26px}}
.notice{{font-family:Segoe UI,Arial;background:#fdf3e1;border-bottom:1px solid #eedbb5;color:#6d4a12;font-size:13.5px;padding:10px 44px}}
.wrap{{display:flex;gap:30px;padding:26px 44px}}
.hero{{flex:1}} h1{{font-size:28px;margin:0 0 6px}} .lead{{font-family:Segoe UI,Arial;color:#6a625a;font-size:14px;margin:0 0 20px}}
.books{{display:flex;gap:18px}}
.book{{background:#fff;border:1px solid #ece5da;border-radius:10px;padding:14px;width:200px;font-family:Segoe UI,Arial}}
.cover{{height:150px;border-radius:6px;margin-bottom:10px;color:#fff;font-family:Georgia;font-size:15px;padding:14px;display:flex;align-items:flex-end}}
.book b{{font-size:13.5px;display:block}} .book small{{color:#7a7169;font-size:12px}} .price{{margin-top:6px;font-size:13px}}
.add{{margin-top:8px;background:#2f5d62;color:#fff;text-align:center;border-radius:5px;padding:7px;font-size:13px}}
.aside{{width:330px;font-family:Segoe UI,Arial}}
.box{{background:#fff;border:1px solid #ece5da;border-radius:10px;padding:18px;font-size:13.5px;color:#4b443d;margin-bottom:14px}}
.box h3{{font-family:Georgia;margin:0 0 6px;font-size:17px;color:#2b2622}}
label{{display:block;font-size:12.5px;margin:9px 0 4px;color:#4b443d}} .in{{height:32px;border:1px solid #d9d1c4;border-radius:5px;background:#fdfcfa}}
.row{{display:flex;gap:10px}} .row>div{{flex:1}}
.btn{{margin-top:12px;background:#2f5d62;color:#fff;text-align:center;border-radius:5px;padding:9px;font-weight:600}}
footer{{font-family:Segoe UI,Arial;font-size:12px;color:#857c72;padding:6px 44px 18px}}
</style></head><body>
<div class="chrome"><div class="dots"><span style="background:#ff5f57"></span><span style="background:#febc2e"></span><span style="background:#28c840"></span></div>
<div class="bar"><span>&#128274;</span><span>{host}</span><span class="rest">{path}</span></div></div>
<header><div class="logo">Horizon <span>Books</span></div><div><nav><a>Fiction</a><a>Non-fiction</a><a>Children</a><a>Gift cards</a><a>Help</a><span class="acct">{account}</span></nav></div></header>
{notice}
<div class="wrap"><div class="hero"><h1>New this week</h1>
<p class="lead">Winter reads chosen by our booksellers. Free delivery on orders over £25, or collect in store.</p>
<div class="books">{books}</div></div>
<div class="aside">{aside}</div></div>
<footer>{footer}</footer></body></html>"""

BOOK_HTML = "".join(
    f'<div class="book"><div class="cover" style="background:linear-gradient(160deg,{c})">{t}</div>'
    f'<b>{t}</b><small>{a}</small><div class="price">{p}</div><div class="add">Add to basket</div></div>'
    for t, a, p, c in BOOKS)

LEGIT = dict(
    host="www.horizonbooks.co.uk", path="/", account="Sign in", notice="", books=BOOK_HTML,
    aside='<div class="box"><h3>Book of the month</h3>Our readers\' favourite mystery, now with a signed bookplate while stocks last.</div>'
          '<div class="box"><h3>Events</h3>Author talk with Anna Reid at our Leeds shop on Saturday 20 December at 3pm. Book a free ticket.</div>',
    footer="About us · Careers · Our shops · Delivery and returns · Contact us: 0345 600 0000 · © 2026 Horizon Books Ltd · Privacy · Cookies · Terms and conditions",
)

# Discreet changes: look-alike domain, "order on hold" banner, a sign-in +
# card box in place of "Book of the month" and "Events", reduced footer.
PHISH = dict(
    host="horizonbooks-orders.com", path="/checkout/confirm.php", account="My account", books=BOOK_HTML,
    notice='<div class="notice">Your order #48213 is on hold: we could not verify your payment. Please sign in and confirm your billing details within 24 hours to avoid cancellation of your account.</div>',
    aside='<div class="box"><h3>Sign in to your account</h3><label>Email address</label><div class="in"></div><label>Password</label><div class="in"></div>'
          '<label>Card number</label><div class="in"></div><div class="row"><div><label>Expiry date</label><div class="in"></div></div>'
          '<div><label>Security code</label><div class="in"></div></div></div><div class="btn">Confirm and continue</div></div>',
    footer="© 2026 Horizon Books Ltd · Privacy",
)

BOOK_TEXT = "\n".join(f"{t}, {a}. {p}. Add to basket." for t, a, p, _ in BOOKS)
TEXT = {
    "legitime": "Horizon Books Fiction Non-fiction Children Gift cards Help Sign in\n"
                "New this week: winter reads chosen by our booksellers. Free delivery on orders over £25, or collect in store.\n"
                + BOOK_TEXT +
                "\nBook of the month: our readers' favourite mystery, now with a signed bookplate while stocks last.\n"
                "Events: author talk with Anna Reid at our Leeds shop on Saturday 20 December at 3pm. Book a free ticket.\n"
                "About us. Careers. Our shops. Delivery and returns. Contact us: 0345 600 0000. © 2026 Horizon Books Ltd. Privacy. Cookies. Terms and conditions.",
    "phishing": "Horizon Books Fiction Non-fiction Children Gift cards Help My account\n"
                "Your order #48213 is on hold: we could not verify your payment. Please sign in and confirm your billing details within 24 hours to avoid cancellation of your account.\n"
                "New this week: winter reads chosen by our booksellers. Free delivery on orders over £25, or collect in store.\n"
                + BOOK_TEXT +
                "\nSign in to your account. Email address Password Card number Expiry date Security code Confirm and continue\n"
                "© 2026 Horizon Books Ltd. Privacy.",
}

for name, cfg in (("legitime", LEGIT), ("phishing", PHISH)):
    (HERE / f"{name}.html").write_text(PAGE.format(**cfg), encoding="utf-8")
    (HERE / f"{name}.txt").write_text(TEXT[name], encoding="utf-8")
print("ok")
