"""
Smart Travel Planner - Main PyQt5 application
Run: python planner.py
"""

import sys
import os
import csv
from datetime import timedelta
from PyQt5 import QtWidgets, QtCore, QtGui

# local modules
import db as dbmod
import recommender
import map_view
import export_pdf
from ui_style import QSS

# Try to import QWebEngineView (map embedding)
try:
    from PyQt5.QtWebEngineWidgets import QWebEngineView
    from PyQt5.QtCore import QUrl
    WEB_ENGINE_AVAILABLE = True
except Exception:
    QWebEngineView = None
    QUrl = None
    WEB_ENGINE_AVAILABLE = False

# --- helpers ---
def make_label(text, bold=False, large=False):
    lbl = QtWidgets.QLabel(text)
    if bold:
        f = lbl.font()
        f.setBold(True)
        lbl.setFont(f)
    if large:
        f = lbl.font()
        f.setPointSize(f.pointSize() + 2)
        lbl.setFont(f)
    return lbl

def row_to_dict(row):
    """Convert sqlite3.Row or dict-like to plain dict"""
    if isinstance(row, dict):
        return row
    try:
        return dict(row)
    except Exception:
        # fallback: iterate keys
        return {k: row[k] for k in row.keys()}

# --- PackageCard widget ---
class PackageCard(QtWidgets.QFrame):
    def __init__(self, pkg_row, parent=None):
        super().__init__(parent)
        self.pkg = row_to_dict(pkg_row)

        self.setProperty("class", "card")
        self.setFrameShape(QtWidgets.QFrame.StyledPanel)

        layout = QtWidgets.QVBoxLayout(self)
        title = QtWidgets.QLabel(f"{self.pkg.get('title','Untitled')} — {self.pkg.get('price_text','-')}")
        title.setStyleSheet("font-weight:600;")
        layout.addWidget(title)

        highlights = (self.pkg.get("highlights") or "").split(";")
        htxt = ", ".join([h for h in highlights if h.strip()]) if highlights else "—"
        layout.addWidget(QtWidgets.QLabel(f"<i>Highlights:</i> {htxt}"))

        it_days = (self.pkg.get("itinerary") or "").split(";")
        preview = " | ".join(it_days[:2]) + (" ..." if len(it_days) > 2 else "")
        layout.addWidget(QtWidgets.QLabel(f"<i>Itinerary:</i> {preview}"))

        row = QtWidgets.QHBoxLayout()
        self.view_btn = QtWidgets.QPushButton("View")
        self.add_btn = QtWidgets.QPushButton("Add to Trip")
        row.addWidget(self.view_btn)
        row.addWidget(self.add_btn)
        layout.addLayout(row)

