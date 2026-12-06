"""mockkit — mockup màn hình kiểu wireframe như mẫu SWP391 (ref/ref_mockup_*.png).

    import sys; sys.path.insert(0, r"D:/duAnCaNhan/ElderCare/docs/swp391/kit")
    from mockkit import shot, page
    html = page("Đăng nhập", '''
        <label>Số điện thoại*</label><input>
        <label>Mật khẩu*</label><input type=password>
        <div class=row><button>Đăng nhập</button><button>Đăng ký</button></div>
        <a>Quên mật khẩu?</a>''', mobile=True)
    shot(html, r"D:/duAnCaNhan/ElderCare/docs/swp391/mockups/F01.png", w=380, h=640)

Class có sẵn (dùng thẳng trong HTML):
  .row (hàng ngang, cách 14px)  .grow  .muted  .big (nút to cho App Người già)  .danger (viền đậm, chữ đậm)
  table/th/td (header xám #ccc như mẫu)  select  input  textarea  button  a (link xanh gạch chân)
  .card (khung viền mảnh)  .tabs > span(.on)  .badge  .pager > span(.on)  .img (ô ảnh/video gạch chéo)
  .appbar (thanh tiêu đề mobile)  .navbar > span(.on) (thanh điều hướng dưới)  .toggle(.on)
"""
import os, subprocess, tempfile

CHROME = r"C:/Program Files/Google/Chrome/Application/chrome.exe"

CSS = r"""
*{box-sizing:border-box}
html,body{margin:0;background:#fff}
.frame{margin:6px;border:1.6px solid #111;border-radius:2px 6px 3px 5px/5px 2px 6px 3px;padding:18px 26px 22px;
  min-height:calc(100vh - 12px);font-family:Arial,Helvetica,sans-serif;color:#000}
.frame.mobile{padding:0 0 64px;position:relative;overflow:hidden}
.frame.mobile .body{padding:14px 18px}
h1{font:bold 30px Arial,Helvetica,sans-serif;margin:4px 0 16px}
.mobile h1{font-size:22px;margin:0}
.appbar{display:flex;align-items:center;gap:12px;padding:14px 18px;border-bottom:1.4px solid #888;font:bold 20px Arial}
.appbar .back{font-size:22px}
label{display:block;font:17px "Times New Roman",serif;margin:12px 0 6px}
input,select,textarea{font:17px "Times New Roman",serif;color:#000;width:100%;height:40px;padding:6px 10px;
  border:2px solid #a59d8f;border-radius:5px;background:#fff}
input::placeholder,textarea::placeholder{color:#aaa}
textarea{height:80px}
select{appearance:none;background:linear-gradient(#fff,#fff) padding-box;position:relative}
.sel{position:relative}.sel:after{content:"⌵";position:absolute;right:0;top:0;width:40px;height:40px;border-left:2px solid #a59d8f;
  display:flex;align-items:center;justify-content:center;font-size:18px}
button{font:17px "Times New Roman",serif;padding:8px 22px;border:2px solid #a59d8f;border-radius:5px;
  background:linear-gradient(#fafafa,#e6e6e6);color:#000;min-width:100px}
button.big{display:block;width:100%;height:96px;font:bold 26px Arial;margin:14px 0;border:2.5px solid #555}
button.danger,.danger{border:3px solid #000;font-weight:bold}
a{color:#2a1fff;text-decoration:underline;font:18px Arial;cursor:pointer}
.row{display:flex;gap:14px;align-items:center;margin:12px 0}
.grow{flex:1}
.muted{color:#666;font-size:14px}
table{border-collapse:collapse;width:100%;font:17px Arial;margin:10px 0}
th{background:#ccc;font-weight:bold;text-align:left;padding:10px 8px;border:1px solid #888}
td{padding:9px 8px;border:1px solid #888}
.card{border:1.4px solid #888;border-radius:6px;padding:10px 12px;margin:10px 0;font:16px Arial}
.tabs{display:flex;border-bottom:1.4px solid #888;margin:6px 0 10px}
.tabs span{padding:8px 14px;font:16px Arial}.tabs span.on{border:1.4px solid #888;border-bottom:3px solid #fff;margin-bottom:-1.4px;font-weight:bold}
.badge{display:inline-block;border:1.4px solid #555;border-radius:10px;padding:1px 9px;font:13px Arial}
.pager{display:inline-flex;gap:6px;background:#f2f2f2;padding:8px;margin-top:4px}
.pager span{min-width:32px;text-align:center;padding:5px 7px;color:#4a86e8;font:bold 20px Arial;background:#fff}
.pager span.on{background:#6d9eeb;color:#fff}
.img{border:1.4px solid #888;background:linear-gradient(to top right,transparent calc(50% - 1px),#999,transparent calc(50% + 1px)),
  linear-gradient(to bottom right,transparent calc(50% - 1px),#999,transparent calc(50% + 1px));min-height:140px}
.navbar{position:absolute;left:0;right:0;bottom:0;height:58px;border-top:1.4px solid #888;display:flex}
.navbar span{flex:1;display:flex;align-items:center;justify-content:center;font:13px Arial;text-align:center}
.navbar span.on{font-weight:bold;text-decoration:underline}
.toggle{display:inline-block;width:44px;height:24px;border:2px solid #a59d8f;border-radius:12px;position:relative;vertical-align:middle}
.toggle:after{content:"";position:absolute;top:2px;left:2px;width:16px;height:16px;border-radius:50%;background:#a59d8f}
.toggle.on:after{left:22px;background:#333}
"""


