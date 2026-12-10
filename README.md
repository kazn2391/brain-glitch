# Brain Glitch Bot

Günde 2 yeni optik illüzyon videosu üretip **TikTok, YouTube Shorts ve X**'e otomatik paylaşır.
Her şey GitHub Actions'ta ücretsiz çalışır; paylaşım ücretsiz **Buffer** hesabı üzerinden yapılır.

## Ne üretiyor?

| Tür | Açıklama |
|---|---|
| `afterimage_scene` | Ters renkli sahneye bak, siyah-beyaza geçince beyin renklendirir (8 farklı sahne) |
| `afterimage_flag` | Ters renkli bayrak, beyaz ekranda gerçek bayrak belirir (40 ülke) |
| `spiral` | Dönen spirale bak, sonra durağan resim hareket ediyor gibi görünür |
| `troxler` | Bulanık renkler gözünün önünde kaybolur |
| `lilac` | Lilac chaser: renkli noktalar kaybolur, olmayan bir nokta döner |
| `mib` | Dönen desende sarı noktalar kaybolur |
| `grid` | "Siyah noktaları say" (hiç yok) |

Her videoda sahne, renkler, süreler, yazılar ve müzik rastgele seçilir. Son birkaç videoda kullanılan
tür, sahne ya da bayrak tekrar edilmez. Her video "neden oluyor?" açıklamasıyla biter. Bu, YouTube'un
"seri üretim içerik" kuralına karşı önlem olarak eklendi.

## Kurulum ve kontrol: Brain Glitch Panel

Her şey repodaki `index.html` paneli üzerinden yapılır (GitHub Pages'te açılır, telefona uygulama gibi eklenir):

1. GitHub'da **public** bir repo aç (ör. `brain-glitch`), `index.html` dosyasını yükle.
2. Repo → Settings → Pages → Branch: `main` / `(root)` → Save.
3. `https://KULLANICI.github.io/brain-glitch/` adresini aç; panel gerisini adım adım yaptırır:
   GitHub anahtarı → botu yükle → Buffer anahtarı → bağlantı testi → test videosu → yayına al.

Panelden: son videoyu izleme, şimdi paylaş, test videosu, duraklat/başlat, paylaşım saatleri,
platformlar, illüzyon türleri, Buffer anahtarı, geçmiş ve hatalar, bot/panel güncelleme.

Teknik: ayarlar `config.json`'da, saatler `.github/workflows/autopost.yml` içindeki
`BG-SCHEDULE` bloğunda (UTC). Geçmiş, son video ve bağlantı testi sonucu `data` dalında tutulur
(her çalıştırmada tek commit olarak yeniden yazılır, eski videolar birikmez).

## Yerelde deneme

```bash
pip install -r requirements.txt     # ffmpeg de kurulu olmalı
python make_video.py --kind afterimage_flag --out test
DRY_RUN=1 python run.py
BUFFER_API_KEY=... python post_buffer.py --check
```

Yazı tipi: Poppins (SIL Open Font License, `fonts/OFL.txt`). Görseller ve müzik tamamen kodla üretilir, telif sorunu yoktur.
