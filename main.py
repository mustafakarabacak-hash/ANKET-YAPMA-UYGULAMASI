import sys
import os  # Geçici resim dosyasını silmek için
from PyQt5.QtWidgets import (QApplication, QWidget, QVBoxLayout, QHBoxLayout, 
                             QLineEdit, QPushButton, QLabel, QMessageBox, 
                             QComboBox, QListWidget, QFrame, QDialog, QFileDialog)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from pymongo import MongoClient
from collections import Counter

# Grafik Kütüphaneleri
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.pyplot as plt

# --- PDF KÜTÜPHANELERİ ---
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

# --- MongoDB Bağlantısı ---
try:
    client = MongoClient("mongodb://localhost:27017/")  ## mongoDB ile python arasında köprü kurar
    db = client["OzelAnketSistemi"]   ##veritabanını açar ilk cevap girildiğinde veritabanı yoksa ona bir tane veritabanı oluşturur
    col_kullanicilar = db["Kullanicilar"]   ##kullanıcı bilgileri buradda tutulur COL soruları ve kullanıcı adlarını tutar
    col_sorular = db["Sorular"]             ##kullanıcı bilgileri buradda tutulur COL soruları ve kullanıcı adlarını tutar
except Exception as e:
    print(f"Veritabanı Bağlantı Hatası: {e}")     ##sistemde hata çıkarsa onu test etmek için kullanılınan sistemdir    

# ==========================================
# 1. GRAFİK PENCERESİ
# ==========================================
class GrafikPenceresi(QDialog):   ##grafik penceresi adında bir sınıf oluşturalım ama PQT5 te hazır olan kodu miras alalım yani o da QDiolog oluyor ###QWidget ana penceredir bizim kullandığımız ise kullanıcıyla etkileşime giren küçük penceredir
    def __init__(self, soru, cevaplar, parent=None):    ## açılan pencere bağımlı oluyor ama herhangi bir bağlamda bulunmazsak none değeri onu bağımsız kılıyor
        super().__init__(parent)    ### Babadan miras alınan özellikleri kullanır kapatma tuşu vb gibi...
        self.setWindowTitle(f"Analiz: {soru}") ##pencerini n en üstündeki başlığı dinamik şekilde kurmamızı sağlar
        self.setGeometry(300, 300, 600, 400)   ### pencerenin geomeetrik ayarlarını yapmamızı sağlar
        
        layout = QVBoxLayout()  ##dikey bir sütun oluşturur
        self.figure = Figure()  ##burası matplib kısmı boş bir grafik oluşturur içinde bir çizim yok
        self.canvas = FigureCanvas(self.figure)  ##matplib grafiğini PQT5 anlayacağı bir dile çevirir köprü görevi görür
        layout.addWidget(self.canvas) ##oluşturduğumuz grafiği pencere alanına ekleriz 
        self.setLayout(layout)

        
        self.grafik_ciz(soru, cevaplar) ## pencere iskeleti hazır olunca hemen grafik çiz fonksiyonunu çağrır ve elindeki verileri ona gönderir


    def grafik_ciz(self, soru, cevaplar):
        temiz_cevaplar = [c.strip().capitalize() for c in cevaplar]  ##c.strip kelimenin basşı ve sonundaki gereksiz kelimeleri siler yani kelimeler tek tip hale gelir Evet formunda büyük harf küçük harf aranmaz
        sayim = Counter(temiz_cevaplar)  #cOUNTER PYT sayma aracıdır cevapları liste halinde bize sunar 
        etiketler = list(sayim.keys())   ## Grafiğin altındaki ankete verilen cevapları yazar
        degerler = list(sayim.values())  ## Grafikte verilen değerlerin kaç tane olduğunu gösterir

        ax = self.figure.add_subplot(111)    ##sayfanın tamamını kaplayan bir grafik oluşturur
        ax.bar(etiketler, degerler, color=['#3498db', '#e74c3c', '#2ecc71'])   ## ax.bar grafiği çiz komutudur  yanında ki renk komutlarıdır
        ax.set_title(soru)   ##garfiğin en tepesine soruyu başlık olarak yazar
        plt.setp(ax.get_xticklabels(), rotation=30, horizontalalignment='right')  ##cevapları 30 derece eğer yani cevaplar uzun olursa birbirinin üstüne çıkmasını engeller
        self.figure.tight_layout()   ##grafik pencereye tam sığsın kenarlardan taşmasın komutu
        self.canvas.draw()   ##yenile komutuur .yapılan tüm çizimleri ekrana basar bu olmazsa graafik ekranda çizilemez

