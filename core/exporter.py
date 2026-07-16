import io
import logging
import os
import tempfile
from datetime import datetime
import pandas as pd
import matplotlib.pyplot as plt

# ReportLab imports for professional PDF generation
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from models.ping_result import PingResult
from models.outage import Outage
from utils.constants import EXPORT_DIR
from utils.helpers import format_duration

logger = logging.getLogger("NetWatch")

def ensure_export_dir():
    if not os.path.exists(EXPORT_DIR):
        os.makedirs(EXPORT_DIR, exist_ok=True)

def get_safe_filename(host: str, prefix: str, ext: str) -> str:
    ensure_export_dir()
    safe_host = host.replace(".", "_").replace(":", "_").replace("/", "_")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return os.path.abspath(os.path.join(EXPORT_DIR, f"{prefix}_{safe_host}_{timestamp}.{ext}"))

def export_ping_history_to_csv(host: str, ping_history: list[PingResult], file_path: str = None) -> str:
    """
    Export the ping history list to a CSV file. Returns the path of the saved file.
    """
    if not file_path:
        file_path = get_safe_filename(host, "ping_history", "csv")

    try:
        data = []
        for r in ping_history:
            data.append({
                "Timestamp": r.timestamp.strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                "Host": r.host,
                "Status": "Online" if r.status else "Offline",
                "Latency (ms)": r.latency_ms if r.latency_ms is not None else "",
                "Bytes Sent": r.bytes_sent,
                "Error Message": r.error_msg or ""
            })

        df = pd.DataFrame(data)
        df.to_csv(file_path, index=False)
        logger.info(f"Ping history exported successfully to: {file_path}")
        return file_path
    except Exception as e:
        logger.error(f"Failed to export ping history to CSV: {e}")
        raise e

def export_outage_history_to_csv(host: str, outage_history: list[Outage], file_path: str = None) -> str:
    """
    Export the outage history list to a CSV file. Returns the path of the saved file.
    """
    if not file_path:
        file_path = get_safe_filename(host, "outage_history", "csv")

    try:
        data = []
        for o in outage_history:
            data.append({
                "Host": o.host,
                "Start Time": o.start_time.strftime("%Y-%m-%d %H:%M:%S"),
                "End Time": o.end_time.strftime("%Y-%m-%d %H:%M:%S") if o.end_time else "Ongoing",
                "Duration (seconds)": f"{o.duration_seconds:.1f}" if o.duration_seconds is not None else ""
            })

        df = pd.DataFrame(data)
        df.to_csv(file_path, index=False)
        logger.info(f"Outage history exported successfully to: {file_path}")
        return file_path
    except Exception as e:
        logger.error(f"Failed to export outage history to CSV: {e}")
        raise e

def export_graph_to_png(figure, host: str, file_path: str = None) -> str:
    """
    Export a matplotlib figure to a PNG image. Returns the path of the saved file.
    """
    if not file_path:
        file_path = get_safe_filename(host, "latency_graph", "png")

    try:
        # Save figure with tight bounding box to prevent cut-offs
        figure.savefig(file_path, bbox_inches="tight", dpi=150)
        logger.info(f"Latency graph exported successfully to: {file_path}")
        return file_path
    except Exception as e:
        logger.error(f"Failed to export latency graph to PNG: {e}")
        raise e

