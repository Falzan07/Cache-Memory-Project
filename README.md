# Simulasi Cache: Direct-Mapped vs 2-Way LRU + Victim Buffer

Project Akhir Organisasi dan Arsitektur Komputer, Informatika, Universitas Bengkulu.

## Cara menjalankan (Python 3.8+, tanpa library tambahan)

```
python test_cache.py -v     # 22 uji (11 fungsional awal, 5 konsistensi spesifikasi/CSV/file, 6 tambahan dari peer review)
python cache_sim.py         # eksperimen utama, hasil ke results/hasil_eksperimen.csv
python eksperimen_victim_size.py   # sensitivitas ukuran victim buffer, hasil ke results/hasil_victim_size.csv

Perintah `python cache_sim.py` juga menulis `results/model_biaya.csv` (rincian biaya relatif).
```

## Workload, masalah, dan asumsi
Masalah: cache direct-mapped mengalami *conflict miss* ketika beberapa blok aktif memakai index yang sama.
Asumsi awal yang diuji: "menaikkan asosiatifitas ke 2-way sudah cukup mengatasi konflik."

Asumsi model: simulasi fungsional tingkat blok, baca saja, alamat byte 32-bit, blok 16 byte, kapasitas 64 blok (1 KB).
Siklus adalah **model relatif**, bukan waktu fisik: hit utama 1, hit victim 3, miss 1 (+1 cek victim) + 20 penalti.

## Desain
| Desain | Organisasi |
|---|---|
| Baseline | Direct-mapped, 64 set x 1 way |
| Antara (ablasi) | 2-way set associative, 32 set, LRU |
| **Usulan** | 2-way LRU + **victim buffer 4 entri** (fully associative, FIFO) |

Kontribusi orisinal: victim buffer pada cache 2-way, dengan mekanisme tukar (*swap*) saat hit di victim buffer.

Diagram blok gambar: `diagram_blok.svg`. Ringkasan alur:

```
Alamat -> [tag | index | offset]
             |
        Cache utama (set index, 2 way, LRU)
          hit  -> data (1 siklus)
          miss -> Victim Buffer (4 entri, cari block address)
                    hit  -> tukar dengan korban LRU set (3 siklus)
                    miss -> ambil dari memori (22 siklus), korban LRU masuk victim buffer
```

## Workload (4, semuanya dari cache kosong)
1. **sekuensial**: 4096 akses per word.
2. **acak**: 5000 akses, area 2 KB, seed 42.
3. **konflik-2blok**: dua blok bergantian pada set yang sama.
4. **konflik-3blok**: tiga blok berputar pada set yang sama.

## Hasil (dari `python cache_sim.py`)
| Workload | Desain | Hit rate % | AMAT model | Bit metadata | Pembanding |
|---|---|---|---|---|---|
| sekuensial | Baseline | 75.00 | 6.000 | 1472 | 1 |
| sekuensial | 2-way LRU | 75.00 | 6.000 | 1568 | 2 |
| sekuensial | Usulan | 75.00 | 6.250 | 1686 | 6 |
| acak | Baseline | 49.42 | 11.116 | 1472 | 1 |
| acak | 2-way LRU | 49.82 | 11.036 | 1568 | 2 |
| acak | Usulan | 53.46 | 10.846 | 1686 | 6 |
| konflik-2blok | Baseline | 0.00 | 21.000 | 1472 | 1 |
| konflik-2blok | 2-way LRU | 99.90 | 1.020 | 1568 | 2 |
| konflik-2blok | Usulan | 99.90 | 1.021 | 1686 | 6 |
| konflik-3blok | Baseline | 0.00 | 21.000 | 1472 | 1 |
| konflik-3blok | 2-way LRU | 0.00 | 21.000 | 1568 | 2 |
| konflik-3blok | Usulan | 99.90 | 3.019 | 1686 | 6 |

