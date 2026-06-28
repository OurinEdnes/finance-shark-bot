"""
Modul layanan pembangkit laporan (Report & Chart Service).

Menghasilkan file laporan keuangan dalam format Excel (.xlsx), CSV (.csv),
serta PDF (.pdf), dan visualisasi grafik pengeluaran bulanan menggunakan Matplotlib.
"""

from datetime import datetime
from pathlib import Path
from typing import List, Optional
import pandas as pd
import matplotlib.pyplot as plt
from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image as RLImage
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from sqlalchemy.ext.asyncio import AsyncSession
from app.config.settings import settings
from app.database.models import Transaction
from app.database.crud import get_transactions_by_period, get_summary_by_period
from app.utils.formatter import format_rupiah
from app.utils.helper import get_current_time


async def generate_chart(session: AsyncSession, user_id: int, start_date: datetime, end_date: datetime) -> Optional[str]:
    """
    Membuat grafik diagram kue (pie chart) pengeluaran per kategori.
    
    Returns:
        Optional[str]: Path file gambar grafik yang disimpan lokal.
    """
    txs = await get_transactions_by_period(session, user_id, start_date, end_date)
    expense_txs = [t for t in txs if t.type == "expense"]
    if not expense_txs:
        return None

    # Kelompokkan berdasarkan kategori
    cat_totals = {}
    for t in expense_txs:
        cat_totals[t.category] = cat_totals.get(t.category, 0.0) + t.amount

    labels = list(cat_totals.keys())
    sizes = list(cat_totals.values())

    # Styling Matplotlib visual premium
    plt.figure(figsize=(7, 5), facecolor='#1e1e2e')
    ax = plt.subplot()
    ax.set_facecolor('#1e1e2e')
    
    # Palet warna modern harmonious
    colors_list = ['#f38ba8', '#fab387', '#f9e2af', '#a6e3a1', '#89b4fa', '#cba6f7']
    
    wedges, texts, autotexts = ax.pie(
        sizes, labels=labels, autopct='%1.1f%%', startangle=140,
        colors=colors_list[:len(labels)], textprops=dict(color="white")
    )
    for autotext in autotexts:
        autotext.set_color('#11111b')
        autotext.set_weight('bold')

    plt.title("Komposisi Pengeluaran Bulan Ini", color="white", fontsize=14, fontweight='bold', pad=20)
    plt.tight_layout()

    filename = f"chart_{user_id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.png"
    file_path = settings.reports_dir / filename
    plt.savefig(file_path, dpi=150, facecolor='#1e1e2e')
    plt.close()
    return str(file_path)


async def export_excel_csv(session: AsyncSession, user_id: int, start_date: datetime, end_date: datetime, fmt: str = "xlsx") -> Optional[str]:
    """
    Mengekspor riwayat transaksi ke format Excel atau CSV.
    """
    txs = await get_transactions_by_period(session, user_id, start_date, end_date)
    if not txs:
        return None

    data = []
    for t in txs:
        data.append({
            "ID": t.id,
            "Tanggal": t.created_at.strftime("%Y-%m-%d %H:%M"),
            "Tipe": "Pemasukan" if t.type == "income" else "Pengeluaran",
            "Kategori": t.category,
            "Nominal (Rp)": t.amount,
            "Keterangan": t.description or ""
        })

    df = pd.DataFrame(data)
    filename = f"report_{user_id}_{datetime.now().strftime('%Y%m%d')}.{fmt}"
    file_path = settings.reports_dir / filename

    if fmt == "csv":
        df.to_csv(file_path, index=False, encoding="utf-8")
    else:
        df.to_excel(file_path, index=False, engine="openpyxl")

    return str(file_path)


async def export_pdf_report(session: AsyncSession, user_id: int, start_date: datetime, end_date: datetime) -> Optional[str]:
    """
    Mengekspor laporan keuangan lengkap bersertakan tabel dan grafik ke format PDF profesional standar.
    """
    txs = await get_transactions_by_period(session, user_id, start_date, end_date)
    totals = await get_summary_by_period(session, user_id, start_date, end_date)
    chart_path = await generate_chart(session, user_id, start_date, end_date)

    filename = f"report_{user_id}_{datetime.now().strftime('%Y%m%d')}.pdf"
    file_path = settings.reports_dir / filename

    doc = SimpleDocTemplate(str(file_path), pagesize=letter)
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle('TitleStyle', parent=styles['Heading1'], fontSize=18, textColor=colors.HexColor("#1e1e2e"), alignment=1)
    sub_style = ParagraphStyle('SubStyle', parent=styles['Normal'], fontSize=12, textColor=colors.HexColor("#45475a"), alignment=1)

    elements = []
    elements.append(Paragraph("<b>LAPORAN KEUANGAN SHARK BOT</b>", title_style))
    elements.append(Spacer(1, 10))
    elements.append(Paragraph(f"Periode: {start_date.strftime('%d-%m-%Y')} s/d {end_date.strftime('%d-%m-%Y')}", sub_style))
    elements.append(Spacer(1, 20))

    # Tabel Ringkasan
    balance = totals['income'] - totals['expense']
    summary_data = [
        ["Total Pemasukan", "Total Pengeluaran", "Saldo Akhir"],
        [format_rupiah(totals['income']), format_rupiah(totals['expense']), format_rupiah(balance)]
    ]
    t_summary = Table(summary_data, colWidths=[160, 160, 160])
    t_summary.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#89b4fa")),
        ('TEXTCOLOR', (0,0), (-1,0), colors.white),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 8),
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor("#cdd6f4"))
    ]))
    elements.append(t_summary)
    elements.append(Spacer(1, 25))

    # Masukkan grafik jika ada
    if chart_path and Path(chart_path).exists():
        elements.append(RLImage(chart_path, width=400, height=280))
        elements.append(Spacer(1, 20))

    # Tabel Riwayat Transaksi
    if txs:
        tx_data = [["Tanggal", "Tipe", "Kategori", "Nominal", "Keterangan"]]
        for t in txs[:30]:  # Batasi 30 baris agar rapi di halaman PDF
            tx_data.append([
                t.created_at.strftime("%d/%m/%Y"),
                "Income" if t.type == "income" else "Expense",
                t.category[:15],
                format_rupiah(t.amount),
                (t.description or "-")[:25]
            ])
        t_tx = Table(tx_data, colWidths=[70, 60, 100, 100, 150])
        t_tx.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#313244")),
            ('TEXTCOLOR', (0,0), (-1,0), colors.white),
            ('ALIGN', (0,0), (-1,-1), 'LEFT'),
            ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#a6adc8")),
            ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#f5f5f5")])
        ]))
        elements.append(t_tx)

    doc.build(elements)
    return str(file_path)
