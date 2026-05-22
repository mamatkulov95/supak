from PIL import Image, ImageDraw, ImageFont
import os
from datetime import datetime

REPORTS_DIR = os.path.join(os.path.dirname(__file__), "reports")
os.makedirs(REPORTS_DIR, exist_ok=True)

# Colors
BG = (255, 255, 255)
HEADER_BG = (30, 30, 30)
HEADER_TEXT = (255, 255, 255)
ROW_ODD = (248, 248, 245)
ROW_EVEN = (255, 255, 255)
TOTAL_BG = (21, 128, 61)
TOTAL_TEXT = (255, 255, 255)
BORDER = (220, 220, 215)
TEXT_MAIN = (26, 26, 26)
TEXT_MUTED = (100, 100, 100)
ACCENT = (21, 128, 61)
TITLE_BG = (240, 253, 244)

def get_font(size, bold=False):
    try:
        if bold:
            return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", size)
        return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size)
    except:
        return ImageFont.load_default()

def fmt_money(amount):
    return f"{int(amount):,} so'm".replace(",", " ")

def fmt_date(d):
    try:
        return datetime.strptime(d, "%Y-%m-%d").strftime("%d.%m.%Y")
    except:
        return d

def generate_report1(records, start_date, end_date, all_dates, workers):
    """
    Hisobot 1: Xodimlar x Sanalar jadval
    Rows = xodimlar, Columns = sanalar, qiymat = kunlik maosh
    """
    if not records or not all_dates or not workers:
        return None

    # Build data matrix
    worker_map = {w["id"]: w["name"] for w in workers}
    # date -> worker_id -> wage
    data = {}
    for r in records:
        d = r["work_date"]
        wid = r["worker_id"]
        if d not in data:
            data[d] = {}
        data[d][wid] = r["daily_wage"]

    # worker totals
    worker_totals = {}
    for wid in worker_map:
        worker_totals[wid] = sum(data.get(d, {}).get(wid, 0) for d in all_dates)

    # date totals
    date_totals = {d: sum(data.get(d, {}).values()) for d in all_dates}
    grand_total = sum(worker_totals.values())

    # Layout
    pad = 28
    row_h = 38
    header_h = 52
    title_h = 70
    footer_h = 50

    name_col = 160
    date_col = 110
    total_col = 130

    n_dates = len(all_dates)
    n_workers = len(workers)

    width = pad*2 + name_col + date_col * n_dates + total_col
    height = title_h + header_h + row_h * n_workers + footer_h + pad

    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)

    f12 = get_font(12)
    f13 = get_font(13)
    f14 = get_font(14, bold=True)
    f15 = get_font(15, bold=True)
    f11 = get_font(11)

    # Title bar
    draw.rectangle([0, 0, width, title_h], fill=TITLE_BG)
    draw.rectangle([0, title_h-3, width, title_h], fill=ACCENT)
    draw.text((pad, 14), "KUNLIK ISH HAQLARI JADVALI", font=f15, fill=ACCENT)
    period = f"{fmt_date(start_date)} — {fmt_date(end_date)}"
    draw.text((pad, 40), period, font=f12, fill=TEXT_MUTED)

    # Header row
    hy = title_h
    draw.rectangle([0, hy, width, hy+header_h], fill=HEADER_BG)
    draw.text((pad+6, hy+16), "Xodim", font=f13, fill=HEADER_TEXT)
    for i, d in enumerate(all_dates):
        x = pad + name_col + date_col*i
        draw.text((x+8, hy+10), fmt_date(d)[:5], font=f11, fill=(180,180,180))
        draw.text((x+8, hy+26), fmt_date(d)[6:], font=f11, fill=(180,180,180))
    x_total = pad + name_col + date_col*n_dates
    draw.text((x_total+10, hy+16), "JAMI", font=f14, fill=HEADER_TEXT)

    # Worker rows
    for wi, w in enumerate(workers):
        wid = w["id"]
        ry = title_h + header_h + row_h * wi
        bg = ROW_ODD if wi % 2 == 0 else ROW_EVEN
        draw.rectangle([0, ry, width, ry+row_h], fill=bg)
        draw.line([0, ry+row_h-1, width, ry+row_h-1], fill=BORDER, width=1)

        draw.text((pad+6, ry+10), w["name"], font=f13, fill=TEXT_MAIN)
        for i, d in enumerate(all_dates):
            x = pad + name_col + date_col*i
            wage = data.get(d, {}).get(wid, 0)
            if wage > 0:
                draw.text((x+8, ry+10), fmt_money(wage), font=f12, fill=TEXT_MAIN)
            else:
                draw.text((x+8, ry+14), "—", font=f12, fill=TEXT_MUTED)
            draw.line([x, ry, x, ry+row_h], fill=BORDER, width=1)

        x_total = pad + name_col + date_col*n_dates
        draw.line([x_total, ry, x_total, ry+row_h], fill=BORDER, width=1)
        wt = worker_totals.get(wid, 0)
        draw.text((x_total+8, ry+10), fmt_money(wt), font=get_font(12, bold=True), fill=ACCENT)

    # Footer totals
    fy = title_h + header_h + row_h * n_workers
    draw.rectangle([0, fy, width, fy+footer_h], fill=TOTAL_BG)
    draw.text((pad+6, fy+14), "JAMI KUNLAR", font=f14, fill=TOTAL_TEXT)
    for i, d in enumerate(all_dates):
        x = pad + name_col + date_col*i
        dt = date_totals.get(d, 0)
        draw.text((x+4, fy+14), fmt_money(dt), font=get_font(11, bold=True), fill=TOTAL_TEXT)
    x_total = pad + name_col + date_col*n_dates
    draw.text((x_total+6, fy+14), fmt_money(grand_total), font=get_font(13, bold=True), fill=TOTAL_TEXT)

    # Timestamp
    ts = datetime.now().strftime("%d.%m.%Y %H:%M")
    draw.text((pad, height-18), f"Hisobot: {ts}", font=f11, fill=TEXT_MUTED)

    path = os.path.join(REPORTS_DIR, f"report1_{start_date}_{end_date}.png")
    img.save(path, "PNG", quality=95)
    return path