## Analisis trade-off
- Pada workload sekuensial, tidak ada keuntungan; usulan malah sedikit lebih lambat (AMAT 6.250 vs 6.000) karena setiap miss membayar 1 siklus pengecekan victim buffer.
- 2-way saja sudah menyelesaikan konflik 2 blok, tetapi gagal total pada konflik 3 blok (0%). Asumsi awal terbantahkan.
- Victim buffer menyelamatkan konflik 3 blok (0% menjadi 99.90%) dan menaikkan hit rate acak sekitar 4 poin dibanding baseline.
- Biaya: bit metadata naik sekitar 14,5% dari baseline (1472 menjadi 1686) dan pembanding naik dari 1 menjadi 6.
- Keterbatasan: workload sintetis, tanpa kebijakan tulis, dan siklus hanyalah model tanpa validasi perangkat keras.

## Model biaya relatif
Biaya dihitung dalam **bit metadata** (di luar bit data, yang sama pada semua desain: 64 blok x 16 B = 8192 bit) dan
**jumlah pembanding tag**. Ini ukuran relatif, bukan luas silikon atau waktu fisik.

| Komponen | Rumus |
|---|---|
| Tag utama | `total_blok x tag_bits`, dengan `tag_bits = 32 - index_bits - 4` |
| Valid | `total_blok x 1` |
| LRU | `jumlah_set x ceil(log2(way!))`: 1 bit per set untuk 2-way, 0 untuk direct-mapped |
| Victim buffer | `entri x (32 - 4 + 1)`: alamat blok penuh (28 bit) + 1 bit valid, karena fully associative |
| Penunjuk FIFO | `ceil(log2(entri))` bila entri > 1, selain itu 0 (penunjuk kepala antrean victim buffer melingkar) |
| Pembanding tag | `way + entri victim buffer` |

Catatan: komponen LRU memakai **LRU eksak**. Untuk 2-way hasilnya 1 bit per set, sama dengan tree-PLRU. Untuk 4-way,
LRU eksak butuh 5 bit per set, sedangkan tree-PLRU hanya 3 bit, sehingga biaya 4-way pada model ini sedikit terlalu tinggi
(konservatif terhadap 4-way).

Contoh perhitungan (`results/model_biaya.csv`):

| Desain | Tag | Valid | LRU | Victim | FIFO | Total bit | Pembanding | % dari bit data |
|---|--:|--:|--:|--:|--:|--:|--:|--:|
| Baseline (64 set x 1 way, tag 22 bit) | 1408 | 64 | 0 | 0 | 0 | 1472 | 1 | 17,97 |
| 2-way LRU (32 set, tag 23 bit) | 1472 | 64 | 32 | 0 | 0 | 1568 | 2 | 19,14 |
| Usulan (2-way + victim 4 entri) | 1472 | 64 | 32 | 116 | 2 | 1686 | 6 | 20,58 |

## Pemilihan ukuran victim buffer (hasil sensitivitas)
`python eksperimen_victim_size.py` menguji 0, 1, 2, 4, dan 8 entri pada keempat workload. Cuplikan yang menentukan keputusan:

| Workload | Victim | Hit rate % | AMAT model | Bit metadata | Pembanding |
|---|--:|--:|--:|--:|--:|
| konflik-3blok | 0 | 0,00 | 21,000 | 1568 | 2 |
| konflik-3blok | 1 | 99,90 | 3,019 | 1597 | 3 |
| konflik-3blok | 4 | 99,90 | 3,019 | 1686 | 6 |
| acak | 0 | 49,82 | 11,036 | 1568 | 2 |
| acak | 1 | 50,82 | 11,348 | 1597 | 3 |
| acak | 2 | 51,68 | 11,184 | 1627 | 4 |
| acak | 4 | 53,46 | 10,846 | 1686 | 6 |
| acak | 8 | 56,70 | 10,231 | 1803 | 10 |

