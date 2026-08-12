"""Gorusme demosu icin kurgusal Turkce kurum ici PDF dokumanlari uretir."""

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
)


OUTPUT_DIR = Path(__file__).resolve().parents[1] / "data" / "demo_docs"
FONT_DIR = Path(r"C:\Windows\Fonts")


DOCUMENTS = [
    {
        "filename": "01_Onboarding_Rehberi.pdf",
        "title": "Yeni Ekip Uyesi Onboarding Rehberi",
        "subtitle": "Demo kurum ici dokumani — Ornek senaryo",
        "sections": [
            (
                "Ilk gun kontrol listesi",
                [
                    "Bilgisayarini teslim al, cihaz kilidi ve disk sifrelemesinin etkin oldugunu kontrol et.",
                    "Kurum hesabinla e-posta, takvim, kod deposu ve destek portalina giris yap.",
                    "Takim liderinle ilk hafta hedeflerini ve kullanacagin dokumanlari gozden gecir.",
                ],
            ),
            (
                "Iletisim ve calisma bicimi",
                [
                    "Gunluk kisa durum guncellemeleri ekip kanalinda paylasilir; engel varsa beklemeden bildirilir.",
                    "Kod degisiklikleri aciklayici bir commit mesaji ile kaydedilir ve inceleme talebiyle paylasilir.",
                    "Musteri veya kurum verisi sadece onayli araclarda islenir; kisisel bulut depolama alani kullanilmaz.",
                ],
            ),
            (
                "Ilk hafta hedefi",
                [
                    "Kucuk ve geri alinabilir bir gorev sec, yerel gelistirme ortaminda calistir ve sonucu mentorunla degerlendir.",
                    "Anlamadigin teknolojileri not al; hedef her seyi ezberlemek degil, dogru soruyu sorup ogrenme dongusu kurmaktir.",
                ],
            ),
        ],
    },
    {
        "filename": "02_Bilgi_Guvenligi_Politikasi.pdf",
        "title": "Bilgi Guvenligi Politikasi",
        "subtitle": "Demo kurum ici dokumani — Ornek senaryo",
        "sections": [
            (
                "Hesap ve erisim guvenligi",
                [
                    "Hesaplar kisilere ozeldir; ortak hesap, sifre paylasimi veya sifreyi mesajla gondermek yasaktir.",
                    "Parolalar parola yoneticisinde saklanir. Mumkun olan her yerde cok faktorlu dogrulama kullanilir.",
                    "Gerekli olmayan erisimler talep edilmez; gorev bittiginde gecici erisimler kaldirilir.",
                ],
            ),
            (
                "Cihaz ve veri kullanimi",
                [
                    "Ekrandan ayrilirken cihaz kilitlenir. Kurum verisi yalnizca onayli depolama alanlarinda tutulur.",
                    "Musteri verisi test icin gerekiyorsa anonimlestirilmis ornek veri tercih edilir.",
                    "Supheli e-posta, baglanti veya dosyalar acilmaz; eklenti veya komutlar calistirilmadan once dogrulanir.",
                ],
            ),
            (
                "Guvenlik olayi bildirimi",
                [
                    "Kayip cihaz, yanlis kisiyle veri paylasimi veya supheli erisim fark edildiginde olay geciktirilmeden guvenlik sorumlusuna bildirilir.",
                    "Bildirimde ne oldugu, ne zaman fark edildigi ve etkilenen sistem yazilir; olayi gizlemek veya tek basina silmeye calismak dogru degildir.",
                ],
            ),
        ],
    },
    {
        "filename": "03_Urun_Destek_SSS.pdf",
        "title": "Urun Destek ve SSS Rehberi",
        "subtitle": "Demo kurum ici dokumani — Ornek senaryo",
        "sections": [
            (
                "Destek talebi nasil acilir?",
                [
                    "Destek portalindan yeni talep olusturulur. Talebe problem ozeti, tekrar adimlari, beklenen sonuc ve goruntulenebiliyorsa hata mesaji eklenir.",
                    "Ekran goruntusu paylasilirken kisisel veri, parola, erisim anahtari ve kart bilgisi gorunmeyecek sekilde temizlenir.",
                ],
            ),
            (
                "Oncelik seviyeleri ve ilk yanit hedefi",
                [
                    "P1: Tum kullanicilari etkileyen hizmet kesintisi. Ilk yanit hedefi 1 saat.",
                    "P2: Ana islevi etkileyen, calisma yontemi bulunmayan sorun. Ilk yanit hedefi 4 is saati.",
                    "P3: Sinirli etki, bilgi talebi veya iyilestirme onerisi. Ilk yanit hedefi takip eden is gunu.",
                ],
            ),
            (
                "Sik gorulen durumlar",
                [
                    "Parola sifirlama icin kimlik dogrulama adimlari tamamlanir; destek ekibi hicbir zaman parolani istemez.",
                    "Tarayici kaynakli sorunlarda gizli pencereyle tekrar deneme, onbellek temizleme ve hata zamanini not etme ilk adimlardir.",
                ],
            ),
        ],
    },
    {
        "filename": "04_Uzaktan_Calisma_ve_Izin.pdf",
        "title": "Uzaktan Calisma ve Izin Uygulamasi",
        "subtitle": "Demo kurum ici dokumani — Ornek senaryo",
        "sections": [
            (
                "Uzaktan calisma",
                [
                    "Uzaktan calisma gunleri ekip planina gore once takim lideriyle netlestirilir.",
                    "Ortak veya acik alanlarda ekranda kurum verisi gorunmeyecek sekilde calisilir; mumkunse guvenli ag kullanilir.",
                    "Toplanti ve yazili iletisimde erisilebilirlik korunur; calisma saatlerindeki engeller zamaninda bildirilir.",
                ],
            ),
            (
                "Izin talebi",
                [
                    "Planli izinler mumkun oldugunca en az bes is gunu once izin sistemi uzerinden girilir.",
                    "Acil durumlarda once takim liderine haber verilir, ardindan uygun oldugunda sistem kaydi tamamlanir.",
                    "Teslimi olan islerde durum, dokuman baglantisi ve sonraki adimlar ekip arkadasina aktarilir.",
                ],
            ),
        ],
    },
    {
        "filename": "05_Musteri_Verisi_Proseduru.pdf",
        "title": "Musteri Verisiyle Calisma Proseduru",
        "subtitle": "Demo kurum ici dokumani — Ornek senaryo",
        "sections": [
            (
                "Temel ilke",
                [
                    "Yalnizca gorev icin gerekli en az miktarda veri kullanilir. Veri erisimi is ihtiyaci ve yetkiyle sinirlidir.",
                    "Gelisim ve test ortami icin anonimlestirilmis veya sentetik veri tercih edilir.",
                ],
            ),
            (
                "Yapay zeka araclari",
                [
                    "Musteri verisi, erisim anahtari, parola veya gizli is dokumani onaysiz harici yapay zeka araclarina yuklenmez.",
                    "Dokuman tabanli asistanlar yalnizca kendilerine verilen kaynaklardan yanit vermek uzere sinirlandirilir; kaynak yoksa bilmiyorum demelidir.",
                ],
            ),
            (
                "Saklama ve silme",
                [
                    "Gorev bittiginde gecici dosyalar onayli saklama politikasina gore kaldirilir. Kisisel cihaz veya e-posta kutusu kalici arsiv olarak kullanilmaz.",
                ],
            ),
        ],
    },
]


