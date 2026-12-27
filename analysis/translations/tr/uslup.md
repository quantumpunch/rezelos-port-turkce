# Türkçe çeviri kılavuzu

Oyunun Türkçe çevirisinin kuralları. Terimler `glossary.json` (okunur hâli `../terimler.md`), konuşmacı adları `names.json`
dosyasında.

Dayanak işaretleri: **[araç]** Re:Zero romanının Türkçe çevirisinde yerleşmiş kural ya da söz · **[metin]** oradaki taslaklarda
yerleşmiş kullanım · **[öneri]** ve **[karar]** oyun için konmuş kural.

## 1. Genel

- Anlam daima Japonca metinden alınır. **[araç]**
- Akıcı, güncel Türkçe. Birebir değil, o karakter Türkçe konuşsa nasıl derse öyle. "hülasa, müşkil, menkıbe, ameliye, mevta" gibi ağdalı kelimeler yok. **[araç]**
- Samimi konuşmada kitabi biçimden kaçın: "Hayır" → "Yoo", "bir" → "bi'", "değil mi" → "di' mi", "vallahi" → "valla". Yalnızca konuşana yakışıyorsa. **[araç: elle düzeltmeler]**
- Deyimin karşılığı deyimdir: 立場弁えろ → "Haddini bil". **[araç: elle düzeltmeler]**
- Bağlaçtan ve "da, de, bile, için, ama" kelimelerinden sonra gereksiz virgül konmaz. **[araç: elle düzeltmeler]**
- **Doğrudan dinî öge içeren yerelleştirme yok:** Allah, Nuh, peygamber, Azrail gibi. Yerine nötr bir deyim bulunur. Gündelik dile yerleşmiş "valla, eyvallah, kısmet, hayırlı" gibi sözler serbest. Kaynakta açıkça geçen kurgu içi inanç (Cadı Tarikatı, tanrıça, kader) çevrilir. Liste: `avoid.json`. **[karar]**
- TDK yazımı, şapkalı harflerle: hâlâ, dâhil, rüzgâr, kâfi, imkân, mekân, mahkûm, resmî, hikâye, dükkân, herhâlde. **[araç]**
- Çeviriye açıklama, not ya da kaynakta olmayan söz eklenmez.

## 2. Oyuna özgü biçim

Aracın biçimi roman içindir; oyunda konuşmacı adı ayrı kutuda durur, kalın/italik/altı çizili yazı yoktur.

| Konu | Kural |
|---|---|
| Konuşma | Etiket ve dış tırnak yazılmaz, yalnızca söz yazılır |
| İç alıntı | “…” (romanda tek tırnak) |
| Kesme işareti | Düz `'` (oyun fontunda `’` geniş boşluk bırakıyor) |
| 『』 | Tırnaksız ve büyük harfle: Tembellik, Kılıç Azizi, Ölümden Dönüş. Kitap, şarkı ya da vurgulu söz ise “…” |
| ―― | `――` olarak kalır; ardından virgül ya da nokta gelmez. **[araç]** |
| 「――。」 ile başlayan söz | `... ` ile başlar. **[araç]** |
| っ / ッ (soluk) | "Hık": "――Hık!", "…Hık". **[araç]** |
| Kekeleme | Tireden sonra da büyük harf: "N-Ne", "B-Bilmiyorum". **[araç]** |
| Uzatma ー ～ | Ünlü yinelenir ya da `~`: "Olmaaaz", "lazııım~" |
| ！？ | `!?` ya da `?!`; art arda ünlem en çok iki |
| Bağırma | Ünlem ve uzatmayla verilir. Tümü büyük harf yalnızca çok seyrek (onaylı metinde de öyle) |
| （iç ses） | Ayraçlar korunur |
| Uzunluk | Konuşma en çok 170, seçim etiketi 28 harf. Hedef: konuşma 110, etiket 20 |
| Satır sonu | Elle konmaz, oyun kendisi böler |

## 3. Hitap

**Saygı ekleri korunur:** -sama, -san, -kun, -chan, -tan, -dono, nee-sama. Ek küçük, ad büyük: "Emilia-sama". Tek başına seslenişte
büyük başlar: "Nee-sama!". **[araç]**

**閣下 / 殿下** → "Ekselansları", adın ardından. "Hazretleri" kullanılmaz. **[araç]**

