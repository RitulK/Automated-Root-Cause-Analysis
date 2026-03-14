"""
PDF report generation module for battery failure analysis.
"""

import os
import io
import json
from datetime import datetime
from typing import Dict, Any, Optional
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from matplotlib.figure import Figure
import seaborn as sns

# Try to import reportlab, fall back to simple PDF generation if not available
try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.platypus import (
        SimpleDocTemplate,
        Table,
        TableStyle,
        Paragraph,
        Spacer,
        PageBreak,
        Image,
        KeepTogether,
    )
    from reportlab.lib import colors
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_JUSTIFY
    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False


class ReportGenerator:
    """Generates comprehensive PDF reports for battery failure analysis."""

    def __init__(self, output_dir: str = "./reports"):
        """
        Initialize the report generator.

        Args:
            output_dir: Directory to save generated reports
        """
        self.output_dir = output_dir
        os.makedirs(output_dir, exist_ok=True)
        
        if not HAS_REPORTLAB:
            print("Warning: reportlab not installed. Using basic PDF generation.")

    def generate_report(
        self,
        battery_id: str,
        battery_summary: Dict[str, Any],
        processed_telemetry: pd.DataFrame,
        anomalies: pd.DataFrame,
        llm_analysis: Optional[Dict[str, Any]] = None,
    ) -> str:
        """
        Generate a comprehensive PDF report.

        Args:
            battery_id: Battery identifier
            battery_summary: Summary dict from EventSummarizer
            processed_telemetry: Processed telemetry DataFrame
            anomalies: Detected anomalies DataFrame
            llm_analysis: Optional analysis from LLM

        Returns:
            Path to generated PDF
        """
        if not HAS_REPORTLAB:
            return self._generate_text_report(
                battery_id,
                battery_summary,
                processed_telemetry,
                anomalies,
                llm_analysis,
            )

        # Generate charts
        charts = self._generate_charts(battery_id, processed_telemetry, anomalies)

        # Create PDF
        pdf_path = os.path.join(
            self.output_dir,
            f"root_cause_report_{battery_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf",
        )

        doc = SimpleDocTemplate(pdf_path, pagesize=letter)
        story = []
        styles = getSampleStyleSheet()

        # Custom styles
        title_style = ParagraphStyle(
            "CustomTitle",
            parent=styles["Heading1"],
            fontSize=24,
            textColor=colors.HexColor("#1f77b4"),
            spaceAfter=30,
            alignment=TA_CENTER,
        )

        heading_style = ParagraphStyle(
            "CustomHeading",
            parent=styles["Heading2"],
            fontSize=14,
            textColor=colors.HexColor("#1f77b4"),
            spaceAfter=12,
            spaceBefore=12,
        )

        # Title
        story.append(Paragraph("Battery Failure Root-Cause Analysis Report", title_style))
        story.append(Spacer(1, 0.2 * inch))

        # Executive Summary
        story.append(Paragraph("Executive Summary", heading_style))
        exec_summary = f"""
        <b>Battery ID:</b> {battery_summary['battery_id']}<br/>
        <b>Manufacturer:</b> {battery_summary['manufacturer']}<br/>
        <b>Chemistry:</b> {battery_summary['chemistry']}<br/>
        <b>Capacity:</b> {battery_summary['capacity_ah']} Ah<br/>
        <b>Severity Level:</b> <font color="{self._severity_color(battery_summary['severity_assessment'])}">{battery_summary['severity_assessment']}</font><br/>
        <b>Affected Cells:</b> {battery_summary['affected_cells']} / {battery_summary['num_cells']} ({battery_summary['affected_cells_percentage']}%)<br/>
        <b>Total Anomalies:</b> {battery_summary['total_anomalies']}<br/>
        <b>Analysis Date:</b> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}<br/>
        """
        story.append(Paragraph(exec_summary, styles["Normal"]))
        story.append(Spacer(1, 0.2 * inch))

        # Detected Events
        story.append(Paragraph("Detected Events", heading_style))
        events_text = "<br/>".join(
            [f"• {event}" for event in battery_summary["events"]]
        )
        story.append(Paragraph(events_text, styles["Normal"]))
        story.append(Spacer(1, 0.2 * inch))

        # Anomaly Breakdown
        story.append(Paragraph("Anomaly Breakdown", heading_style))
        anomaly_data = [["Anomaly Type", "Count"]]
        for anom_type, count in sorted(battery_summary["anomaly_types"].items()):
            anomaly_data.append([anom_type, str(count)])

        anomaly_table = Table(anomaly_data, colWidths=[3 * inch, 1.5 * inch])
        anomaly_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f77b4")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.whitesmoke),
                    ("ALIGN", (0, 0), (-1, -1), "LEFT"),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, 0), 12),
                    ("BOTTOMPADDING", (0, 0), (-1, 0), 12),
                    ("BACKGROUND", (0, 1), (-1, -1), colors.beige),
                    ("GRID", (0, 0), (-1, -1), 1, colors.black),
                ]
            )
        )
        story.append(anomaly_table)
        story.append(Spacer(1, 0.3 * inch))

        # Charts
        if charts:
            story.append(PageBreak())
            story.append(Paragraph("Telemetry Visualizations", heading_style))
            
            for chart_path in charts:
                if os.path.exists(chart_path):
                    try:
                        story.append(Image(chart_path, width=6 * inch, height=3 * inch))
                        story.append(Spacer(1, 0.2 * inch))
                    except Exception as e:
                        print(f"Warning: Could not add chart {chart_path}: {e}")

        # LLM Analysis
        if llm_analysis and llm_analysis.get("success"):
            story.append(PageBreak())
            story.append(Paragraph("AI-Generated Root Cause Analysis", heading_style))
            
            analysis_text = llm_analysis.get("analysis", "")
            
            # Split analysis into paragraphs for better readability
            paragraphs = analysis_text.split("\n\n")
            for para in paragraphs:
                if para.strip():
                    # Clean up the paragraph text
                    clean_para = para.strip().replace("\n", " ")
                    story.append(Paragraph(clean_para, styles["Normal"]))
                    story.append(Spacer(1, 0.1 * inch))

        # Build PDF
        try:
            doc.build(story)
            print(f"Report generated: {pdf_path}")
            return pdf_path
        except Exception as e:
            print(f"Error generating PDF: {e}")
            return ""

    def _generate_charts(
        self,
        battery_id: str,
        processed_telemetry: pd.DataFrame,
        anomalies: pd.DataFrame,
    ) -> list:
        """Generate telemetry charts."""
        charts = []
        
        # Filter data for this battery
        battery_data = processed_telemetry[
            processed_telemetry["battery_id"] == battery_id
        ].sort_values("timestamp")

        if len(battery_data) == 0:
            return charts

        battery_anomalies = anomalies[anomalies["battery_id"] == battery_id]

        # Set style
        sns.set_style("whitegrid")
        plt.rcParams["figure.figsize"] = (12, 6)

        # Voltage vs Time
        fig, ax = plt.subplots(figsize=(10, 5))
        
        for cell_id in battery_data["cell_id"].unique()[:4]:  # Plot max 4 cells
            cell_data = battery_data[battery_data["cell_id"] == cell_id]
            ax.plot(
                cell_data["timestamp"],
                cell_data["voltage"],
                label=f"Cell {cell_id}",
                alpha=0.7,
            )

        # Mark anomalies
        voltage_anomalies = battery_anomalies[
            battery_anomalies["anomaly_type"].str.contains("voltage", case=False)
        ]
        if len(voltage_anomalies) > 0:
            ax.scatter(
                voltage_anomalies["timestamp"],
                voltage_anomalies["value"],
                color="red",
                s=100,
                marker="x",
                label="Anomalies",
                zorder=5,
            )

        ax.set_xlabel("Time")
        ax.set_ylabel("Voltage (V)")
        ax.set_title(f"Battery {battery_id}: Voltage vs Time")
        ax.legend()
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        plt.xticks(rotation=45)
        plt.tight_layout()

        chart_path = os.path.join(
            self.output_dir, f"{battery_id}_voltage_chart.png"
        )
        fig.savefig(chart_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        charts.append(chart_path)

        # Temperature vs Time
        fig, ax = plt.subplots(figsize=(10, 5))
        
        for cell_id in battery_data["cell_id"].unique()[:4]:
            cell_data = battery_data[battery_data["cell_id"] == cell_id]
            ax.plot(
                cell_data["timestamp"],
                cell_data["temperature"],
                label=f"Cell {cell_id}",
                alpha=0.7,
            )

        # Mark anomalies
        temp_anomalies = battery_anomalies[
            battery_anomalies["anomaly_type"].str.contains("temp", case=False)
        ]
        if len(temp_anomalies) > 0:
            ax.scatter(
                temp_anomalies["timestamp"],
                temp_anomalies["value"],
                color="red",
                s=100,
                marker="x",
                label="Anomalies",
                zorder=5,
            )

        ax.set_xlabel("Time")
        ax.set_ylabel("Temperature (°C)")
        ax.set_title(f"Battery {battery_id}: Temperature vs Time")
        ax.legend()
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        plt.xticks(rotation=45)
        plt.tight_layout()

        chart_path = os.path.join(
            self.output_dir, f"{battery_id}_temperature_chart.png"
        )
        fig.savefig(chart_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        charts.append(chart_path)

        # Current vs Time
        fig, ax = plt.subplots(figsize=(10, 5))
        
        # Average current across cells
        avg_current = battery_data.groupby("timestamp")["current"].mean()
        ax.plot(avg_current.index, avg_current.values, label="Average Current", alpha=0.7)

        # Mark anomalies
        current_anomalies = battery_anomalies[
            battery_anomalies["anomaly_type"].str.contains("current", case=False)
        ]
        if len(current_anomalies) > 0:
            ax.scatter(
                current_anomalies["timestamp"],
                current_anomalies["value"],
                color="red",
                s=100,
                marker="x",
                label="Anomalies",
                zorder=5,
            )

        ax.set_xlabel("Time")
        ax.set_ylabel("Current (A)")
        ax.set_title(f"Battery {battery_id}: Current vs Time")
        ax.axhline(y=0, color="k", linestyle="--", alpha=0.3)
        ax.legend()
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%H:%M"))
        plt.xticks(rotation=45)
        plt.tight_layout()

        chart_path = os.path.join(
            self.output_dir, f"{battery_id}_current_chart.png"
        )
        fig.savefig(chart_path, dpi=150, bbox_inches="tight")
        plt.close(fig)
        charts.append(chart_path)

        return charts

    def _generate_text_report(
        self,
        battery_id: str,
        battery_summary: Dict[str, Any],
        processed_telemetry: pd.DataFrame,
        anomalies: pd.DataFrame,
        llm_analysis: Optional[Dict[str, Any]],
    ) -> str:
        """Generate text-based report when reportlab is not available."""
        report_path = os.path.join(
            self.output_dir,
            f"root_cause_report_{battery_id}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
        )

        with open(report_path, "w") as f:
            f.write("=" * 80 + "\n")
            f.write("BATTERY FAILURE ROOT-CAUSE ANALYSIS REPORT\n")
            f.write("=" * 80 + "\n\n")

            f.write("EXECUTIVE SUMMARY\n")
            f.write("-" * 80 + "\n")
            f.write(f"Battery ID: {battery_summary['battery_id']}\n")
            f.write(f"Manufacturer: {battery_summary['manufacturer']}\n")
            f.write(f"Chemistry: {battery_summary['chemistry']}\n")
            f.write(f"Capacity: {battery_summary['capacity_ah']} Ah\n")
            f.write(f"Severity Level: {battery_summary['severity_assessment']}\n")
            f.write(f"Affected Cells: {battery_summary['affected_cells']} / {battery_summary['num_cells']} ({battery_summary['affected_cells_percentage']}%)\n")
            f.write(f"Total Anomalies: {battery_summary['total_anomalies']}\n")
            f.write(f"Analysis Date: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")

            f.write("DETECTED EVENTS\n")
            f.write("-" * 80 + "\n")
            for event in battery_summary["events"]:
                f.write(f"• {event}\n")
            f.write("\n")

            f.write("ANOMALY BREAKDOWN\n")
            f.write("-" * 80 + "\n")
            for anom_type, count in sorted(battery_summary["anomaly_types"].items()):
                f.write(f"{anom_type}: {count}\n")
            f.write("\n")

            if llm_analysis and llm_analysis.get("success"):
                f.write("ROOT CAUSE ANALYSIS (AI-Generated)\n")
                f.write("-" * 80 + "\n")
                f.write(llm_analysis.get("analysis", "No analysis available") + "\n\n")

        print(f"Text report generated: {report_path}")
        return report_path

    def _severity_color(self, severity: str) -> str:
        """Get color code for severity level."""
        if severity == "RED":
            return "#d62728"
        elif severity == "YELLOW":
            return "#ff7f0e"
        else:
            return "#2ca02c"


if __name__ == "__main__":
    print("Report generator module loaded")