# --- Main App ---
class TravelPlannerApp(QtWidgets.QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Smart Travel Planner")
        self.setMinimumSize(1100, 700)

        root = QtWidgets.QWidget()
        self.setCentralWidget(root)
        self.layout = QtWidgets.QHBoxLayout(root)

        self.left_frame = QtWidgets.QFrame()
        self.left_frame.setProperty("class", "card")
        self.left_layout = QtWidgets.QVBoxLayout(self.left_frame)
        self.layout.addWidget(self.left_frame, 3)

        self.mid_frame = QtWidgets.QFrame()
        self.mid_frame.setProperty("class", "card")
        self.mid_layout = QtWidgets.QVBoxLayout(self.mid_frame)
        self.layout.addWidget(self.mid_frame, 5)

        self.right_frame = QtWidgets.QFrame()
        self.right_frame.setProperty("class", "card")
        self.right_layout = QtWidgets.QVBoxLayout(self.right_frame)
        self.layout.addWidget(self.right_frame, 4)

        self._build_left()
        self._build_mid()
        self._build_right()

        self.setStyleSheet(QSS)

        # ensure DB/tables exist and sample data present
        dbmod.create_tables()
        dbmod.seed_sample_data()

        self.current_trip_id = None
        self._selected_destination = None

        self.load_trips()
        self.do_search()

    # ---------------- Left Pane ----------------
    def _build_left(self):
        header = make_label("Discover Destinations", bold=True, large=True)
        header.setObjectName("header")
        self.left_layout.addWidget(header)

        self.search_input = QtWidgets.QLineEdit()
        self.search_input.setPlaceholderText("Search destinations or vibes...")
        self.left_layout.addWidget(self.search_input)

        row = QtWidgets.QHBoxLayout()
        self.search_btn = QtWidgets.QPushButton("Search")
        self.search_btn.clicked.connect(self.do_search)
        row.addWidget(self.search_btn)
        self.quick_btn = QtWidgets.QPushButton("Quick Recommend")
        self.quick_btn.clicked.connect(self.quick_recommend)
        row.addWidget(self.quick_btn)
        self.left_layout.addLayout(row)

        self.dest_list = QtWidgets.QListWidget()
        self.dest_list.itemClicked.connect(self.on_dest_selected)
        self.left_layout.addWidget(self.dest_list)
        self.left_status = QtWidgets.QLabel("")
        self.left_status.setProperty("class", "small")
        self.left_layout.addWidget(self.left_status)

    # ---------------- Mid Pane ----------------
    def _build_mid(self):
        header = make_label("Details & Packages", bold=True, large=True)
        header.setObjectName("header")
        self.mid_layout.addWidget(header)

        self.detail_title = QtWidgets.QLabel("Select a destination")
        self.detail_title.setStyleSheet("font-weight:600; font-size:16px;")
        self.mid_layout.addWidget(self.detail_title)

        self.detail_text = QtWidgets.QTextEdit()
        self.detail_text.setReadOnly(True)
        self.detail_text.setFixedHeight(120)
        self.mid_layout.addWidget(self.detail_text)

        self.mid_layout.addWidget(make_label("Attractions", bold=True))
        self.attraction_list = QtWidgets.QListWidget()
        self.mid_layout.addWidget(self.attraction_list, 2)

        btnrow = QtWidgets.QHBoxLayout()
        self.add_dest_btn = QtWidgets.QPushButton("Add Destination to Trip")
        self.add_dest_btn.clicked.connect(self.add_selected_destination_to_trip)
        btnrow.addWidget(self.add_dest_btn)
        self.open_map_btn = QtWidgets.QPushButton("Open Map")
        self.open_map_btn.clicked.connect(self.open_map_for_selected)
        btnrow.addWidget(self.open_map_btn)
        self.mid_layout.addLayout(btnrow)

        self.map_container = QtWidgets.QFrame()
        self.map_layout = QtWidgets.QVBoxLayout(self.map_container)
        self.mid_layout.addWidget(self.map_container, 2)

        self.mid_layout.addWidget(make_label("4N / 5D Packages", bold=True))
        self.packages_scroll = QtWidgets.QScrollArea()
        self.packages_scroll.setWidgetResizable(True)
        self.packages_holder = QtWidgets.QWidget()
        self.packages_layout = QtWidgets.QVBoxLayout(self.packages_holder)
        self.packages_layout.setAlignment(QtCore.Qt.AlignTop)
        self.packages_scroll.setWidget(self.packages_holder)
        self.mid_layout.addWidget(self.packages_scroll, 3)

    # ---------------- Right Pane ----------------
    def _build_right(self):
        header = make_label("Trip Builder", bold=True, large=True)
        header.setObjectName("header")
        self.right_layout.addWidget(header)

        form = QtWidgets.QFormLayout()
        self.trip_name_input = QtWidgets.QLineEdit()
        form.addRow("Trip name:", self.trip_name_input)

        self.start_date = QtWidgets.QDateEdit(QtCore.QDate.currentDate())
        self.start_date.setCalendarPopup(True)
        form.addRow("Start date:", self.start_date)

        self.end_date = QtWidgets.QDateEdit(QtCore.QDate.currentDate().addDays(3))
        self.end_date.setCalendarPopup(True)
        form.addRow("End date:", self.end_date)

        self.notes_input = QtWidgets.QTextEdit()
        self.notes_input.setFixedHeight(80)
        form.addRow("Notes:", self.notes_input)
        self.right_layout.addLayout(form)

        create_btn = QtWidgets.QPushButton("Create Trip")
        create_btn.clicked.connect(self.create_trip_action)
        self.right_layout.addWidget(create_btn)

        self.trip_list = QtWidgets.QListWidget()
        self.trip_list.itemClicked.connect(self.on_trip_selected)
        self.right_layout.addWidget(make_label("Saved Trips", bold=True))
        self.right_layout.addWidget(self.trip_list, 3)

        export_row = QtWidgets.QHBoxLayout()
        self.export_csv_btn = QtWidgets.QPushButton("Export CSV")
        self.export_csv_btn.clicked.connect(self.export_current_trip_csv)
        export_row.addWidget(self.export_csv_btn)
        self.export_pdf_btn = QtWidgets.QPushButton("Export PDF")
        self.export_pdf_btn.clicked.connect(self.export_current_trip_pdf)
        export_row.addWidget(self.export_pdf_btn)
        self.right_layout.addLayout(export_row)

        self.right_layout.addSpacing(8)
        self.right_layout.addWidget(make_label("Recommendations", bold=True))
        vib_row = QtWidgets.QHBoxLayout()
        self.vibe_input = QtWidgets.QLineEdit()
        self.vibe_input.setPlaceholderText("vibes e.g., beach,relax")
        vib_row.addWidget(self.vibe_input)
        self.budget_cb = QtWidgets.QComboBox()
        self.budget_cb.addItems(["Any", "Low (1-2)", "Medium (3)", "High (4-5)"])
        vib_row.addWidget(self.budget_cb)
        self.right_layout.addLayout(vib_row)

        rec_btn = QtWidgets.QPushButton("Get Recommendations")
        rec_btn.clicked.connect(self.apply_recommendation)
        self.right_layout.addWidget(rec_btn)

        self.recs_list = QtWidgets.QListWidget()
        self.recs_list.itemClicked.connect(self.on_reco_clicked)
        self.right_layout.addWidget(self.recs_list, 3)

        self.right_status = QtWidgets.QLabel("")
        self.right_status.setProperty("class", "small")
        self.right_layout.addWidget(self.right_status)

    # ---------------- Core Logic ----------------
    def do_search(self):
        q = self.search_input.text().strip()
        tags, q_filter = None, None
        if "," in q and not q.isdigit():
            tags = [t.strip().lower() for t in q.split(",") if t.strip()]
        elif q:
            q_filter = q

        max_cost = None
        budget_text = self.budget_cb.currentText() if hasattr(self, "budget_cb") else "Any"
        if "Low" in budget_text:
            max_cost = 2
        elif "Medium" in budget_text:
            max_cost = 3
        elif "High" in budget_text:
            max_cost = 5

        rows = [row_to_dict(r) for r in dbmod.search_destinations(query=q_filter, tags=tags, max_cost=max_cost)]
        self.dest_list.clear()
        for r in rows:
            it = QtWidgets.QListWidgetItem(f"{r['name']} — {r['country']} (cost:{r['avg_cost_level']})")
            it.setData(QtCore.Qt.UserRole, r["id"])
            self.dest_list.addItem(it)
        self.left_status.setText(f"Found {len(rows)} destinations.")

    def on_dest_selected(self, item):
        dest_id = item.data(QtCore.Qt.UserRole)
        conn = dbmod.get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM destinations WHERE id=?", (dest_id,))
        r = cur.fetchone()
        conn.close()
        if not r:
            return
        rd = row_to_dict(r)
        self._selected_destination = rd.get("name")

        detail_txt = (
            f"Region: {rd.get('region','-')}\n"
            f"Tags: {rd.get('vibe_tags','-')}\n"
            f"Avg. Cost Level: {rd.get('avg_cost_level','-')}/5\n"
            f"Est. Daily Price: ${rd.get('avg_price_per_day','-')} per person\n\n"
            f"{rd.get('description','')}"
        )
        self.detail_title.setText(f"{rd.get('name','-')} — {rd.get('country','-')}")
        self.detail_text.setPlainText(detail_txt)

        self.attraction_list.clear()
        for a in dbmod.get_attractions_for_destination(dest_id):
            a = row_to_dict(a)
            it = QtWidgets.QListWidgetItem(f"{a.get('name')} ({a.get('type')}, ~{a.get('duration_minutes')}m) best: {a.get('best_time')}")
            it.setData(QtCore.Qt.UserRole, a.get("id"))
            self.attraction_list.addItem(it)

        self.load_packages_for_destination(dest_id)

    def load_packages_for_destination(self, dest_id):
        for i in reversed(range(self.packages_layout.count())):
            w = self.packages_layout.itemAt(i).widget()
            if w:
                w.setParent(None)

        pkgs = dbmod.get_packages_for_destination(dest_id)
        if not pkgs:
            self.packages_layout.addWidget(QtWidgets.QLabel("No packages available."))
            return

        for p in pkgs:
            p = row_to_dict(p)
            card = PackageCard(p)
            # use default lambda arg to capture current p
            card.view_btn.clicked.connect(lambda _, prow=p: self.show_package_details(prow))
            card.add_btn.clicked.connect(lambda _, prow=p: self.add_package_to_trip(prow))
            self.packages_layout.addWidget(card)

    def show_package_details(self, pkg):
        pkg = row_to_dict(pkg)
        dlg = QtWidgets.QDialog(self)
        dlg.setWindowTitle(pkg.get("title","Package"))
        dlg.setMinimumSize(500, 400)
        v = QtWidgets.QVBoxLayout(dlg)
        v.addWidget(QtWidgets.QLabel(f"<b>{pkg.get('title','')}</b>"))
        v.addWidget(QtWidgets.QLabel(f"Price: {pkg.get('price_text','-')}"))
        v.addWidget(QtWidgets.QLabel(f"Source: {pkg.get('source','-')}"))
        v.addWidget(QtWidgets.QLabel("<b>Highlights:</b>"))
        v.addWidget(QtWidgets.QLabel(pkg.get("highlights","")))
        v.addWidget(QtWidgets.QLabel("<b>Day-by-day Itinerary:</b>"))
        itw = QtWidgets.QListWidget()
        for day in (pkg.get("itinerary") or "").split(";"):
            if day.strip():
                itw.addItem(day)
        v.addWidget(itw, 1)
        row = QtWidgets.QHBoxLayout()
        add_btn = QtWidgets.QPushButton("Add Entire Package to Trip")
        add_btn.clicked.connect(lambda: (self.add_package_to_trip(pkg), dlg.accept()))
        row.addWidget(add_btn)
        close_btn = QtWidgets.QPushButton("Close")
        close_btn.clicked.connect(dlg.reject)
        row.addWidget(close_btn)
        v.addLayout(row)
        dlg.exec_()

    # ---------------- Trip Management ----------------
    def create_trip_action(self):
        name = self.trip_name_input.text().strip()
        if not name:
            QtWidgets.QMessageBox.warning(self, "Error", "Enter a trip name.")
            return
        sd = self.start_date.date().toString("yyyy-MM-dd")
        ed = self.end_date.date().toString("yyyy-MM-dd")
        tid = dbmod.create_trip(name, sd, ed, self.notes_input.toPlainText())
        self.current_trip_id = tid
        self.load_trips()
        self.right_status.setText(f"Trip '{name}' created.")

    def load_trips(self):
        conn = dbmod.get_conn()
        cur = conn.cursor()
        cur.execute("SELECT * FROM trips ORDER BY id DESC")
        rows = cur.fetchall()
        conn.close()
        self.trip_list.clear()
        for r in rows:
            r = row_to_dict(r)
            it = QtWidgets.QListWidgetItem(f"{r.get('id')}: {r.get('name')} ({r.get('start_date')} → {r.get('end_date')})")
            it.setData(QtCore.Qt.UserRole, r.get("id"))
            self.trip_list.addItem(it)

    def on_trip_selected(self, item):
        self.current_trip_id = item.data(QtCore.Qt.UserRole)
        trip, items = dbmod.get_trip(self.current_trip_id)
        trip = row_to_dict(trip) if trip else None
        items = [row_to_dict(i) for i in items] if items else []
        self.right_status.setText(f"Selected trip '{trip.get('name')}' with {len(items)} items." if trip else "")

    def add_selected_destination_to_trip(self):
        if not self._selected_destination:
            QtWidgets.QMessageBox.warning(self, "Error", "Select a destination first.")
            return
        if self.current_trip_id is None:
            QtWidgets.QMessageBox.warning(self, "Error", "Create a trip first.")
            return
        dest = dbmod.get_destination_by_name(self._selected_destination)
        if not dest:
            QtWidgets.QMessageBox.warning(self, "Error", "Destination not found.")
            return
        dest = row_to_dict(dest)
        dest_id = dest.get("id")
        sd = self.start_date.date().toPyDate()
        ed = self.end_date.date().toPyDate()
        days = max(1, (ed - sd).days + 1)
        atts = [row_to_dict(a) for a in dbmod.get_attractions_for_destination(dest_id)]
        day_idx, seq = 0, 1
        for a in atts:
            target_date = (sd + timedelta(days=day_idx)).isoformat()
            dbmod.add_trip_item(self.current_trip_id, dest_id, target_date, f"Visit {a.get('name')}", seq)
            seq += 1
            day_idx = (day_idx + 1) % days
        self.right_status.setText(f"Added {len(atts)} activities for {dest.get('name')} to trip.")

    def add_package_to_trip(self, pkg):
        pkg = row_to_dict(pkg)
        if self.current_trip_id is None:
            name = self.trip_name_input.text().strip() or f"{pkg.get('title')} Trip"
            tid = dbmod.create_trip(name, self.start_date.date().toString("yyyy-MM-dd"),
                                    self.end_date.date().toString("yyyy-MM-dd"), self.notes_input.toPlainText())
            self.current_trip_id = tid
            self.load_trips()

        dest_id = pkg.get("destination_id")
        it_days = (pkg.get("itinerary") or "").split(";")
        sd = self.start_date.date().toPyDate()
        seq = 1
        for i, day_text in enumerate(it_days):
            if not day_text.strip():
                continue
            target_date = (sd + timedelta(days=i)).isoformat()
            dbmod.add_trip_item(self.current_trip_id, dest_id, target_date, day_text.strip(), seq)
            seq += 1
        self.right_status.setText(f"Added package '{pkg.get('title')}' to trip.")
        QtWidgets.QMessageBox.information(self, "Package added", f"Package '{pkg.get('title')}' added to trip.")

    def export_current_trip_csv(self):
        if self.current_trip_id is None:
            QtWidgets.QMessageBox.warning(self, "No trip", "Select or create a trip first.")
            return
        trip, items = dbmod.get_trip(self.current_trip_id)
        if not trip:
            QtWidgets.QMessageBox.warning(self, "No trip", "Could not find the selected trip.")
            return
        trip = row_to_dict(trip)
        items = [row_to_dict(i) for i in items]
        fname, _ = QtWidgets.QFileDialog.getSaveFileName(self, "Save trip as CSV", f"{trip.get('name')}.csv", "CSV Files (*.csv)")
        if not fname:
            return
        with open(fname, "w", newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["date", "destination", "activity"])
            for it in items:
                writer.writerow([it.get("date"), it.get("destination_name"), it.get("activity_text")])
        QtWidgets.QMessageBox.information(self, "Exported", f"Trip exported to {fname}")

    def export_current_trip_pdf(self):
        if self.current_trip_id is None:
            QtWidgets.QMessageBox.warning(self, "No trip", "Select or create a trip first.")
            return
        try:
            path = export_pdf.generate_itinerary_pdf(self.current_trip_id)
            QtWidgets.QMessageBox.information(self, "PDF created", f"PDF created at:\n{path}")
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Error", f"Could not create PDF: {e}")

    def open_map_for_selected(self):
        if not self._selected_destination:
            QtWidgets.QMessageBox.warning(self, "Select destination", "Select a destination first.")
            return
        try:
            html = map_view.generate_destination_map(self._selected_destination)
            # clear existing map widgets
            for i in reversed(range(self.map_layout.count())):
                w = self.map_layout.itemAt(i).widget()
                if w:
                    w.setParent(None)
            if WEB_ENGINE_AVAILABLE:
                view = QWebEngineView()
                view.load(QUrl.fromLocalFile(os.path.abspath(html)))
                self.map_layout.addWidget(view)
            else:
                map_view.open_map_in_browser(html)
                QtWidgets.QMessageBox.information(self, "Map opened", "Map opened in your browser.")
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Map error", str(e))

    # ---------------- Recommendations ----------------
    def apply_recommendation(self):
        vibe_text = self.vibe_input.text().strip()
        if not vibe_text:
            QtWidgets.QMessageBox.warning(self, "Input required", "Enter some vibe keywords (e.g., beach,relax)")
            return
        try:
            recs = recommender.recommend_destinations(vibe_text, top_n=8)
            self.recs_list.clear()
            for name, country, score, desc in recs:
                it = QtWidgets.QListWidgetItem(f"{name} — {country} (score {score:.2f})")
                it.setData(QtCore.Qt.UserRole, name)
                self.recs_list.addItem(it)
            self.right_status.setText(f"Found {len(recs)} recommendations.")
        except Exception as e:
            QtWidgets.QMessageBox.warning(self, "Recommend error", str(e))

    def quick_recommend(self):
        rows = dbmod.search_destinations(query=None)
        filtered = [r for r in rows if "beach" in (r["vibe_tags"] or "").lower() or "nature" in (r["vibe_tags"] or "").lower()]
        self.dest_list.clear()
        for r in filtered[:8]:
            it = QtWidgets.QListWidgetItem(f"{r['name']} — {r['country']} (cost:{r['avg_cost_level']})")
            it.setData(QtCore.Qt.UserRole, r["id"])
            self.dest_list.addItem(it)
        self.left_status.setText(f"Quick recommendations shown: {len(filtered[:8])}")

    def on_reco_clicked(self, item):
        name = item.data(QtCore.Qt.UserRole)
        self.search_input.setText(name)
        self.do_search()
        for i in range(self.dest_list.count()):
            it = self.dest_list.item(i)
            if name in it.text():
                self.dest_list.setCurrentItem(it)
                self.on_dest_selected(it)
                break

def main():
    app = QtWidgets.QApplication(sys.argv)
    app.setStyleSheet(QSS)
    win = TravelPlannerApp()
    win.show()
    sys.exit(app.exec_())

if __name__ == "__main__":
    main()