def register_fonts() -> None:
    pdfmetrics.registerFont(TTFont("DemoSans", str(FONT_DIR / "arial.ttf")))
    pdfmetrics.registerFont(TTFont("DemoSans-Bold", str(FONT_DIR / "arialbd.ttf")))


def build_document(document: dict[str, object]) -> Path:
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = OUTPUT_DIR / str(document["filename"])
    pdf = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=2 * cm,
        leftMargin=2 * cm,
        topMargin=1.7 * cm,
        bottomMargin=1.7 * cm,
        title=str(document["title"]),
        author="Yerel Bilgi Asistani Demo",
    )
    sample = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DemoTitle", parent=sample["Title"], fontName="DemoSans-Bold", fontSize=20,
        leading=25, alignment=TA_CENTER, textColor=colors.HexColor("#17365D"), spaceAfter=7,
    )
    section_style = ParagraphStyle(
        "DemoSection", parent=sample["Heading2"], fontName="DemoSans-Bold", fontSize=13,
        leading=17, textColor=colors.HexColor("#1F4E79"), spaceBefore=11, spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "DemoBody", parent=sample["BodyText"], fontName="DemoSans", fontSize=10.5,
        leading=15, spaceAfter=6,
    )
    footer_style = ParagraphStyle(
        "DemoFooter", parent=sample["Normal"], fontName="DemoSans", fontSize=8,
        textColor=colors.HexColor("#777777"), alignment=TA_CENTER,
    )

    story = [
        Paragraph(str(document["title"]), title_style),
        Spacer(1, 8),
    ]
    for heading, paragraphs in document["sections"]:  # type: ignore[index]
        section_parts = [Paragraph(str(heading), section_style)]
        section_parts.extend(Paragraph("• " + str(text), body_style) for text in paragraphs)
        story.append(KeepTogether(section_parts))
    story.extend([Spacer(1, 10), Paragraph("Bu dosya gercek bir sirket politikasi degildir; yalnizca teknik demo icin uretilmistir.", footer_style)])
    pdf.build(story)
    return output_path


def main() -> None:
    register_fonts()
    for document in DOCUMENTS:
        print(build_document(document))


if __name__ == "__main__":
    main()