def generate_report2(records, start_date, end_date, workers):
    """
    Hisobot 2: Xodim jami ishlagan davrda
    """
    if not records or not workers:
        return None

    worker_map = {w["id"]: w["name"] for w in workers}
    worker_days = {w["id"]: 0 for w in workers}
    worker_totals = {w["id"]: 0.0 for w in workers}

    for r in records:
        wid = r["worker_id"]
        if wid in worker_totals:
            worker_totals[wid] += r["daily_wage"]
            worker_days[wid] += 1

    grand_total = sum(worker_totals.values())
    total_days = sum(worker_days.values())

    pad = 28
    row_h = 48
    header_h = 50
    title_h = 80
    footer_h = 56

    col_num = 50
    col_name = 200
    col_days = 90
    col_avg = 140
    col_total = 160

    n_workers = len(workers)
    width = pad*2 + col_num + col_name + col_days + col_avg + col_total
    height = title_h + header_h + row_h * n_workers + footer_h + pad + 20

    img = Image.new("RGB", (width, height), BG)
    draw = ImageDraw.Draw(img)

    f11 = get_font(11)
    f12 = get_font(12)
    f13 = get_font(13)
    f14 = get_font(14, bold=True)
    f15 = get_font(15, bold=True)

    # Title
    draw.rectangle([0, 0, width, title_h], fill=TITLE_BG)
    draw.rectangle([0, title_h-3, width, title_h], fill=ACCENT)
    draw.text((pad, 16), "XODIMLAR UMUMIY HISOBOTI", font=f15, fill=ACCENT)
    draw.text((pad, 44), f"Davr: {fmt_date(start_date)} — {fmt_date(end_date)}", font=f12, fill=TEXT_MUTED)

    # Header
    hy = title_h
    draw.rectangle([0, hy, width, hy+header_h], fill=HEADER_BG)
    cols = ["#", "Xodim ismi", "Kun", "O'rtacha/kun", "Jami summa"]
    xs = [pad, pad+col_num, pad+col_num+col_name, pad+col_num+col_name+col_days,
          pad+col_num+col_name+col_days+col_avg]
    for i, (col, x) in enumerate(zip(cols, xs)):
        draw.text((x+6, hy+16), col, font=f13, fill=HEADER_TEXT)

    # Rows sorted by total desc
    sorted_workers = sorted(workers, key=lambda w: worker_totals.get(w["id"], 0), reverse=True)

    for wi, w in enumerate(sorted_workers):
        wid = w["id"]
        ry = title_h + header_h + row_h * wi
        bg = ROW_ODD if wi % 2 == 0 else ROW_EVEN
        draw.rectangle([0, ry, width, ry+row_h], fill=bg)
        draw.line([0, ry+row_h-1, width, ry+row_h-1], fill=BORDER, width=1)

        days = worker_days.get(wid, 0)
        total = worker_totals.get(wid, 0)
        avg = total / days if days > 0 else 0

        values = [
            str(wi+1),
            w["name"],
            f"{days} kun",
            fmt_money(avg),
            fmt_money(total)
        ]
        for i, (val, x) in enumerate(zip(values, xs)):
            draw.line([x, ry, x, ry+row_h], fill=BORDER, width=1)
            if i == 4:
                draw.text((x+8, ry+14), val, font=get_font(13, bold=True), fill=ACCENT)
            elif i == 1:
                draw.text((x+8, ry+10), val, font=f13, fill=TEXT_MAIN)
                draw.text((x+8, ry+28), w.get("position",""), font=f11, fill=TEXT_MUTED)
            else:
                draw.text((x+8, ry+14), val, font=f12, fill=TEXT_MAIN)

    # Footer
    fy = title_h + header_h + row_h * n_workers
    draw.rectangle([0, fy, width, fy+footer_h], fill=TOTAL_BG)
    draw.text((pad+6, fy+8), "JAMI:", font=f14, fill=TOTAL_TEXT)
    draw.text((xs[2]+8, fy+8), f"{total_days} kun", font=f14, fill=TOTAL_TEXT)
    draw.text((xs[4]+6, fy+8), fmt_money(grand_total), font=get_font(15, bold=True), fill=TOTAL_TEXT)
    draw.text((pad+6, fy+30), f"Jami {n_workers} nafar xodim", font=f11, fill=(180,220,180))

    ts = datetime.now().strftime("%d.%m.%Y %H:%M")
    draw.text((pad, height-18), f"Hisobot: {ts}", font=f11, fill=TEXT_MUTED)

    path = os.path.join(REPORTS_DIR, f"report2_{start_date}_{end_date}.png")
    img.save(path, "PNG", quality=95)
    return path
