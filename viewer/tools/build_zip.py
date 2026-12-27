"""The game for a Windows computer as one zip to pass on.

  release/Rezelos-Turkce-Windows.zip       2.1 GB: the pictures as lossless WebP, the voices at 60 kbit/s, as in the Android app
                                           (build_mobile.py makes both parts it is put together from: run it first)
  release/Rezelos-Turkce-Windows-tam.zip   3.4 GB, with --tam: the files of viewer/public as they are

The small one is the one to publish: GitHub takes no file of 2 GiB or more. Both hold what viewer/play.bat needs and nothing
else: the built viewer, the game's files without those only the developer's tools read, the server, the starters and a read-me.

usage: .venv/Scripts/python.exe -I -B -X utf8 viewer/tools/build_zip.py [--tam]
"""
import argparse, os, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))      # python -I leaves the script's folder out
from build_mobile import DIST, PUBLIC, ROOT, UNUSED, ready, rel, small_parts, walk

VIEWER = os.path.join(ROOT, 'viewer')
TOP = 'Rezelos-Turkce/'
FILES = {'Oyna.bat': 'play.bat', 'telefon.bat': 'telefon.bat', 'serve.ps1': 'serve.ps1', 'serve.mjs': 'serve.mjs'}
PACKED = {'.ogg', '.webm', '.jpg', '.png'}                          # compressed already
README = """Re:Zero - Lost in Memories (Türkçe)
===================================

NASIL AÇILIR (Windows 10/11)
1. Zip dosyasına sağ tıkla, "Tümünü ayıkla" de. Zip'in içinden açarsan çalışmaz.
   Yaklaşık {yer} GB boş yer gerekir.
2. Çıkan klasördeki Oyna.bat dosyasına çift tıkla.
3. Windows "Bilgisayarınızı korudu" derse: Ek bilgi > Yine de çalıştır.
4. Oyun tarayıcıda açılır. En iyisi Google Chrome'dur, kuruluysa kendiliğinden seçilir.
5. Oynarken açılan siyah pencereyi kapatma. Oyunu bitirince kapat.

Kurulum ve internet gerekmez.

ESKİ SÜRÜMÜ KURDUYSAN
Önce eski oyunun siyah penceresini kapat, sonra bu klasörü ayrı bir yere çıkar. İlk
açışta eskiden kullandığın tarayıcıyı kullan, kayıtların oradan dosyaya aktarılır.

TUŞLAR
Tıklama / Boşluk / Enter : sonraki satır
Backspace                : önceki satır
A                        : otomatik mod
S                        : x5 hız
T                        : yazı hızı
L                        : geçmiş
Ctrl                     : satırı ya da anime sahnesini atla, basılı tutunca hızlı ilerler
Esc                      : menü
F                        : tam ekran
1 / 2 ya da oklar        : seçim yapma

BİLMEKTE FAYDA VAR
- Oyun Türkçe açılır. Dili Ayarlar'dan Japoncaya çevirebilirsin. Sesler Japoncadır.
- Kayıtlar kendiliğinden Belgeler\\Rezelos klasöründeki kayitlar.json dosyasına yazılır.
  Tarayıcı verilerini silsen, başka tarayıcı kullansan ya da oyunun yeni sürümüne geçsen
  de yerinde kalır. Önceki günlerin kopyaları aynı yerdeki yedek klasöründedir.
- Ayarlar > Hikâye > "Dosyaya Kaydet" ve "Dosyadan Yükle" ile kayıtlarını başka bir
  bilgisayara ya da telefona taşıyabilirsin.
- Oyun yavaşsa: Ayarlar > Genel > Görüntü bölümünden "Orta" ya da "Düşük" seç.
- Bazı sahneler oyun kapandığı için hiç kurtarılamadı, bunlar "Kayıp" yazar.
- Hikâye kilitlerini Ayarlar'dan kapatabilirsin.

TELEFONDA OYNAMAK (Android)
telefon.bat dosyasına çift tıkla, telefonu aynı Wi-Fi ağına bağla ve pencerede yazan
adresi telefonda Chrome ile aç. Bunu yalnızca güvendiğin bir ağda (ev) kullan.

macOS / Linux: Node.js kuruluysa bu klasörde "node serve.mjs" yaz,
sonra Chrome'da http://127.0.0.1:5180/ adresini aç.

Türkçe sürüm: https://github.com/quantumpunch/rezelos-port-turkce
Çeviri yapay zekâ yardımıyla yapıldı ve tamamı henüz gözden geçirilmedi. Yanlış bulduğun
yerleri o sayfadan bildirebilirsin.

Oyunu yeniden kuran asıl proje: https://github.com/Kumiko7/rezelos-port
Bu, hayranların yaptığı resmî olmayan bir çalışmadır. Oyunun hakları SEGA ve
Re:Zero'nun hak sahiplerine aittir.
"""


def main():
    a = argparse.ArgumentParser()
    a.add_argument('--tam', action='store_true')
    a = a.parse_args()
    out = os.path.join(ROOT, 'release', 'Rezelos-Turkce-Windows' + ('-tam' if a.tam else '') + '.zip')
    if a.tam:
        ready()
        files = [(p, 'dist/' + rel(p, DIST)) for p in walk(DIST)]
        files += [(p, 'public/' + n) for p in walk(PUBLIC) for n in [rel(p, PUBLIC)] if not n.startswith(UNUSED)]
    else:
        small, dat, _ = small_parts()
        built = {rel(p, DIST) for p in walk(DIST)}
        files = [(p, ('dist/' if n in built else 'public/') + n) for p in walk(small) for n in [rel(p, small)]]
    files += [(os.path.join(VIEWER, src), name) for name, src in FILES.items()]
    readme = README.replace('{yer}', '4' if a.tam else '2,5').replace('\n', '\r\n')
    count = 1
    with zipfile.ZipFile(out + '.tmp', 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.writestr(TOP + 'OKU BENI.txt', '\ufeff' + readme)       # (Notepad: UTF-8 by its mark)
        for path, name in files:
            stored = os.path.splitext(name)[1].lower() in PACKED
            z.write(path, TOP + name, zipfile.ZIP_STORED if stored else zipfile.ZIP_DEFLATED)
            count += 1
        if not a.tam:
            with zipfile.ZipFile(dat) as media:
                for e in media.infolist():
                    if e.filename != 'rezelos.json':
                        z.writestr(zipfile.ZipInfo(TOP + 'public/' + e.filename, e.date_time), media.read(e), e.compress_type)
                        count += 1
    os.replace(out + '.tmp', out)
    size = os.path.getsize(out)
    print(f'{rel(out, ROOT)}: {count} files, {size / 1e6:.0f} MB')
    if not a.tam and size >= 1 << 31:
        sys.exit('over 2 GiB: GitHub will not take it (build_mobile.py VOICE_KBPS)')


if __name__ == '__main__':
    main()
