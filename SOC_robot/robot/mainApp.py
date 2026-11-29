import sys, serial, time
from datetime import datetime, date

# PySide6 obsahuje nástroje na vytváranie grafického rozhrania.
from PySide6.QtWidgets import (
    QApplication,  # Spustenie celej grafickej aplikácie
    QWidget,       # Základné okno aplikácie
    QLabel,        # Textové popisky
    QPushButton,   # Tlačidlá
    QVBoxLayout,   # Ukladanie prvkov pod seba
    QHBoxLayout,   # Ukladanie prvkov vedľa seba
    QFormLayout,   # Rozloženie popisok + vstupné pole
    QSpinBox,      # Zadávanie čísel
    QTimeEdit      # Zadávanie času
)

# Ďalšie nástroje z PySide6:
from PySide6.QtCore import QTime, QSettings, Qt, QTimer
# QTime = práca s časom
# QSettings = ukladanie nastavení aplikácie
# Qt = rôzne systémové nastavenia a zarovnanie prvkov


#esp = serial.Serial("COM3", 115200, timeout=1)#..............................Serial
#esp = serial.Serial("/dev/cu.usbserial-0001", 115200, timeout=1)

# ==========================================
# 2. HLAVNÁ TRIEDA APLIKÁCIE
# ==========================================

# Trieda RobotApp predstavuje celé hlavné okno.
# Dedičnosť QWidget znamená, že naša trieda
# získava vlastnosti klasického grafického okna.