Temuan:
- **1 entri sudah cukup** untuk menyelesaikan konflik 3 blok; menambah entri tidak mengubah hasil workload itu.
- Pada workload acak, **1 dan 2 entri menaikkan hit rate tetapi AMAT justru lebih buruk** daripada tanpa victim buffer
  (11,348 dan 11,184 vs 11,036), karena setiap miss membayar 1 siklus pengecekan dan hit di victim buffer memakan 3 siklus.
- **4 entri adalah ukuran terkecil yang diuji yang AMAT-nya mengalahkan desain tanpa victim buffer** pada workload acak (10,846).
- 8 entri lebih baik lagi (10,231) tetapi menambah 117 bit (sekitar 6,9% metadata) dan 4 pembanding dibanding 4 entri.

Keputusan: ukuran **4 entri dipertahankan** sebagai kompromi, kini dengan dasar data, bukan asumsi.
Keterbatasan: workload sintetis, satu seed acak (42), dan siklus hanyalah model relatif.

## Klasifikasi miss 3C
`python cache_sim.py` juga menulis `results/klasifikasi_3c.csv`. Tiap miss digolongkan: **compulsory** (referensi pertama ke blok),
**capacity** (cache fully-associative LRU berkapasitas 64 blok yang sama juga miss), atau **conflict** (selain itu).
Hit di victim buffer bukan miss, jadi tidak masuk ketiganya.

| Workload | Desain | Miss | Compulsory | Capacity | Conflict | Hit victim |
|---|---|--:|--:|--:|--:|--:|
| konflik-3blok | Baseline | 3000 | 3 | 0 | 2997 | 0 |
| konflik-3blok | 2-way LRU | 3000 | 3 | 0 | 2997 | 0 |
| konflik-3blok | Usulan | 3 | 3 | 0 | 0 | 2997 |
| acak | Baseline | 2529 | 128 | 1795 | 606 | 0 |
| acak | 2-way LRU | 2509 | 128 | 1930 | 451 | 0 |
| acak | Usulan | 2327 | 128 | 1867 | 332 | 182 |

- Pada konflik 3 blok, **seluruh 2997 miss non-compulsory adalah conflict miss** dan victim buffer mengubah semuanya menjadi hit.
- Pada workload acak, victim buffer menurunkan conflict miss dari 451 menjadi 332 dibanding 2-way biasa.
- Pada workload sekuensial, 1024 miss seluruhnya compulsory pada ketiga desain, sehingga tidak ada yang bisa diperbaiki oleh pemetaan.
- Catatan: pembanding fully-associative berkapasitas 64 blok, sedangkan desain usulan menyimpan hingga 68 blok (64 + 4 di victim buffer),
  sehingga sebagian capacity miss ikut berkurang (1930 menjadi 1867). Klasifikasi ini relatif terhadap kapasitas cache utama.

## Pembanding: 4-way LRU tanpa victim buffer
`python eksperimen_victim_size.py` juga menulis `results/hasil_alternatif_4way.csv` (kapasitas total sama, 64 blok):

| Workload | Desain | Hit rate % | AMAT model | Bit metadata | Pembanding |
|---|---|--:|--:|--:|--:|
| acak | Usulan (2-way + victim 4) | 53,46 | 10,846 | 1686 | 6 |
| acak | 4-way LRU | 49,78 | 11,044 | 1680 | 4 |
| konflik-3blok | Usulan | 99,90 | 3,019 | 1686 | 6 |
| konflik-3blok | 4-way LRU | 99,90 | 1,020 | 1680 | 4 |
| sekuensial | Usulan | 75,00 | 6,250 | 1686 | 6 |
| sekuensial | 4-way LRU | 75,00 | 6,000 | 1680 | 4 |

Temuan yang jujur:
- Untuk **konflik murni** (jumlah blok berebut tidak melebihi 4), **4-way LRU lebih baik**: hit rate sama, AMAT jauh lebih rendah
  (1,020 vs 3,019), pembanding lebih sedikit (4 vs 6), dan metadata hampir sama (1680 vs 1686). Dengan tree-PLRU, 4-way hanya 1648 bit.