def export_pdf_report(
    host: str,
    stats: dict,
    outage_history: list[Outage],
    ping_history: list[PingResult],
    graph_figure,
    file_path: str = None
) -> str:
    """
    Generate a professional network monitoring PDF report for the host.
    """
    if not file_path:
        file_path = get_safe_filename(host, "monitoring_report", "pdf")

    temp_img_path = None
    try:
        # Save graph figure to a temporary file to load into PDF
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as f:
            temp_img_path = f.name
        
        # Adjust size for PDF rendering
        orig_size = graph_figure.get_size_inches()
        graph_figure.set_size_inches(6.5, 3.0)
        graph_figure.savefig(temp_img_path, bbox_inches="tight", dpi=150)
        # Restore size
        graph_figure.set_size_inches(*orig_size)

        # Setup PDF document
        doc = SimpleDocTemplate(
            file_path,
            pagesize=letter,
            rightMargin=36,
            leftMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()
        
        # Define clean, professional color palette styles
        title_style = ParagraphStyle(
            "ReportTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=22,
            leading=26,
            textColor=colors.HexColor("#111118"),
            alignment=0, # Left-aligned
            spaceAfter=15
        )
        
        heading_style = ParagraphStyle(
            "SectionHeader",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=18,
            textColor=colors.HexColor("#2c3e50"),
            spaceBefore=12,
            spaceAfter=6,
            keepWithNext=True
        )

        body_style = ParagraphStyle(
            "ReportBody",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#333333")
        )
        
        body_bold = ParagraphStyle(
            "ReportBodyBold",
            parent=body_style,
            fontName="Helvetica-Bold"
        )

        story = []

        # Header Title
        story.append(Paragraph("NetWatch Network Diagnostics Report", title_style))
        
        # Meta info
        meta_text = f"<b>Target Host:</b> {host} | <b>Generated At:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
        story.append(Paragraph(meta_text, body_style))
        story.append(Spacer(1, 10))

        # Divider line
        divider = Table([[""]], colWidths=[540], rowHeights=[2])
        divider.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#2c3e50")),
            ('BOTTOMPADDING', (0,0), (-1,-1), 0),
            ('TOPPADDING', (0,0), (-1,-1), 0),
        ]))
        story.append(divider)
        story.append(Spacer(1, 15))

        # Metrics section
        story.append(Paragraph("Summary Diagnostics", heading_style))
        
        status_color = "#2ecc71" if stats["state"] == "Online" else "#e74c3c" if stats["state"] == "Offline" else "#f1c40f"
        status_html = f"<font color='{status_color}'><b>{stats['state']}</b></font>"
        
        metrics_data = [
            [
                Paragraph("<b>Current Status:</b>", body_style), Paragraph(status_html, body_style),
                Paragraph("<b>Total Sent:</b>", body_style), Paragraph(str(stats["total_sent"]), body_style)
            ],
            [
                Paragraph("<b>Average Latency:</b>", body_style), Paragraph(f"{stats['avg_latency']:.1f} ms", body_style),
                Paragraph("<b>Successful Pings:</b>", body_style), Paragraph(str(stats["total_received"]), body_style)
            ],
            [
                Paragraph("<b>Minimum Latency:</b>", body_style), Paragraph(f"{stats['min_latency']:.1f} ms", body_style),
                Paragraph("<b>Failed Pings:</b>", body_style), Paragraph(str(stats["total_failed"]), body_style)
            ],
            [
                Paragraph("<b>Maximum Latency:</b>", body_style), Paragraph(f"{stats['max_latency']:.1f} ms", body_style),
                Paragraph("<b>Overall Loss %:</b>", body_style), Paragraph(f"{stats['packet_loss_pct']:.1f}%", body_style)
            ],
            [
                Paragraph("<b>Monitored Duration:</b>", body_style), Paragraph(format_duration(stats["duration"]), body_style),
                Paragraph("<b>Total Outages:</b>", body_style), Paragraph(str(stats["outages_count"]), body_style)
            ]
        ]
        
        metrics_table = Table(metrics_data, colWidths=[120, 150, 120, 150])
        metrics_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor("#f8f9fa")),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#e9ecef")),
            ('PADDING', (0,0), (-1,-1), 6),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ]))
        story.append(metrics_table)
        story.append(Spacer(1, 15))

        # Latency Graph Section
        story.append(Paragraph("Real-Time Latency History (Last 100 Samples)", heading_style))
        img = Image(temp_img_path, width=540, height=240)
        story.append(img)
        story.append(Spacer(1, 15))

        # Outages Section
        story.append(Paragraph("Outage Log History", heading_style))
        
        if not outage_history:
            story.append(Paragraph("No outages recorded during this monitoring session.", body_style))
        else:
            outage_data = [[
                Paragraph("<b>Outage Start Time</b>", body_bold),
                Paragraph("<b>Outage End Time</b>", body_bold),
                Paragraph("<b>Outage Duration</b>", body_bold)
            ]]
            
            for o in outage_history:
                end_time_str = o.end_time.strftime("%Y-%m-%d %H:%M:%S") if o.end_time else "Ongoing"
                duration_str = format_duration(o.duration_seconds) if o.duration_seconds is not None else "Ongoing"
                outage_data.append([
                    Paragraph(o.start_time.strftime("%Y-%m-%d %H:%M:%S"), body_style),
                    Paragraph(end_time_str, body_style),
                    Paragraph(duration_str, body_style)
                ])
                
            outage_table = Table(outage_data, colWidths=[180, 180, 180])
            outage_table.setStyle(TableStyle([
                ('BACKGROUND', (0,0), (-1,0), colors.HexColor("#ecf0f1")),
                ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor("#bdc3c7")),
                ('PADDING', (0,0), (-1,-1), 5),
                ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor("#f8f9fa")]),
                ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ]))
            
            # Wrap table in KeepTogether to avoid page-break splitting of headers/data if possible
            story.append(KeepTogether(outage_table))

        # Build Document
        doc.build(story)
        logger.info(f"Diagnostics PDF report generated successfully at: {file_path}")
        return file_path
        
    except Exception as e:
        logger.error(f"Failed to generate PDF report: {e}")
        raise e
    finally:
        # Safely delete the temporary file if it was created
        if temp_img_path and os.path.exists(temp_img_path):
            try:
                os.remove(temp_img_path)
            except Exception as e:
                logger.warning(f"Could not remove temporary image file: {e}")
