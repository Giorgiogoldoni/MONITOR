#!/usr/bin/env python3
"""Build a multi-sheet Excel history from MONITOR snapshots."""
import json, re, unicodedata
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Border, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
etfs = json.loads((ROOT / "data/index.json").read_text(encoding="utf-8")).get("etfs", {})
OUT = ROOT / "exports/MONITOR_ETF_Holdings.xlsx"

def norm(s):
    s=unicodedata.normalize("NFKD",str(s or "")).encode("ascii","ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+","",s)
def holding_key(h):
    return norm(h.get("ticker")) or norm(h.get("name"))

wb=Workbook(); summary=wb.active; summary.title="RIEPILOGO"
navy="17365D"; green="D9EAD3"; red="F4CCCC"; yellow="FFF2CC"
headfill=PatternFill("solid",fgColor=navy); headfont=Font(color="FFFFFF",bold=True)
thin=Side(style="thin",color="D9E1F2")
summary.append(["ETF","Ultima data","Snapshots","N. holdings ultimo snapshot","Note copertura","Foglio"])
for c in summary[1]: c.fill=headfill;c.font=headfont
summary.freeze_panes="A2"; summary.auto_filter.ref="A1:F1"
for etf, date_list in sorted(etfs.items()):
    dates=sorted(date_list); snaps={}; notes=[]
    for d in dates:
        path=ROOT/"data/holdings"/etf/(d+".json")
        if not path.exists(): continue
        try: s=json.loads(path.read_text(encoding="utf-8"))
        except Exception as e: notes.append(f"Errore {d}: {e}"); continue
        snaps[d]=s
        src=str(s.get("source",""))
        if s.get("partial") or "partial" in src.lower() or "top 10" in src.lower():
            notes.append(f"PARZIALE {d}: {src}")
    dates=[d for d in dates if d in snaps]
    if not dates: continue
    holdings={}
    for d,snap in snaps.items():
        for h in snap.get("holdings",[]):
            k=holding_key(h)
            if not k: continue
            entry=holdings.setdefault(k,{"ticker":h.get("ticker",""),"name":h.get("name","")})
            if h.get("ticker"): entry["ticker"]=h["ticker"]
            if len(h.get("name",""))>len(entry["name"]): entry["name"]=h.get("name","")
    sh=wb.create_sheet(etf[:31])
    sh.append(["Ticker","Nome"]+dates+["Δ ultima (pp)","Ultimo peso","Nota"])
    for c in sh[1]: c.fill=headfill;c.font=headfont
    for k,meta in sorted(holdings.items(),key=lambda z:(z[1]["ticker"] or z[1]["name"]).lower()):
        vals=[]
        for d in dates:
            val=next((x.get("weight") for x in snaps[d].get("holdings",[]) if holding_key(x)==k),None)
            vals.append(val)
        last=vals[-1]; prev=vals[-2] if len(vals)>1 else None
        delta=last-prev if last is not None and prev is not None else None
        status=""
        if last is not None and prev is None: status="Nuova/rientrata"
        elif last is None and prev is not None: status="Assente ultimo snapshot (verificare)"
        sh.append([meta["ticker"],meta["name"]]+[v/100 if v is not None else None for v in vals]+[delta if delta is not None else None,last/100 if last is not None else None,status])
    sh.insert_rows(1,2)
    sh["A1"]=f"{etf} — storico partecipazioni"; sh["A1"].font=Font(size=15,bold=True,color=navy)
    sh["A2"]="Percentuali holdings in %. Δ = variazione in punti percentuali; assenze non equivalgono a uscite certe."
    sh["A2"].font=Font(italic=True,color="666666")
    header=3; first_data=4
    sh.freeze_panes="C4"; sh.auto_filter.ref=f"A{header}:{get_column_letter(sh.max_column)}{sh.max_row}"
    sh.row_dimensions[header].height=30
    sh.column_dimensions["A"].width=14; sh.column_dimensions["B"].width=48
    for ci in range(3,3+len(dates)): sh.column_dimensions[get_column_letter(ci)].width=12
    delta_col=3+len(dates); last_col=delta_col+1; status_col=last_col+1
    sh.column_dimensions[get_column_letter(delta_col)].width=14
    sh.column_dimensions[get_column_letter(last_col)].width=13
    sh.column_dimensions[get_column_letter(status_col)].width=32
    for row in sh.iter_rows(min_row=first_data):
        for c in row:
            c.border=Border(bottom=thin)
        for ci in range(3,3+len(dates)):
            row[ci-1].number_format="0.00%"
        row[last_col-1].number_format="0.00%"
        dv=row[delta_col-1].value
        if dv is not None:
            row[delta_col-1].number_format='0.00" pp"'
            row[delta_col-1].fill=PatternFill("solid",fgColor=green if dv>0 else red if dv<0 else "FFFFFF")
        if row[-1].value: row[-1].fill=PatternFill("solid",fgColor=yellow)
    for shrow in sh.iter_rows():
        for c in shrow: c.alignment=c.alignment.copy(vertical="center")
    sh.sheet_view.showGridLines=False
    sh.sheet_properties.tabColor="5B9BD5"
    sh.sheet_properties.pageSetUpPr.fitToPage=True; sh.page_setup.fitToWidth=1; sh.page_setup.fitToHeight=0; sh.page_setup.orientation="landscape"
    summary.append([etf,dates[-1],len(dates),len(snaps[dates[-1]].get("holdings",[])), " | ".join(notes) or "Nessuna segnalazione parziale",etf])
for r in range(2,summary.max_row+1):
    if "PARZIALE" in str(summary.cell(r,5).value).upper(): summary.cell(r,5).fill=PatternFill("solid",fgColor=yellow)
for col,w in {"A":13,"B":16,"C":13,"D":25,"E":72,"F":16}.items(): summary.column_dimensions[col].width=w
summary.sheet_view.showGridLines=False
summary.sheet_properties.pageSetUpPr.fitToPage=True; summary.page_setup.fitToWidth=1; summary.page_setup.orientation="landscape"
OUT.parent.mkdir(parents=True,exist_ok=True); wb.save(OUT)
print(f"Excel creato: {OUT}; fogli: {len(wb.sheetnames)}")