- Keunggulan desain usulan muncul pada workload **acak**: hit rate 53,46% vs 49,78% dan AMAT 10,846 vs 11,044 (sekitar 1,8% lebih rendah),
  karena victim buffer fully-associative menambah kapasitas efektif dan menampung blok dari set mana pun.
- Jadi victim buffer layak untuk pola campuran, tetapi bukan pilihan terbaik untuk konflik murni bila menaikkan asosiatifitas dimungkinkan.
  Keterbatasan: workload sintetis dan satu seed acak.

## Revisi berdasarkan peer review
Dua reviewer di luar kelompok; lembar asli tersimpan di `docs/bukti_peer_review/`.

| Temuan | Tindak lanjut |
|---|---|
| (R1) Ukuran blok README (16 B) tidak sama dengan kode (32 B), CSV berbeda | Pada versi ini kode, README, dan CSV sama-sama 16 B; CSV identik dengan hasil program (R2 juga mengonfirmasi hasil identik). Dicegah lewat `test_12`, `test_13`, `test_14`. |
| (R1) Diagram blok dan eksperimen victim buffer tidak ada | Disertakan dan diuji keberadaannya (`test_16`). |
| (R1) Dasar biaya relatif kurang jelas | Bagian "Model biaya relatif", `results/model_biaya.csv`, `test_15`. |
| (R1, R2) Bandingkan beberapa ukuran victim buffer | Sweep 0, 1, 2, 4, 8 entri; ukuran 4 dipertahankan dengan alasan berbasis data. |
| (R2) `victim_entries` belum divalidasi tipenya; `tag_bits` bisa nol atau negatif | Menolak bool dan float (TypeError), serta `addr_bits` yang membuat `tag_bits < 1` (ValueError); `test_19`. |
| (R2) Biaya victim buffer belum memuat bit penunjuk FIFO; LRU eksak vs PLRU belum dicatat | Ditambah `bit_fifo` (Usulan 1684 menjadi 1686 bit) dan catatan LRU eksak vs tree-PLRU; `test_15`, `test_20`. |
| (R2) `test_06` dan `test_07` belum menguji swap dan eviksi FIFO sepenuhnya | Keduanya diperketat: isi victim buffer, promosi ke cache utama, korban turun, dan blok lain tetap ada. |
| (R2) Belum ada uji `access(True)` dan `reset()` | `test_17` dan `test_18`. |
| (R2) Tambahkan klasifikasi 3C | Bagian "Klasifikasi miss 3C", `results/klasifikasi_3c.csv`, `test_21`. |
| (R2) Bandingkan dengan 4-way LRU tanpa victim buffer | Bagian "Pembanding 4-way LRU", `results/hasil_alternatif_4way.csv`, `test_22`. Temuan: 4-way lebih baik untuk konflik murni. |

Saran R2 yang **belum dikerjakan** (opsional, "jika waktu memungkinkan"): kebijakan tulis (write-through/write-back), workload stride atau trace
eksternal, dan argumen CLI (`argparse`).

## Struktur file
```
cache_sim.py                 model cache dan eksperimen utama
test_cache.py                22 uji: fungsional (termasuk kasus batas), konsistensi, dan tambahan peer review
eksperimen_victim_size.py    sensitivitas ukuran victim buffer
diagram_blok.svg             diagram blok desain usulan
results/                     hasil_eksperimen.csv, hasil_victim_size.csv, hasil_alternatif_4way.csv,
                             klasifikasi_3c.csv, model_biaya.csv, hasil_uji.txt
docs/                        proposal, logbook, peer review dan revisi (+ bukti), dokumentasi AI
```

## Penggunaan AI
Kerangka awal kode dibuat dengan bantuan AI generatif (Claude). Rincian dan verifikasi ada di `docs/penggunaan_ai.md`.