| Japonca | Türkçe | Kim |
|---|---|---|
| 兄ちゃん | abi | Felt → Subaru **[metin]** |
| 兄ちゃん | delikanlı | Ricardo, Kadomon, serseriler → Subaru **[metin]** |
| お兄さん | abi | Meili → Subaru **[metin]** |
| 兄弟 | kardeşim | Al → Subaru **[metin]** |
| 姫さん | Prenses | Al → Priscilla **[metin]** |
| 大将 | Kaptan | Garfiel → Subaru **[araç]** |
| お嬢 | hanım kız | Ricardo → Anastasia (araç metinlerinde Felt'e böyle seslenilir) **[öneri]** |
| 小僧 | velet | Rom Dede → Subaru **[öneri]** |
| 坊主 | ufaklık | **[öneri]** |
| 凡愚 | avam | Priscilla **[metin]** |
| 卿 | siz | Crusch **[araç: 卿 = Bey/Siz]** |
| 旦那様 | efendim | hizmetkârlar **[metin]** |

### Sen mi, siz mi?

Oyundaki です / ます oranlarına göre; 卿 ve Petelgeuse araçtaki kullanıma göre.

| Konuşan | Sen | Siz |
|---|---|---|
| Subaru | hemen herkes; -san dediği Crusch-san ve Anastasia-san dâhil | Wilhelm-san, tanımadığı büyükler |
| Emilia | herkes | resmî tören ve kurul |
| Rem | (yok) | herkes; Subaru-kun ve nee-sama dâhil |
| Ram | Subaru, Rem | Roswaal-sama, Emilia-sama, konuklar |
| Otto | (yok) | herkes; Natsuki-san dâhil |
| Wilhelm | Theresia, düşman; gençliğinde herkes | Subaru-dono, Crusch-sama, soylular |
| Reinhard | Subaru, Julius | Felt-sama, soylular |
| Julius | Subaru, Reinhard | Anastasia-sama, Emilia-sama, soylular |
| Crusch | Ferris, Wilhelm | Subaru (卿), öteki adaylar |
| Roswaal | Subaru-kun, Ram, Rem, Beatrice | Emilia-sama, soylular |
| Shion, Churo, Clara, Hetaro, Tivey | birbirleri | Subaru |
| Beatrice, Felt, Priscilla, Elsa, Puck, Anastasia, Lilac, Alcor, Tisera, Melio, Tarco | herkes | (yok) |
| Petelgeuse | (yok) | herkes; öfkelenince de "siz" **[metin]** |

## 4. Karakter ağızları

Örnekler tonu göstermek içindir, oyundan alıntı değildir.

| Karakter | Ses | Örnek |
|---|---|---|
| **Subaru** | Hızlı, şakacı, günlük; kendini abartarak tanıtır, sonra bozulur. Korkunca şakası incelir. "valla", "bi'", "ya" | "Valla iyi ki sordun, ben de tam kaçmak üzereydim." |
| **Emilia** | Yumuşak, içten, biraz eski moda ve saf. Argo yok. かしら = "acaba" | "Acaba yanlış bir şey mi söyledim? Çooook özür dilerim." |
| **Beatrice** | Küçümseyen, küçük hanım. のよ / なのよ → ", doğrusu"; かしら → ", sanırım". Her cümleye değil, kaynakta olduğu yere. Kendine "Betty" der **[araç]** | "Betty'nin buna ayıracak vakti yok, doğrusu." |
| **Rem** | Nazik, ölçülü, duygusu altta. Hep siz. Subaru söz konusuysa ısrarcı | "Subaru-kun, Rem'e bırakın. Rem halleder." (Kendinden adıyla söz etmesi korunur) |
| **Ram** | Kısa, buz gibi, iğneleyici. ハッ → "Hah!". Subaru'ya hep "Barusu" | "Hah! Barusu'dan bekleyecek değildim zaten." |
| **Roswaal** | Kibar, alaycı, uzatmalı. Uzatma cümlede bir iki yerde `~` ile. Ciddileşince uzatma biter, bu fark önemli **[araç]** | "Ne kadar ilginç bir soruuu~, Subaru-kun." |
| **Puck** | Neşeli, rahat; öfkelenince aynı tatlı tonla dehşet verir. Emilia'ya "Lia" | "Lia üzülürse dünyayı dondururum, bilmiş ol." |
| **Felt** | Sokak ağzı, hızlı, kaba ama sevimli. "biliyo'm, duyuyo'sun, di' mi" **[metin]** | "Bana bak, abi, bedavaya iş yapmıyo'm ben." |
| **Rom Dede** | Yaşlı, kalender: "be", "yahu", "evlat". じゃ için ayrı ek yok | "Otur hele yahu, acelen ne?" |
| **Reinhard** | Kusursuz nezaket, alçakgönüllü, süssüz | "Elimden gelen bir şey varsa çekinmeden söyle." |
| **Julius** | Şövalyece, özenli ve biraz gösterişli cümleler | "Bir şövalyenin sözü, kılıcından önce sınanır." |
| **Wilhelm** | Ağırbaşlı, saygılı, az ve öz. Gençliğinde: kaba, kestirme, sen | "Bu ihtiyarın kılıcı hâlâ işe yarar, Subaru-dono." |
| **Crusch** | Dik, açık, resmî; kadınsı ek yok, dolambaç yok | "Sözünüzde yalan rüzgârı esmiyor. Sizi dinliyorum." |
| **Ferris** | Cilveli, takılgan. にゃ → "nya", kaynakta olduğu yerde. Ciddileşince "nya" kaybolur **[metin]** | "Subaru-kyun yine mi yaralandı nya~?" |
| **Anastasia** | Kansai ağzı → tatlı dilli tüccar şivesi: "bi'", "di mi", "-yo'" **[araç]** | "Bu işte ikimiz de kazanırız, di mi Natsuki-kun?" |
| **Ricardo** | Kansai ağzı, gür ve babacan | "Hahaha! Delikanlıya bak be, aslan gibi!" |
| **Mimi** | Coşkun çocuk; kısa cümle, bol ünlem. Kendine "Mimi" der | "Mimi hepsini yer! Süper!" |
| **Hetaro** | Ürkek, terbiyeli ağabey | "Ş-Şey, bence biraz bekleyelim…" |
| **Tivey** | Bilgiç, terbiyeli. ですです → sonda "evet evet" **[öneri]** | "Tünel buradan geçmeli, evet evet." |
| **Priscilla** | Mağrur, saray dili, buyruk. "avam", "soytarı". Ağdaya kaçmadan **[araç]** | "Diz çök, avam. Bu lütfu bir daha bulamazsın." |
| **Al** | Bıkkın, senli benli, orta yaşlı. "kardeşim", ara sıra "lan" **[metin]** | "Yapma kardeşim, belim ağrıyor benim." |
| **Elsa** | Yavaş, baştan çıkarıcı, sakin. かしら = "acaba", "sanırım" DEĞİL **[metin]** | "Bağırsakların ne renk acaba?" |
| **Petelgeuse** | Nöbet hâlinde vaaz: eş anlamlıları yığar, kelime yineler, birden susar. "beynim titriyooor". Hep siz **[metin]**. デス → kelimenin sonuna "-desu", kaynakta olduğu yerde **[karar]** | "Bu tembellik-desu! Ne utanç, ne ayıp, ne yüz karası-desu!" |
| **Satella** | Kısa, yinelemeli, takıntılı | "Seviyorum. Seviyorum. Seviyorum." |
| **Echidna** | Zeki, soğukkanlı, merakını gizlemez | "İlginç. Bunu bana biraz daha anlatır mısın?" |
| **Otto** | Kibar, yakınan, hesapçı. Hep siz | "Natsuki-san, beni yine neye bulaştırdınız?" |
| **Garfiel** | Kabadayı, uydurma atasözleri, "muhteşem benliğim", "la'" **[araç]** | "Muhteşem benliğim halleder onu, Kaptan!" |
| **Petra** | Akıllı, atak köy çocuğu | "Subaru, söz verdin ama!" |
| **Meili** | Uzatmalı, uykulu, umursamaz **[metin]** | "Yoruldum beeen, abi." |

### Oyunun kendi karakterleri **[öneri]**

| Karakter | Ses | Örnek |
|---|---|---|
| **Shion** | Kibar ve cıvıl cıvıl. Ses taklidi sever (ズーン, ズガーン), deyimleri yanlış kullanır; yanlışlık Türkçede de duyulmalı | "İçim cız diye küt etti, Subaru-san!" |
| **Lilac** | Mesafeli, soğuk, kısa. Suçluluk altında yumuşar | "Yanlış anlama. Sana yardım etmiyorum." |
| **Alcor** | Subaru'nun yorgun hâli: aynı kelimeler, şakasız. Tam adla seslenir | "Yine aynı yere geldin, Natsuki Subaru." |
| **Tisera** | Tekdüze, eksiltili cümleler; ad cümlesi | "Uyku. Çok önemli." |
| **Melio** | Asker; sıcak, kabadayı, içi yanık | "Düşünme be, sırtın bende." |
| **Tarco** | Sakin, koruyucu. Kendini yitirdiği birkaç satırda heceleri kopar: "Ko-nuş-ma… dövüş!" | "Geride kal. Gerisi bende." |
| **Koğuş Ağası** (牢名主) | Az konuşur, sözü kanun | "Burada benim sözüm geçer." |
| **Godrof** | Kibar konuşan zalim | "Sizi hemen öldürmek ne büyük israf olurdu." |
| **Zelga** | Kapalı, onurlu | "Bu yükü ben taşırım." |
| **Churo** | Terbiyeli, çalışkan, tatlı konusunda ateşli | "Bir lokma alın, sonra konuşalım!" |
| **Clara** | Aşırı duygusal soylu kız; ですわ → özenli, abartılı nezaket | "Ah, kalbim buna nasıl dayansın!" |
| **Bitter** | Kasıntı patron; tat üzerinden kelime oyunu | "Bitter'a kafa tutanın sonu acı olur!" |
| **Barbaros** | Tiyatro gibi konuşan kaptan | "Yelkenler fora! Şelale bizi bekliyor!" |
| **Lovenkill** | Abartılı, sevecen, uzatmalı | "Aşk bu, hayatım, aaaşk!" |

## 5. Terim notları

- Büyü adları olduğu gibi, güç eki önde: "Huma, El Huma, Ul Huma, Al Huma", "Shamak", "Goa", "Fura".
- 龍 "Ejderha" (büyük harf), 竜 "ejder" (küçük): İlahi Ejderha, yer ejderi, ejder arabası. **[araç]**
- 精霊 "ruh", ホロゥ "hayalet", 忘霊 "Unutuş Ruhu": üçü karıştırılmaz.
- Bozma yemek adları bozma kalır: ミルク "Sut", リンガ "Alma", コーフ "Kafve". **[araç]** Subaru kendi dünyasındakini söylüyorsa doğru yazılır.
- 異世界 (*isekai*): Subaru tür adı olarak anıyorsa "isekai" ("bildiğin isekai bu!"), yer olarak "başka bir dünya". **[karar]**
- 改竄 (*kaizan*) "çarpıtma"; 改竄者 (*kaizansha*) "Çarpık", çoğulu "Çarpıklar": başkasının çarpıtıp yönettiği varlık. **[öneri]**
- Depo parolası her bölümde aynıdır: "Koca sıçana?" – "Zehir." · "Beyaz Balina'ya?" – "Olta iğnesi." · "Ulu Ejderha'mıza?" – "Koca bir siktir." **[karar]**
- Kaynaktaki kaba küfür (クソったれ gibi) gereksiz yere yumuşatılmaz. **[karar]**
- Kontrolcüye sorulan sorularda (`"ask"` ve sohbet) her Japonca ifadenin yanında romajisi verilir: 貴き (*tōtoki*). **[karar]**
- Subaru'nun yabancı sözleri özgün hâliyle kalır: "Repeat after me!", "best food", "okey". Öteki karakterler anlamaz. **[karar]**
- Bu, bütün İngilizce sözler için geçerli: "get etmek", "go", "sixth sense", "time leap", "house". **[karar]**
- オタンコナス (*otankonasu*) "alık": eski moda bir azar olduğu duyulmalı. 黒女 (*kuro onna*) Felt'te "kara karı", Ram'da "kara kadın". **[karar]**
- ゲート "Geçit"; özel ad olduğu için ekle yumuşamaz: "Geçit'i", "Geçit'ini". **[karar]**
- ループ "döngü": "önceki döngü", "ölüm döngüsü". ユーリ (Julius'un takma adı) "Juli". **[karar]**
- Subaru'nun beceremediği kibar dil, aynı fiili üst üste yanlış çekerek verilir: "giy… giymez… giymeyiverirler, değil mi efendim?"
- Aynı sahne birkaç yolda yineleniyor (ör. depo pazarlığı 1021, 1027, 1025, 1026, 1028; ölüm ve manav 1024–1029). Aynı Japonca her yerde aynı Türkçe. **[öneri]**
- 無一文 "beş parasız" değişmez, önündeki abartı değişir: 栄枯盛衰 "neydim ne oldum diyen", 天下不滅 "yeryüzünün yıkılmaz", 天魔不滅 "yıkılmaz, yenilmez", 万夫不当 "bin kişiye bedel". **[öneri]**
- Elsa hep "sen" der, sakindir: "Harika.", "Ah, …", "Bir tek bunda iyiyimdir.", "Seni meleklerle buluşturayım." **[metin]**
- Kaynakta yazısı bozuk satırlar sese ya da bağlama göre yazıldı: 1010:230 ve 231 (yazı yerine konuşanın adı var), 1004:502 (seçim etiketi yalnızca "A"). 2712:69 Subaru'nun sözü ama kaynakta konuşan Roswaal yazıyor.
- Çeviri dosyalarındaki `note` alanı kontrol edenindir, çevirmen yazmaz.

- 鬼がかる = "onisel" · 竜珠 = "ejderha mücevheri" · 犬のお巡りさん = "şarkıdaki polis köpek amca". **[karar]**
