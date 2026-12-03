"""
reports/email_report.py
========================
Builds the "Fleet & Volumes" email (HTML + chart images) from the same data
and chart functions as the dashboard.

    subject, html, images = build_email()

`html` references the images as "cid:<name>" (inline attachments), which is
what Outlook needs. Used by make_email.py (open_email.bat).
"""

import pandas as pd

from reports import common as c
from reports import fleet_long_term as F
from reports import top10_cargo_clients as T

EMAIL_WIDTH = 900  # px, width of charts / tables in the email body


# ── Charts -> PNG ─────────────────────────────────────────────────────────────
def _png(fig, height: int) -> bytes:
    """Static image for the email (Outlook can't show interactive charts).
    Rendered at the email width (x2 for sharpness), without title (the email
    section header already gives it)."""
    fig.update_layout(title=None, font=dict(size=13), margin=dict(l=60, r=15, t=20, b=45))
    try:
        return fig.to_image(format="png", width=EMAIL_WIDTH, height=height, scale=2)
    except Exception:
        # kaleido >= 1 needs Chrome: download a private copy once, then retry
        import kaleido
        kaleido.get_chrome_sync()
        return fig.to_image(format="png", width=EMAIL_WIDTH, height=height, scale=2)


# ── HTML helpers (inline styles only = renders correctly in Outlook) ─────────
RED, DARK, MUTED = c.BRAND_RED, c.BRAND_DARK, c.MUTED_TEXT
FONT = "Calibri, Aptos, Arial, sans-serif"   # Outlook's default look
W = EMAIL_WIDTH


def _kpi(label, value, sub=""):
    return (f'<td style="padding:10px 14px;border-left:4px solid {RED};background:#F7F7F7;font-family:{FONT};">'
            f'<div style="font-size:10pt;color:{MUTED};">{label}</div>'
            f'<div style="font-size:20pt;font-weight:bold;color:{DARK};">{value}</div>'
            f'<div style="font-size:9pt;color:{MUTED};">{sub}</div></td>'
            f'<td style="width:10px;"></td>')


def _section(title):
    return (f'<p style="margin:24px 0 6px 0;padding-bottom:4px;border-bottom:2px solid {RED};'
            f'max-width:{W}px;font-family:{FONT};font-size:14pt;font-weight:bold;color:{DARK};">{title}</p>')


def _img(name, alt):
    return f'<p style="margin:6px 0;"><img src="cid:{name}" width="{W}" alt="{alt}" style="display:block;"></p>'


def _table(head, rows):
    th = "".join(f'<th align="left" style="padding:5px 10px;background:{DARK};color:#ffffff;'
                 f'font-family:{FONT};font-size:10pt;">{h}</th>' for h in head)
    tr = "".join("<tr>" + "".join(
        f'<td style="padding:5px 10px;border-bottom:1px solid #E6E6E6;font-family:{FONT};'
        f'font-size:10.5pt;color:{DARK};">{v}</td>' for v in r) + "</tr>" for r in rows)
    return (f'<table cellpadding="0" cellspacing="0" style="border-collapse:collapse;width:{W}px;'
            f'margin:6px 0;">{th and "<tr>" + th + "</tr>"}{tr}</table>')


def _note(text):
    return f'<p style="font-family:{FONT};font-size:11pt;color:{MUTED};">{text}</p>'


def _signed(v: int) -> str:
    return f"{v:+d}" if v else "0"


def _pct(new: float, old: float) -> str:
    return f"{(new - old) / old * 100:+.1f}%" if old else "n/a"


