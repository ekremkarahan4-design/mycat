# My Cat · Karakter kartları

Her karakter bir JSON kartından üretilir. `uret.py` kartı okur, gövdeyi heykel gibi oluşturur, Blender ile yumuşatıp gölgelendirir, iskelet bağlar ve oyunun kullandığı `karakterler.js` dosyasını yazar.

![Hayvanlar](onizleme/hayvanlar.png)

![İnsanlar](onizleme/insanlar.png)

| Kart | Ad | Tür | Kişilik | Blender dosyası |
|---|---|---|---|---|
| [cat](kartlar/cat.json) | Pamuk | Van kedisi | Meraklı, cesur, yüzmeyi sever | [cat.blend](blend/cat.blend) |
| [cat2](kartlar/cat2.json) | Tarçın | Sarı tekir | Obur, neşeli | [cat2.blend](blend/cat2.blend) |
| [cat3](kartlar/cat3.json) | Duman | Gri tekir | Sakin, akıllı | [cat3.blend](blend/cat3.blend) |
| [cat4](kartlar/cat4.json) | Zeytin | Siyah sokak kedisi | Gizemli, hızlı | [cat4.blend](blend/cat4.blend) |
| [fox](kartlar/fox.json) | Fino | Kızıl tilki | Kurnaz, şakacı | [fox.blend](blend/fox.blend) |
| [insan_cocuk](kartlar/insan_cocuk.json) | Ela ve Efe | Çocuk | Meraklı, yardımsever | [insan_cocuk.blend](blend/insan_cocuk.blend) |
| [insan_yetiskin](kartlar/insan_yetiskin.json) | İstanbullular | Yetişkin | Fırıncı, eczacı, öğretmen, turist… | [insan_yetiskin.blend](blend/insan_yetiskin.blend) |
| [kopek](kartlar/kopek.json) | Karamel | Golden Retriever | Kaybolur ama hep geri döner | [kopek.blend](blend/kopek.blend) |
| [lion](kartlar/lion.json) | Leo | Aslan | Gururlu, koruyucu | [lion.blend](blend/lion.blend) |
| [panda](kartlar/panda.json) | Bambu | Dev panda yavrusu | Tembel ama çok güçlü | [panda.blend](blend/panda.blend) |
| [penguin](kartlar/penguin.json) | Pengo | İmparator penguen | Beyefendi, dansçı | [penguin.blend](blend/penguin.blend) |
| [rabbit](kartlar/rabbit.json) | Zıpzıp | Yaban tavşanı | Çevik, heyecanlı | [rabbit.blend](blend/rabbit.blend) |

## Yeni karakter üretmek

1. `kartlar/` içindeki bir JSON dosyasını kopyala; adını, renklerini ve ölçülerini değiştir.
2. `pip install bpy numpy scikit-image` ile araçları kur.
3. `cd karakterler && python3 uret.py` çalıştır. `karakterler.js` yenilenir.

`blend/` içindeki dosyalar Blender ile açılıp incelenebilir. Blender içinde yapılan elle değişiklikler oyuna kendiliğinden geçmez; oyun `uret.py` çıktısını kullanır.
