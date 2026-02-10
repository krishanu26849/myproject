import sys
import os
import json
import requests

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QMessageBox, QTableWidget,
    QTableWidgetItem, QHeaderView
)
from PyQt5.QtCore import Qt

from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure


# ---------------- CONFIG ----------------
BASE_URL = "http://127.0.0.1:8001"          # Django server
TOKEN = os.getenv("API_TOKEN", "PASTE_TOKEN_HERE")            # e.g. d442b7...
# Endpoints (project urls prefix "api/")
UPLOAD_URL = f"{BASE_URL}/api/upload/"
EQUIP_URL  = f"{BASE_URL}/api/equipments/"
SUMMARY_URL= f"{BASE_URL}/api/summary/"


def auth_headers():
    return {"Authorization": f"Token {TOKEN}"}


class MplCanvas(FigureCanvas):
    def __init__(self, width=5, height=3, dpi=100):
        self.fig = Figure(figsize=(width, height), dpi=dpi)
        self.ax = self.fig.add_subplot(111)
        super().__init__(self.fig)


class DesktopApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Chemical Equipment Visualizer (Desktop)")
        self.setMinimumSize(1100, 700)

        self.file_path = None

        # ---- UI ----
        root = QWidget()
        self.setCentralWidget(root)
        main = QVBoxLayout(root)

        # Top info + buttons
        top = QHBoxLayout()
        self.meta_label = QLabel("No dataset loaded yet.")
        self.meta_label.setStyleSheet("font-size: 14px;")
        top.addWidget(self.meta_label, 1)

        self.btn_choose = QPushButton("Choose CSV")
        self.btn_upload = QPushButton("Upload CSV")
        self.btn_refresh = QPushButton("Refresh")
        top.addWidget(self.btn_choose)
        top.addWidget(self.btn_upload)
        top.addWidget(self.btn_refresh)
        main.addLayout(top)

        self.file_label = QLabel("No file selected.")
        self.file_label.setStyleSheet("color: #555;")
        main.addWidget(self.file_label)

        # Charts row
        charts_row = QHBoxLayout()
        self.bar_canvas = MplCanvas(width=5, height=3)
        self.pie_canvas = MplCanvas(width=5, height=3)
        charts_row.addWidget(self.bar_canvas, 1)
        charts_row.addWidget(self.pie_canvas, 1)
        main.addLayout(charts_row)

        # Table
        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(["ID", "Name", "Type", "Flowrate", "Pressure", "Temperature"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        main.addWidget(self.table, 1)

        # Events
        self.btn_choose.clicked.connect(self.choose_file)
        self.btn_upload.clicked.connect(self.upload_file)
        self.btn_refresh.clicked.connect(self.refresh_all)

        # Initial load
        self.refresh_all()

    # ---------- Helpers ----------
    def show_error(self, title, msg):
        QMessageBox.critical(self, title, msg)

    def show_info(self, title, msg):
        QMessageBox.information(self, title, msg)

    # ---------- Actions ----------
    def choose_file(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select CSV File", "", "CSV Files (*.csv)")
        if path:
            self.file_path = path
            self.file_label.setText(f"Selected: {path}")
        else:
            self.file_path = None
            self.file_label.setText("No file selected.")

    def upload_file(self):
        if not self.file_path or not os.path.exists(self.file_path):
            self.show_error("Upload Error", "Please choose a valid CSV file first.")
            return

        try:
            with open(self.file_path, "rb") as f:
                files = {"file": (os.path.basename(self.file_path), f, "text/csv")}
                r = requests.post(UPLOAD_URL, headers=auth_headers(), files=files, timeout=30)

            if r.status_code not in (200, 201):
                # Show server response (might be HTML/JSON)
                self.show_error("Upload Failed", f"HTTP {r.status_code}\n\n{r.text[:800]}")
                return

            data = r.json()
            self.show_info("Upload Success", f"Uploaded. dataset_id={data.get('dataset_id')}")
            self.refresh_all()

        except Exception as e:
            self.show_error("Upload Error", str(e))

    def refresh_all(self):
        # Equipments
        try:
            r = requests.get(EQUIP_URL, headers=auth_headers(), timeout=30)
            if r.status_code != 200:
                self.meta_label.setText("No dataset loaded yet.")
                self.table.setRowCount(0)
                # Still try summary
            else:
                data = r.json()
                dsid = data.get("dataset_id")
                fn = data.get("filename")
                ts = data.get("uploaded_at")
                self.meta_label.setText(f"Dataset: {dsid} | File: {fn} | Uploaded: {ts}")
                equips = data.get("equipments", [])
                self.populate_table(equips)

        except Exception as e:
            self.show_error("Network Error", f"Failed to load equipments.\n\n{e}")
            return

        # Summary
        try:
            r = requests.get(SUMMARY_URL, headers=auth_headers(), timeout=30)
            if r.status_code != 200:
                self.draw_empty_charts()
                return
            s = r.json()
            self.draw_charts(s)

        except Exception as e:
            self.show_error("Network Error", f"Failed to load summary.\n\n{e}")

    # ---------- UI fill ----------
    def populate_table(self, equips):
        self.table.setRowCount(len(equips))
        for row, e in enumerate(equips):
            self.table.setItem(row, 0, QTableWidgetItem(str(e.get("id", ""))))
            self.table.setItem(row, 1, QTableWidgetItem(str(e.get("name", ""))))
            self.table.setItem(row, 2, QTableWidgetItem(str(e.get("type", ""))))
            self.table.setItem(row, 3, QTableWidgetItem(str(e.get("flowrate", ""))))
            self.table.setItem(row, 4, QTableWidgetItem(str(e.get("pressure", ""))))
            self.table.setItem(row, 5, QTableWidgetItem(str(e.get("temperature", ""))))

        # Align numeric columns
        for row in range(len(equips)):
            for col in (0, 3, 4, 5):
                item = self.table.item(row, col)
                if item:
                    item.setTextAlignment(Qt.AlignCenter)

    def draw_empty_charts(self):
        self.bar_canvas.ax.clear()
        self.pie_canvas.ax.clear()
        self.bar_canvas.ax.set_title("Averages")
        self.pie_canvas.ax.set_title("Type Distribution")
        self.bar_canvas.draw()
        self.pie_canvas.draw()

    def draw_charts(self, summary):
        # Bar chart: averages
        avgs = summary.get("averages", {}) or {}
        flow = avgs.get("flowrate") or 0
        pres = avgs.get("pressure") or 0
        temp = avgs.get("temperature") or 0

        self.bar_canvas.ax.clear()
        self.bar_canvas.ax.set_title("Averages")
        labels = ["Flowrate", "Pressure", "Temperature"]
        values = [flow, pres, temp]
        self.bar_canvas.ax.bar(labels, values)
        self.bar_canvas.draw()

        # Pie chart: type distribution
        dist = summary.get("type_distribution", []) or []
        types = [d.get("type") for d in dist]
        counts = [d.get("count") for d in dist]

        self.pie_canvas.ax.clear()
        self.pie_canvas.ax.set_title("Type Distribution")
        if types and counts and sum(counts) > 0:
            self.pie_canvas.ax.pie(counts, labels=types, autopct="%1.0f%%")
        else:
            self.pie_canvas.ax.text(0.5, 0.5, "No data", ha="center", va="center")
        self.pie_canvas.draw()


def main():
    if TOKEN == "PASTE_YOUR_TOKEN_HERE":
        print("ERROR: Please set TOKEN in desktop_app.py before running.")
        sys.exit(1)

    app = QApplication(sys.argv)
    w = DesktopApp()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