def page(title, body, mobile=False, back=False, navbar=None):
    """Trả về HTML hoàn chỉnh. mobile=True: khung điện thoại có appbar (title) + navbar tùy chọn
    navbar = ["Trang chủ", "*Cảnh báo", ...]  (dấu * = mục đang chọn)."""
    if mobile:
        nav = ""
        if navbar:
            nav = '<div class="navbar">' + "".join(
                f'<span class="on">{n[1:]}</span>' if n.startswith("*") else f"<span>{n}</span>" for n in navbar) + "</div>"
        head = f'<div class="appbar">{"<span class=back>←</span>" if back else ""}<span>{title}</span></div>' if title else ""
        inner = f'<div class="frame mobile">{head}<div class="body">{body}</div>{nav}</div>'
    else:
        inner = f'<div class="frame"><h1>{title}</h1>{body}</div>'
    return f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body>{inner}</body></html>'


def shot(html, png_path, w=380, h=700, scale=2):
    """Chụp HTML ra PNG (Chrome headless). Mobile: w≈380; Web CMS: w≈1100–1400."""
    os.makedirs(os.path.dirname(os.path.abspath(png_path)), exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        hp = os.path.join(td, "m.html")
        # Chrome headless có viewport tối thiểu ~500px -> ép kích thước trang đúng w x h
        fix = f"<style>html,body{{width:{w}px;height:{h}px;overflow:hidden}}.frame{{min-height:{h-12}px;width:{w-12}px}}</style>"
        with open(hp, "w", encoding="utf-8") as f: f.write(html.replace("</head>", fix + "</head>"))
        subprocess.run([CHROME, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                        f"--user-data-dir={os.path.join(td, 'prof')}", f"--window-size={w},{h}",
                        f"--force-device-scale-factor={scale}", f"--screenshot={os.path.abspath(png_path)}",
                        "file:///" + hp.replace(os.sep, "/")], check=True, capture_output=True, timeout=120)
    return png_path


if __name__ == "__main__":
    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "_mock_demo.png")
    shot(page("Đăng nhập", """<label>Số điện thoại*</label><input placeholder="09xx xxx xxx">
        <label>Mật khẩu*</label><input type=password>
        <div class=row><button>Đăng nhập</button><button>Đăng ký</button></div><a>Quên mật khẩu?</a>
        <button class=big>TÔI ỔN</button>""", mobile=True, navbar=["*Trang chủ", "Cảnh báo", "Cài đặt"]), out)
    assert os.path.getsize(out) > 5000
    print("ok", out)