# ── Build ─────────────────────────────────────────────────────────────────────
def build_email(today: pd.Timestamp = None, dashboard_url: str = "") -> tuple:
    today = (today or pd.Timestamp.now()).normalize()
    wk = today - pd.Timedelta(days=7)            # same day last week (WoW reference)
    images, body, points, kpis, sources = {}, [], [], [], []

    # ── Fleet (Vessel_segments + Vessel_segments_2), same defaults as the page
    try:
        fl = F.load_fleet()
        df = fl["df"]
        statuses = None
        if fl.get("has_status"):
            wanted = {s.lower() for s in F.DEFAULT_STATUSES}
            statuses = [s for s in df["status"].unique() if s.lower() in wanted]
        exclude_tct = fl["tct_col"] is not None
        lt, _, _ = F.fleet_on_hire(df, today, 0, False, exclude_tct, statuses=statuses)
        lt = lt[~lt["past"]]
        seg = F.tc_segments(df, statuses, exclude_tct, F.SEGMENT_ORDER)
        on = F.count_on_hire(seg, [today, wk, today - pd.DateOffset(years=1)])
        on = on.reindex(columns=F.SEGMENT_ORDER, fill_value=0)
        ref = on.sum(axis=1).tolist()            # [today, last week, last year]
        seg_wow = (on.iloc[0] - on.iloc[1]).astype(int)
        delivered_wk = seg[(seg["delivery"] > wk) & (seg["delivery"] <= today)]["vessel_code"].nunique()
        redelivered_wk = seg[(seg["redelivery"] > wk) & (seg["redelivery"] <= today)]["vessel_code"].nunique()
        ts = F.count_on_hire(seg, pd.date_range(
            (today - pd.DateOffset(months=24)).to_period("M").to_timestamp(),
            today + pd.DateOffset(months=12), freq="MS").union(pd.DatetimeIndex([today])))
        soon = lt[lt["redelivery"] < today + pd.DateOffset(months=3)].sort_values("redelivery")
        counts = lt["segment"].value_counts()
        d_wow, d_yoy = ref[0] - ref[1], ref[0] - ref[2]
        by_seg = " / ".join(f"{int(counts.get(sg, 0))} {sg} ({_signed(int(seg_wow[sg]))})"
                            for sg in ["Dry", "Wet", "Gas"])

        points += [f"<b>{ref[0]} TCs on hire</b> today, <b>{_signed(d_wow)} WoW</b> "
                   f"({_signed(d_yoy)} YoY) — {by_seg}.",
                   f"This week: <b>{delivered_wk} vessel(s) delivered</b>, "
                   f"<b>{redelivered_wk} redelivered</b>.",
                   f"{len(soon)} vessels redeliver in the next 3 months."]
        kpis += [_kpi("TCs on hire", ref[0], f"{_signed(d_wow)} WoW · {_signed(d_yoy)} YoY"),
                 _kpi("Redeliveries &lt; 3 months", len(soon), "vessels")]

        images["fleet"] = _png(F._by_bucket(lt, "", ""), 430)
        images["tcs_over_time"] = _png(F._ts_chart(ts, today), 410)
        body += [_section("1 · Fleet — time remaining until redelivery"),
                 _img("fleet", "Fleet by remaining period"),
                 _section("2 · TCs on hire over time (2 years + 12 months ahead)"),
                 _img("tcs_over_time", "TCs on hire over time"),
                 _section("3 · Redeliveries in the next 3 months")]
        rows = [(r.vessel_code, r.vessel_type, r.segment, f"{r.redelivery:%d %b %Y}")
                for r in soon.itertuples()]
        body.append(_table(["Vessel", "Type", "Segment", "Redelivery"], rows) if rows
                    else _note("No redelivery in the next 3 months."))
        sources.append("Vessel_segments, Vessel_segments_2 (Status Delivered / Redelivered / Fixed"
                       + (", TCT excluded)" if exclude_tct else ")"))
    except Exception as e:
        body += [_section("Fleet"), _note(f"Fleet data unavailable: {e}")]

    # ── Volumes (Tonnes_moved_yoy_segment_size)
    try:
        ton = c.prepare(c.fetch())
        ytd = ton[(ton["Year"] == today.year) & (ton[c.COL_CP_DATE] <= today)]
        prior = ton[(ton["Year"] == today.year - 1)
                    & (ton[c.COL_CP_DATE] <= today.replace(year=today.year - 1))]
        ytd_t, prior_t = ytd[c.COL_QTY].sum(), prior[c.COL_QTY].sum()
        yoy = (ytd_t - prior_t) / prior_t * 100 if prior_t else None
        yoy_txt = f"{yoy:+.1f}% YoY" if yoy is not None else "no prior-year data"

        # Week over week, based on CP Date: this week = last 7 days, previous week = the 7 days before
        this_w = ton[(ton[c.COL_CP_DATE] > wk) & (ton[c.COL_CP_DATE] <= today)]
        prev_w = ton[(ton[c.COL_CP_DATE] > wk - pd.Timedelta(days=7)) & (ton[c.COL_CP_DATE] <= wk)]
        n_cargo = (lambda d: d[T.COL_CARGO_ID].nunique()) if T.COL_CARGO_ID in ton.columns else len
        w_t, pw_t = this_w[c.COL_QTY].sum(), prev_w[c.COL_QTY].sum()
        w_n, pw_n = n_cargo(this_w), n_cargo(prev_w)
        top_grade = (this_w.groupby(c.COL_CARGO_GRADE)[c.COL_QTY].sum().idxmax() if len(this_w) else None)

        points += [f"This week: <b>{c.human(w_t)} t</b> fixed across {w_n} cargoes, "
                   f"<b>{_pct(w_t, pw_t)} WoW</b> (previous week {c.human(pw_t)} t / {pw_n} cargoes)"
                   + (f" — mainly {top_grade}." if top_grade else "."),
                   f"YTD: {c.human(ytd_t)} t moved (+{c.human(w_t)} t this week), {yoy_txt}."]
        kpis += [_kpi("Tonnes this week", c.human(w_t), f"{_pct(w_t, pw_t)} WoW · {w_n} cargoes"),
                 _kpi(f"Tonnes YTD {today.year}", c.human(ytd_t),
                      f"{yoy:+.1f}% YoY" if yoy is not None else "")]

        fig = c.stacked_bar(c.chart_data(c.pivot_by(ytd, c.COL_CARGO_GRADE, "Month"), 6),
                            x_title="", y_title="Tonnes")
        c.style_figure(fig, height=430, legend="bottom")
        images["ytd"] = _png(fig, 430)
        body += [_section(f"4 · Tonnes moved YTD {today.year} by cargo grade"), _img("ytd", "Tonnes YTD")]
        sources.append(c.TONNES_REPORT)

    except Exception as e:
        body += [_section("Volumes"), _note(f"Volume data unavailable: {e}")]

    link = (f' · <a href="{dashboard_url}" style="color:{RED};">Open the full dashboard</a>'
            if dashboard_url else "")
    p = f'font-family:{FONT};font-size:11pt;color:{DARK};'
    html = f"""<html><body style="{p}">
<p style="{p}margin:0 0 10px 0;">Hi all,</p>
<p style="{p}margin:0 0 10px 0;">Please find below the weekly freight desk snapshot as of <b>{today:%d %B %Y}</b> (WoW = vs {wk:%d %b}, YoY = vs same date last year).</p>
<p style="{p}margin:14px 0 4px 0;"><b>Key points</b></p>
<ul style="{p}margin:0 0 14px 0;">{"".join(f'<li style="margin:2px 0;">{x}</li>' for x in points)}</ul>
<table cellpadding="0" cellspacing="0" style="width:{W}px;margin:8px 0 4px 0;"><tr>{"".join(kpis)}</tr></table>
{"".join(body)}
<p style="font-family:{FONT};font-size:9pt;color:{MUTED};margin-top:24px;">
  Source: IMOS reports {" · ".join(sources)} (Veslink API) · Generated {pd.Timestamp.now():%d %b %Y %H:%M}{link}</p>
</body></html>"""

    subject = f"Weekly freight desk snapshot — Fleet & Volumes — {today:%d %b %Y}"
    return subject, html, images