# ==========================================
# 2. ANA ANKET UYGULAMASI (ORTAK PLATFORM)
# ==========================================
class AnketUygulamasi(QWidget):    
    def __init__(self, aktif_kullanici):  
        super().__init__()   
        self.kullanici = aktif_kullanici 
        self.init_ui()   
        self.sorulari_yukle()  

    def init_ui(self):
        self.setWindowTitle(f"Genel Panel - Giriş: {self.kullanici}")  
        self.setGeometry(200, 200, 500, 750)  
        self.setStyleSheet("background-color: #f5f6fa;")  

        layout = QVBoxLayout()  
        layout.setSpacing(10)   

        # --- BÖLÜM 1: SORU EKLEME ---
        layout.addWidget(QLabel("📢 Yeni Anket Oluştur", font=QFont("Arial", 10, QFont.Bold)))
        
        self.ent_soru = QLineEdit()  
        self.ent_soru.setPlaceholderText("Herkesin göreceği bir soru yazın...") 
        self.ent_soru.setStyleSheet("padding: 8px; border-radius: 4px; border: 1px solid #ccc;") 
        layout.addWidget(self.ent_soru)  

        self.btn_soru_ekle = QPushButton("Sisteme Ekle")   
        self.btn_soru_ekle.setStyleSheet("background-color: #4cd137; color: white; padding: 8px; font-weight: bold;")   
        self.btn_soru_ekle.clicked.connect(self.soru_kaydet) 
        layout.addWidget(self.btn_soru_ekle)  

        layout.addWidget(QFrame(frameShape=QFrame.HLine))   

        # --- BÖLÜM 2: LİSTELEME (HERKESİN SORULARI) ---
        layout.addWidget(QLabel("📝 Tüm Anketler (Genel)", font=QFont("Arial", 10, QFont.Bold)))   ### aşağıdaki sorular ıgörebilrsin bilgisi verir silinemz bir yazı şeklinde kullanıcıya bilgi verir

        self.combo_sorular = QComboBox()    ### QComboBox açılır kutu demektir yüzlerce soru olsa dahi alandan tasarruf 
        self.combo_sorular.setStyleSheet("padding: 5px;")  
        self.combo_sorular.currentIndexChanged.connect(self.cevaplari_goster)  ## tetik gibidir kullanıcı soruyu değiştirdiği an cevapları_göster fonksiyonunu çağrır hemen
        layout.addWidget(self.combo_sorular)  ## ekrana ekleme kodudur

        self.list_cevaplar = QListWidget()   ## cevapları arka arkaya sıralayan kutunun kodudur
        self.list_cevaplar.setStyleSheet("background-color: white; border: 1px solid #ccc;")    ### bu kutunun kenarları beyaz arka planı ince hafif gri olan
        layout.addWidget(self.list_cevaplar)   ## cevaplar kutusunu ekrana ekleyen koddur

        # --- BÖLÜM 3: CEVAP EKLEME ---
        self.ent_cevap = QLineEdit()   ### bir yazı kutusu oluşturduk ve başına self koyduk çünkü butona bastığımızda bu kutunun içinde ne yazıyor diyeceğiz ve kutuyu self ile bulacağız
        self.ent_cevap.setPlaceholderText("Seçili ankete cevap ekle...") ### kutunun içinde silik bir şekilde Seçiili ankete cevap ekle diye bir seçenek yazdırır
        self.ent_cevap.setStyleSheet("padding: 8px; border-radius: 4px; border: 1px solid #ccc;")  ### kutunun makyajı kenarları yumşat yazı kenara yapışmasın
        layout.addWidget(self.ent_cevap)    ### kutu hazır ekrana koyma kodu

        self.btn_cevap_gonder = QPushButton("Cevabı Gönder")   ### üzerinde cevabı gönder yazan bir buton oluşturur 
        self.btn_cevap_gonder.setStyleSheet("background-color: #00a8ff; color: white; padding: 8px; font-weight: bold;")
        self.btn_cevap_gonder.clicked.connect(self.cevap_kaydet)  ### tıklandığı anda git ve cevap kaydet fonksiyonunu çalıştır  
        layout.addWidget(self.btn_cevap_gonder)   ### butoon hazır ekrana yapıştır

        layout.addWidget(QFrame(frameShape=QFrame.HLine))  ### araya sınır olarak ince bir çizgi çizdik

        # --- BÖLÜM 4: RAPORLAMA BUTONLARI ---
        btn_layout = QHBoxLayout()   #### yan yana dizme komutudur

        self.btn_grafik = QPushButton("📊 Grafik") ### yaaty kutu oluşturduk
        self.btn_grafik.setStyleSheet("background-color: #9c88ff; color: white; padding: 10px; font-weight: bold;")  
        self.btn_grafik.clicked.connect(self.grafigi_ac)
        btn_layout.addWidget(self.btn_grafik)  ### bu iki yatay kutuyu ana pencerenin dikey olanın içine attık

        self.btn_pdf = QPushButton("📄 PDF Raporu Al")   ### PDF raporu al butonu oluşturduk 
        self.btn_pdf.setStyleSheet("background-color: #e74c3c; color: white; padding: 10px; font-weight: bold;")
        self.btn_pdf.clicked.connect(self.pdf_rapor_al)  ### tetik gibidir butona tıklandığı an pdf rapor al fonk çağrıyor
        btn_layout.addWidget(self.btn_pdf)  ### pdf rapor al tuşunu pencereye ekleyen koddur

        layout.addLayout(btn_layout)  ### şimdi elimizde iki tane yatay kutu içinde butonlar var bu yatay kutuyu dikey kutuya monte edeceğiz// kutu eklediğimiz için ADDLAYOUT kullandık buton için addwidget kullanırız
        self.setLayout(layout)  #### tüm planları bitirdim tümünü uygula ve göster demek için diyor ki butonları ve satırlar hazır pencereye montala diyor

    def sorulari_yukle(self):
        self.combo_sorular.clear()
        self.veri_listesi = list(col_sorular.find({})) 
        
        for veri in self.veri_listesi:
            gosterim_metni = f"{veri['soru']} (Yazar: {veri['soran']})"
            self.combo_sorular.addItem(gosterim_metni) 

    def soru_kaydet(self):
        soru = self.ent_soru.text()  
        if soru.strip():   ### kullanıcnını bir şey yazmız mı yazmamamış mı onu kontrol etmiş boşlukları siler geriye bir şey kalıyorsa true içine sokar 
            # Soruyu kaydeden yine giriş yapmış kullanıcı
            col_sorular.insert_one({"soru": soru, "soran": self.kullanici, "cevaplar": []})
            QMessageBox.information(self, "Başarılı", "Soru sisteme eklendi, herkes görebilir!")
            self.ent_soru.clear()
            self.sorulari_yukle() ### listeyi hemen yeniler soruyu eklediğimiz anda soru listede hemen belirir
        else:
            QMessageBox.warning(self, "Hata", "Boş olamaz.")

    def cevaplari_goster(self):
        self.list_cevaplar.clear()   ### soru değiştirdiğinde önceki sorunun cevapları durmasın diye sileriz
        index = self.combo_sorular.currentIndex()   ### kullanıcı kaçıncı sıradaki kodu seçti 
        if index != -1:
            guncel = col_sorular.find_one({"_id": self.veri_listesi[index]["_id"]})  #### listede seçilen sorunun kimliğini al aynı sorunun tablodaki id karşılığı ile uyuyor mu karşılaştır 
            if guncel and "cevaplar" in guncel:
                for c in guncel["cevaplar"]:
                    self.list_cevaplar.addItem(f"• {c}")   ### bulunduğun listenin içindeki elemanları tek tek ekrana yaz başına * işareti koydurur

    def cevap_kaydet(self):
        cevap = self.ent_cevap.text()
        index = self.combo_sorular.currentIndex()
        if cevap.strip() and index != -1:  
            col_sorular.update_one(
                {"_id": self.veri_listesi[index]["_id"]},
                {"$push": {"cevaplar": cevap}}
            )
            self.ent_cevap.clear()
            self.cevaplari_goster()
        else:
            QMessageBox.warning(self, "Hata", "Lütfen listeden bir anket seçiniz.")

    def grafigi_ac(self):
        index = self.combo_sorular.currentIndex()
        if index == -1: return
        guncel = col_sorular.find_one({"_id": self.veri_listesi[index]["_id"]})
        if guncel and guncel["cevaplar"]:
            self.pencere = GrafikPenceresi(guncel["soru"], guncel["cevaplar"], self)
            self.pencere.show()
        else:
            QMessageBox.warning(self, "Uyarı", "Veri yok.")

    def pdf_rapor_al(self):
        index = self.combo_sorular.currentIndex()
        if index == -1:
            QMessageBox.warning(self, "Hata", "Lütfen önce bir anket seçin!")
            return

        soru_id = self.veri_listesi[index]["_id"]
        guncel_veri = col_sorular.find_one({"_id": soru_id})
        
        if not guncel_veri or not guncel_veri["cevaplar"]:
            QMessageBox.warning(self, "Uyarı", "Bu ankette henüz cevap yok, rapor oluşturulamaz.")
            return

        dosya_yolu, _ = QFileDialog.getSaveFileName(self, "PDF Olarak Kaydet", "", "PDF Dosyası (*.pdf)")
        
        if not dosya_yolu:
            return 
        
        if not dosya_yolu.endswith(".pdf"):
            dosya_yolu += ".pdf"

        try:
            plt.figure(figsize=(6, 4))
            temiz_cevaplar = [c.strip().capitalize() for c in guncel_veri["cevaplar"]]
            sayim = Counter(temiz_cevaplar)
            
            plt.bar(sayim.keys(), sayim.values(), color='#e74c3c')
            plt.title(guncel_veri["soru"])
            plt.ylabel("Kişi Sayısı")
            plt.xticks(rotation=30, ha='right')
            plt.tight_layout()
            
            resim_adi = "gecici_grafik.png"
            plt.savefig(resim_adi)
            plt.close() 

            c = canvas.Canvas(dosya_yolu, pagesize=A4)
            width, height = A4

            try:
                pdfmetrics.registerFont(TTFont('Arial', 'arial.ttf'))
                font_kullan = 'Arial'
            except:
                font_kullan = 'Helvetica'

            c.setFont(font_kullan, 18)
            c.drawString(50, height - 50, "ANKET SONUÇ RAPORU")
            
            c.setFont(font_kullan, 12)
            c.drawString(50, height - 80, f"Soru: {guncel_veri['soru']}")
            # BURASI DEĞİŞTİ: Raporu kim alıyorsa değil, soruyu KİM SORMUŞSA onun adı yazar
            c.drawString(50, height - 100, f"Oluşturan (Soran): {guncel_veri['soran']}")
            c.drawString(50, height - 120, f"Raporu Alan: {self.kullanici}") # Raporu alanı da ekledim

            c.drawImage(resim_adi, 50, height - 440, width=400, height=300)

            c.drawString(50, height - 470, "Detaylı Cevap Listesi:")
            y_konum = height - 490
            c.setFont(font_kullan, 10)
            
            for i, cevap in enumerate(guncel_veri["cevaplar"], 1):
                c.drawString(70, y_konum, f"{i}. {cevap}")
                y_konum -= 20
                
                if y_konum < 50:
                    c.showPage() 
                    y_konum = height - 50
                    c.setFont(font_kullan, 10)

            c.save() 

            if os.path.exists(resim_adi):
                os.remove(resim_adi)

            QMessageBox.information(self, "Başarılı", f"PDF oluşturuldu:\n{dosya_yolu}")

        except Exception as e:
            QMessageBox.critical(self, "Hata", f"PDF hatası: {e}")

