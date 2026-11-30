
import sys
import serial
import time
from datetime import datetime, date

from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QHBoxLayout,
    QFormLayout,
    QSpinBox,
    QTimeEdit,
    QMessageBox
)

from PySide6.QtCore import QTime, QSettings, Qt, QTimer


esp = serial.Serial("/dev/cu.usbserial-0001", 115200, timeout=1)

class RobotApp(QWidget):

    def __init__(self):

        super().__init__()

        self.settings = QSettings("RobotProject", "RobotApp")

        self.limit = 0

        self.setWindowTitle("My Robot Companion")
        self.setMinimumSize(600, 520)
        self.resize(750, 600)

        self.create_ui()
        self.load_settings()

        self.active_events = set()
        self.confirmed_events = set()

        self.event_dialog = None
        self.message = None

        self.messages = {
            "bedtime": [4, "BED"],
            "limit": [5, "LIMIT"],
            "break": [6, "BREAK"]
        }

        self.start_time = time.monotonic()

        self.nextBreak = (
            self.start_time + self.break_interval.value() * 60
        )

        self.setStyleSheet("""
            QWidget {
                background-color: #171923;
                color: #F1F2F8;
                font-family: Arial;
                font-size: 14px;
            }

            QLabel#title {
                font-size: 28px;
                font-weight: bold;
                color: #FFFFFF;
            }

            QLabel#subtitle {
                color: #A0A4B8;
                font-size: 13px;
            }

            QSpinBox, QTimeEdit {
                background-color: #252A3A;
                border: 1px solid #393F55;
                border-radius: 8px;
                padding: 10px;
                min-width: 100px;
            }

            QPushButton {
                background-color: #8B70F5;
                color: white;
                border: none;
                border-radius: 10px;
                padding: 13px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #A18CFB;
            }

            QLabel#status {
                color: #A8E6CF;
            }
        """)

        self.timer = QTimer(self)
        self.timer.timeout.connect(self.checkAll)
        self.timer.start(1000)

    def create_ui(self):

        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(35, 30, 35, 30)
        main_layout.setSpacing(22)

        title = QLabel("My Robot Companion")
        title.setObjectName("title")
        main_layout.addWidget(title)

        form = QFormLayout()
        form.setVerticalSpacing(22)
        form.setHorizontalSpacing(25)

        # BEDTIME

        self.bedtime = QTimeEdit()
        self.bedtime.setDisplayFormat("HH:mm")
        self.bedtime.setTime(QTime(22, 0))

        form.addRow("Bedtime:", self.bedtime)

        # STRETCH

        self.break_interval = QSpinBox()
        self.break_interval.setRange(1, 180)
        self.break_interval.setSuffix(" min")
        self.break_interval.setValue(20)

        form.addRow("Stretch break every:", self.break_interval)

        # LIMIT

        self.limit_hours = QSpinBox()
        self.limit_hours.setRange(0, 24)
        self.limit_hours.setSuffix(" h")
        self.limit_hours.setValue(3)


        self.limit_minutes = QSpinBox()
        self.limit_minutes.setRange(0, 59)
        self.limit_minutes.setSuffix(" min")
        self.limit_minutes.setValue(0)

        limit_layout = QHBoxLayout()
        limit_layout.addWidget(self.limit_hours)
        limit_layout.addWidget(self.limit_minutes)
        limit_layout.addStretch()

        form.addRow("Daily PC limit:", limit_layout)

        main_layout.addSpacing(15)
        main_layout.addLayout(form)
        main_layout.addStretch()

        # SAVE

        self.save_button = QPushButton("Save settings")
        self.save_button.clicked.connect(self.save_settings)

        main_layout.addWidget(self.save_button)

        # STATUS

        self.status = QLabel("Your settings are ready.")
        self.status.setObjectName("status")
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)

        main_layout.addWidget(self.status)

    def load_settings(self):

        self.bedtime.setTime(
            QTime.fromString(
                self.settings.value("bedtime", "22:00"),
                "HH:mm"
            )
        )

        self.break_interval.setValue(
            int(self.settings.value("break_interval", 20))
        )

        self.limit_hours.setValue(
            int(self.settings.value("limit_hours", 3))
        )

        self.limit_minutes.setValue(
            int(self.settings.value("limit_minutes", 0))
        )

        self.limit = (
            self.limit_hours.value() * 3600
            + self.limit_minutes.value() * 60
        )


    def save_settings(self):

        self.settings.setValue(
            "bedtime",
            self.bedtime.time().toString("HH:mm")
        )

        self.settings.setValue(
            "break_interval",
            self.break_interval.value()
        )

        self.settings.setValue(
            "limit_hours",
            self.limit_hours.value()
        )

        self.settings.setValue(
            "limit_minutes",
            self.limit_minutes.value()
        )

        self.limit = (
            self.limit_hours.value() * 3600
            + self.limit_minutes.value() * 60
        )

        self.nextBreak = (
            time.monotonic() + self.break_interval.value() * 60
        )

        self.status.setText("Settings saved successfully!")

    def confirmEvent(self, name):


        try:
            esp.write(b"NOEVENT\n")
            esp.flush()


        except (serial.SerialException, OSError) as e:
            print("Serial error:", e)

        if name == "break":

            self.active_events.discard("break")
            self.nextBreak = (
                time.monotonic() + self.break_interval.value() * 60
            )

        else:
            self.confirmed_events.add(name)
            self.active_events.discard(name)

        self.status.setText(f"{name.upper()} event confirmed!")


    def showEventDialog(self, name):

        if self.event_dialog is not None:
            return


        dialog = QMessageBox(self)
        self.event_dialog = dialog

        dialog.setWindowTitle("Robot Companion")
        dialog.setText(f"Event detected: {name.upper()}!")
        dialog.setStandardButtons(QMessageBox.StandardButton.Ok)

        dialog.setWindowModality(
            Qt.WindowModality.ApplicationModal
        )

        dialog.buttonClicked.connect(
            lambda button: self.confirmEvent(name)
        )

        dialog.finished.connect(
            lambda result: self.dialogClosed(dialog)
        )

        dialog.show()
        dialog.raise_()
        dialog.activateWindow()


    def dialogClosed(self, dialog):

        if self.event_dialog is dialog:
            self.event_dialog = None
            dialog.deleteLater()


    def checkAll(self):
        self.checkTime()


    def messageCheck(self, name):

        if name in self.confirmed_events:
            return

        if name in self.active_events:
            return

        if self.message is None:
            self.message = self.messages[name]

        elif self.message[0] > self.messages[name][0]:
            self.message = self.messages[name]


    def checkTime(self):

        if self.event_dialog is not None:
            return

        now = datetime.now()

        bedtime = datetime.combine(
            date.today(),
            self.bedtime.time().toPython()
        )

        timeGone = time.monotonic() - self.start_time

        if now >= bedtime:
            self.messageCheck("bedtime")

        if timeGone >= self.limit:
            self.messageCheck("limit")

        if time.monotonic() >= self.nextBreak:
            self.messageCheck("break")

        if self.message is not None:

            event_message = self.message
            self.message = None

            name = None

            for event, data in self.messages.items():
                if data == event_message:
                    name = event
                    break

            if name is not None:

                self.active_events.add(name)
                self.showEventDialog(name)

                try:
                    esp.write(
                        (event_message[1] + "\n").encode("utf-8")
                    )
                    esp.flush()


                except (serial.SerialException, OSError) as e:
                    print("SERIAL ERROR:", e)
                    self.status.setText(f"Serial error: {e}")


if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = RobotApp()
    window.show()

    sys.exit(app.exec())
