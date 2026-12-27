# Resimlerin içindeki yazılar (tarama: 2026-12-25)

`viewer/public` altındaki 3.917 resmin 2.937'sine küçük boyda tek tek bakıldı, yazılı görünenler büyütülüp okundu.
Bakılmayan 980 resim: `bg_thumb` (184) ve `gallery/thumb` (784, üçü hariç) büyük resimlerin küçük kopyaları; `clut` (9) renk
tablosu, `fonts` (3) yazı tipi dokusu. Özgün resimlerin hiçbiri değiştirilmedi.

Menü, düğme, simge ve karakter dokularında Japonca yazı yok; arayüzün yazıları zaten metin olarak çiziliyor.

## Okunan Japonca

| Resim | Yazı | Nerede çıkıyor | Öneri |
|---|---|---|---|
| `gallery/memory/59900290.jpg` | 勇者エミリア (Yūsha Emiria) oyun logosu | Galeri, anı kartı; hikâyede geçmiyor. Küçük resminde logo yok | **Çevrildi:** "KAHRAMAN EMİLİA" |
| `pic/adv_pic_105002.png` | ナツキ・スバル 参上!! (Natsuki Subaru sanjō) el yazısı | 2022 ve 2024; sahne küçük resimleri `ui/story/sc/20220040.jpg` ve `20249040.jpg` | **Çevrildi:** "Natsuki Subaru huzurlarınızda!!" |
| `cutin/adv_cutin_item007.png` | コーンポタージュ (kōn potāju), 濃厚なクリームとチーズの味わい (nōkō na kurīmu to chīzu no ajiwai), CORNPOTAGE | 1002, 1004, 1010, 7014; sahne küçük resmi `ui/story/sc/10020004.jpg` | Kalabilir: Subaru'nun Japonya'dan getirdiği cips, replikler "mısırlı cips" diyor. Orta zorlukta |
| `gallery/card/unrel_00_06b.jpg` | Aynı cips paketi | Galeri, yayımlanmamış Subaru kartı | Paketle aynı karar |
| `pic/adv_pic_102003.png` | Aynı cips paketi, ayrıca THE TONKOTSU bardağı | Hiçbir sahne kullanmıyor | Gerek yok |
| `cutin/adv_cutin_item005.png` | 10 ve 昭和…年 (Shōwa … nen) basım yılı; rakamı net okunmuyor | 1010, 2713 | Kalsın: gerçek 10 yen |
| `gallery/memory/50103160.jpg` | Arkada dergi kapakları: 美食 (bishoku), ネット (netto), İngilizce adlar | Galeri, anı kartı | Kalsın: arka plan |
| `pic/adv_pic_dummy.png` | ダミーです。 (damī desu) | Hiçbir sahne kullanmıyor | Gerek yok |

## Oyunun uydurma alfabesi (kalsın; Japonca değil, Japon oyuncu da okuyamıyor)

- Arka plan: `bg005a/b`, `bg008a`, `bg009a` (dükkân tabelaları), `bg206a` (plaj büfesi), `bg234a`, `bg244a`, `bg153a` (panolar)
- Resim: `adv_pic_106007` (masal kitabı), `adv_pic_114003` (kraliyet adayı afişleri), `adv_pic_124003` (tabela), `adv_still_081` (isimlikler)
- Eşya: `cutin_item003`, `004`, `016`, `034`, `069`, `073`, `074`, `084`, `090`
- `adv_pic_125009` (5042): kanla yazılan söz. Anlatım zaten söylüyor: "kocaman, kıpkırmızı bir “i yazısı” vardı: “Son”."

## Latin harfli ve rakamlı (kalsın)

`ui/ic_anim_tag.png` (ANIME), anı kartlarındaki pastalar (1/2, 1.5, Thank you), 1 ve 2 rakamları, `ui/story/sc/10010020.jpg`
(MINI STOP), Subaru'nun ceketindeki N, yayımlanmamış kartların köşesindeki telif satırı, `adv_bg_dummy` (DUMMY, kullanılmıyor).

## Videolar

153 videonun üçer karesine bakıldı (baştan sona izlenmedi). Görülen tek Japonca: `adv_movie_11901` (4081) içinde telefon ekranının
köşesinde ホーム (hōmu). `adv_movie_10101` (1001) içinde market tabelası (MINI STOP). İkisi de kalsın.

## Türkçe kopyalar

`viewer/tools/translate_images.py` özgün resimleri okuyup Türkçe kopyaları `viewer/public/data/tr/images/` altına yazar (harfleri
kendisi çizer, yazı tipi gerekmez). Ardından `translation.py build` kopyaları `common.json` içinde listeler; oyun dil Türkçeyken
onları yükler (`imageUrl`, `viewer/src/lang.js`). İki klasör de oyunun çizimlerini içerdiği için git'e girmez: yeni bir kurulumda
önce bu betik, sonra `build` çalıştırılır.