# ==========================================
# 3. GİRİŞ VE KAYIT EKRANI
# ==========================================
class GirisPenceresi(QWidget):
    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("Anket Sistemi - Giriş")
        self.setGeometry(450, 300, 350, 480) 
        self.setStyleSheet("background-color: #2f3640; color: white;")
        
        layout = QVBoxLayout()
        layout.setAlignment(Qt.AlignCenter)

        # Başlık
        layout.addWidget(QLabel("ORTAK ANKET SİSTEMİ", font=QFont("Arial", 14, QFont.Bold)))

        # --- GİRİŞ KISMI ---
        layout.addSpacing(10)
        lbl_giris = QLabel("--- GİRİŞ YAP ---")
        lbl_giris.setStyleSheet("color: #fbc531; font-weight: bold;")
        layout.addWidget(lbl_giris)

        self.ent_giris_kadi = QLineEdit()
        self.ent_giris_kadi.setPlaceholderText("Kullanıcı Adı")
        self.ent_giris_kadi.setStyleSheet("padding: 8px; color: black; background: white; border-radius: 4px;")
        layout.addWidget(self.ent_giris_kadi)

        self.ent_giris_sifre = QLineEdit()
        self.ent_giris_sifre.setPlaceholderText("Şifre")
        self.ent_giris_sifre.setEchoMode(QLineEdit.Password)
        self.ent_giris_sifre.setStyleSheet("padding: 8px; color: black; background: white; border-radius: 4px;")
        layout.addWidget(self.ent_giris_sifre)

        self.btn_giris = QPushButton("Giriş Yap")
        self.btn_giris.setStyleSheet("background-color: #fbc531; color: black; font-weight: bold; padding: 8px;")
        self.btn_giris.clicked.connect(self.giris_kontrol)
        layout.addWidget(self.btn_giris)

        # Araya çizgi
        layout.addSpacing(20)
        line = QFrame()
        line.setFrameShape(QFrame.HLine)
        line.setFrameShadow(QFrame.Sunken)
        layout.addWidget(line)

        # --- KAYIT KISMI ---
        lbl_kayit = QLabel("--- YENİ KAYIT ---")
        lbl_kayit.setStyleSheet("color: #4cd137; font-weight: bold;")
        layout.addWidget(lbl_kayit)
        
        # 1. Ad
        self.ent_ad = QLineEdit()
        self.ent_ad.setPlaceholderText("Adınız")
        self.ent_ad.setStyleSheet("padding: 8px; color: black; background: white; border-radius: 4px;")
        layout.addWidget(self.ent_ad)

        # 2. Soyad
        self.ent_soyad = QLineEdit()
        self.ent_soyad.setPlaceholderText("Soyadınız")
        self.ent_soyad.setStyleSheet("padding: 8px; color: black; background: white; border-radius: 4px;")
        layout.addWidget(self.ent_soyad)

        # 3. Kayıt Kullanıcı Adı
        self.ent_kayit_kadi = QLineEdit()
        self.ent_kayit_kadi.setPlaceholderText("Yeni Kullanıcı Adı")
        self.ent_kayit_kadi.setStyleSheet("padding: 8px; color: black; background: white; border-radius: 4px;")
        layout.addWidget(self.ent_kayit_kadi)

        # 4. Kayıt Şifre
        self.ent_kayit_sifre = QLineEdit()
        self.ent_kayit_sifre.setPlaceholderText("Yeni Şifre")
        self.ent_kayit_sifre.setEchoMode(QLineEdit.Password)
        self.ent_kayit_sifre.setStyleSheet("padding: 8px; color: black; background: white; border-radius: 4px;")
        layout.addWidget(self.ent_kayit_sifre)

        self.btn_kayit = QPushButton("Kayıt Ol")
        self.btn_kayit.setStyleSheet("background-color: #4cd137; color: white; font-weight: bold; padding: 8px;")
        self.btn_kayit.clicked.connect(self.kayit_ol)
        layout.addWidget(self.btn_kayit)

        self.setLayout(layout)

    def giris_kontrol(self):
        kadi = self.ent_giris_kadi.text()
        sifre = self.ent_giris_sifre.text()
        
        kullanici = col_kullanicilar.find_one({"kullanici_adi": kadi, "sifre": sifre})
        if kullanici:
            self.hide()
            self.ana_uygulama = AnketUygulamasi(kadi)
            self.ana_uygulama.show()
        else:
            QMessageBox.critical(self, "Hata", "Yanlış kullanıcı adı veya şifre!")

    def kayit_ol(self):
        ad = self.ent_ad.text().strip()
        soyad = self.ent_soyad.text().strip()
        kadi = self.ent_kayit_kadi.text().strip()
        sifre = self.ent_kayit_sifre.text().strip()

        if ad and soyad and kadi and sifre:
            if col_kullanicilar.find_one({"kullanici_adi": kadi}):
                QMessageBox.warning(self, "Hata", "Bu kullanıcı adı zaten alınmış.")
            else:
                col_kullanicilar.insert_one({
                    "ad": ad,
                    "soyad": soyad,
                    "kullanici_adi": kadi,
                    "sifre": sifre
                })
                QMessageBox.information(self, "Başarılı", "Kayıt tamamlandı! Giriş yapabilirsiniz.")
                self.ent_ad.clear()
                self.ent_soyad.clear()
                self.ent_kayit_kadi.clear()
                self.ent_kayit_sifre.clear()
        else:
            QMessageBox.warning(self, "Hata", "Lütfen tüm alanları doldurun.")

if __name__ == "__main__":
    app = QApplication(sys.argv)
    giris = GirisPenceresi()
    giris.show()
    sys.exit(app.exec_())