class RobotApp(QWidget):

    def __init__(self):

        # Inicializácia základného okna QWidget.
        super().__init__()

        # Vytvoríme systém na ukladanie nastavení.
        # Vďaka tomu si aplikácia zapamätá hodnoty
        # aj po zatvorení a opätovnom otvorení.
        self.settings = QSettings("RobotProject", "RobotApp")
        self.limit = 0
        self.nextBreak = 0


        # Názov okna, ktorý sa zobrazí v hornej lište.
        self.setWindowTitle("My Robot Companion")

        # Minimálne rozmery okna.
        self.setMinimumSize(600, 520)

        # Počiatočné rozmery okna.
        self.resize(750, 600)

        # Zavoláme funkciu, ktorá vytvorí všetky prvky.
        self.create_ui()

        # Načítame predtým uložené nastavenia.
        self.load_settings()

        # Nastavíme vizuálny štýl aplikácie.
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

        # QSS je podobný CSS, ktoré sa používa pri tvorbe webových stránok.
        # Pomocou neho upravujeme farby, písmo, okraje a vzhľad prvkov.

        #vytvori timer pre upozornenia
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.checkAll)
        self.timer.start(1000)

        self.start_time = time.monotonic()

        self.sendMessage = False
        self.message = None
        


        self.messages = {
            "bedtime": [1, "BED"],
            "limit": [2, "LIMIT"],
            "break": [3, "BREAK"]
        }

    # ==========================================
    # 3. VYTVORENIE GRAFICKÉHO ROZHRANIA
    # ==========================================

    def create_ui(self):

        # Hlavné vertikálne rozloženie.
        # Všetky hlavné prvky budú uložené pod sebou.
        main_layout = QVBoxLayout(self)

        # Okraje okolo obsahu okna:
        # vľavo, hore, vpravo, dole.
        main_layout.setContentsMargins(35, 30, 35, 30)

        # Medzera medzi jednotlivými prvkami.
        main_layout.setSpacing(22)

        # HLAVNÝ NADPIS
        title = QLabel("My Robot Companion")

        # Priradíme mu názov, podľa ktorého ho
        # vieme samostatne upravovať v QSS.
        title.setObjectName("title")

        # Pridáme nadpisy do hlavného rozloženia.
        main_layout.addWidget(title)


        # ======================================
        # 4. NASTAVENIA POUŽÍVATEĽA
        # ======================================

        # QFormLayout vytvára riadky:
        # popisok na jednej strane a vstupné pole na druhej.
        form = QFormLayout()

        form.setVerticalSpacing(22)
        form.setHorizontalSpacing(25)


        # --------------------------------------
        # VEČIERKA
        # --------------------------------------

        # QTimeEdit umožňuje používateľovi vybrať čas.
        self.bedtime = QTimeEdit()

        # Zobrazovanie času vo formáte hodiny:minúty.
        self.bedtime.setDisplayFormat("HH:mm")

        # Predvolená večierka bude o 22:00.
        self.bedtime.setTime(QTime(22, 0))

        # Pridáme popisok a vstupné pole do formulára.
        form.addRow("Bedtime:", self.bedtime)


        # --------------------------------------
        # PRESTÁVKY
        # --------------------------------------

        # QSpinBox umožňuje zadávať číselné hodnoty.
        self.break_interval = QSpinBox()

        # Používateľ môže vybrať interval od 5 do 180 minút.
        self.break_interval.setRange(5, 180)

        # Za číslom sa automaticky zobrazí "min".
        self.break_interval.setSuffix(" min")

        # Predvolený interval bude 20 minút.
        self.break_interval.setValue(20)

        form.addRow("Stretch break every:", self.break_interval)


        # --------------------------------------
        # DENNÝ LIMIT POUŽÍVANIA PC
        # --------------------------------------

        # Vytvoríme samostatné pole pre hodiny.
        self.limit_hours = QSpinBox()

        # Rozsah hodín bude 0 až 24.
        self.limit_hours.setRange(0, 24)

        # Za číslom sa zobrazí h.
        self.limit_hours.setSuffix(" h")

        # Predvolený limit budú 3 hodiny.
        self.limit_hours.setValue(3)


        # Vytvoríme samostatné pole pre minúty.
        self.limit_minutes = QSpinBox()

        # Minúty môžu byť od 0 do 59.
        self.limit_minutes.setRange(0, 59)

        # Za číslom sa zobrazí min.
        self.limit_minutes.setSuffix(" min")

        # Predvolená hodnota je 0 minút.
        self.limit_minutes.setValue(0)


        # Vytvoríme horizontálne rozloženie,
        # aby boli hodiny a minúty vedľa seba.
        limit_layout = QHBoxLayout()

        limit_layout.addWidget(self.limit_hours)
        limit_layout.addWidget(self.limit_minutes)

        # Prázdny priestor na konci, ktorý
        # zarovná vstupné polia doľava.
        limit_layout.addStretch()

        # Celý riadok pridáme do formulára.
        form.addRow("Daily PC limit:", limit_layout)


        # ======================================
        # 5. TLAČIDLO A STAVOVÁ SPRÁVA
        # ======================================

        # Pridáme malú medzeru pred formulárom.
        main_layout.addSpacing(15)

        # Pridáme formulár do hlavného okna.
        main_layout.addLayout(form)

        # Roztiahnuteľná medzera.
        # Vďaka nej bude tlačidlo umiestnené dole.
        main_layout.addStretch()


        # Vytvoríme tlačidlo na uloženie nastavení.
        self.save_button = QPushButton("Save settings")

        # Keď používateľ klikne na tlačidlo,
        # spustí sa funkcia save_settings().
        self.save_button.clicked.connect(self.save_settings)

        # Pridáme tlačidlo do okna.
        main_layout.addWidget(self.save_button)


        # Text, ktorý informuje používateľa
        # o tom, či boli nastavenia uložené.
        self.status = QLabel("Your settings are ready.")

        self.status.setObjectName("status")

        # Text zarovnáme na stred.
        self.status.setAlignment(Qt.AlignmentFlag.AlignCenter)

        main_layout.addWidget(self.status)


    # ==========================================
    # 6. NAČÍTANIE ULOŽENÝCH NASTAVENÍ
    # ==========================================

    def load_settings(self):

        # Načítame uložený čas večierky.
        # Ak ešte nič uložené nie je, použijeme 22:00.
        self.bedtime.setTime(
            QTime.fromString(
                self.settings.value("bedtime", "22:00"),
                "HH:mm"
            )
        )

        # Načítame interval prestávok.
        # int() prevedie uloženú hodnotu na celé číslo.
        self.break_interval.setValue(
            int(self.settings.value("break_interval", 20))
        )

        # Načítame počet hodín denného limitu.
        self.limit_hours.setValue(
            int(self.settings.value("limit_hours", 3))
        )

        # Načítame počet minút denného limitu.
        self.limit_minutes.setValue(
            int(self.settings.value("limit_minutes", 0))
        )

        self.limit = int(self.settings.value("limit", 180))



    # ==========================================
    # 7. ULOŽENIE NASTAVENÍ
    # ==========================================

    def save_settings(self):


        # Uložíme večierku vo formáte HH:mm.
        self.settings.setValue(
            "bedtime",
            self.bedtime.time().toString("HH:mm")
        )

        # Uložíme interval prestávok.
        self.settings.setValue(
            "break_interval",
            self.break_interval.value()
        )

        # Uložíme počet hodín.
        self.settings.setValue(
            "limit_hours",
            self.limit_hours.value()
        )

        # Uložíme počet minút.
        self.settings.setValue(
            "limit_minutes",
            self.limit_minutes.value()
        )
        self.settings.setValue(
            "limit",
            (self.limit_minutes.value() + (self.limit_hours.value()*60))
        )

        # Zmeníme stavovú správu po úspešnom uložení.
        self.status.setText("Settings saved successfully!")

    def checkAll(self):
        self.checkTime()

    def messageCheck(self, name):
        self.sendMessage = True
        if self.message != None:
            if self.message[0] > self.messages[name][0]:
                self.message = self.messages[name]
        else:
            self.message = self.messages[name]
        

    def checkTime(self):
        now = datetime.now()
        bedtime = datetime.combine(date.today(), self.bedtime.time().toPython())
        timeGone = time.monotonic() - self.start_time
        
        if now >= bedtime:
            self.messageCheck("bedtime")
        if timeGone >= self.limit:
            self.messageCheck("limit")
        if timeGone >= self.nextBreak:
            self.messageCheck("break")

        
        if self.message != None:#..............................Serial
             esp.write((self.message[1] + "\n").encode("utf-8"))
        

        


        

        
    







# ==========================================
# 8. SPUSTENIE APLIKÁCIE
# ==========================================

if __name__ == "__main__":

    # Vytvoríme inštanciu grafickej aplikácie.
    app = QApplication(sys.argv)

    # Vytvoríme hlavné okno.
    window = RobotApp()

    # Zobrazíme ho na obrazovke.
    window.show()

    # Spustíme aplikačnú slučku.
    # Tá čaká na kliknutia, zmeny hodnôt a ďalšie udalosti.
    sys.exit(app.exec())
