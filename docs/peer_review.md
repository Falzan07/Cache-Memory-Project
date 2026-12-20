# Peer Review dan Revisi

## Reviewer (dua mahasiswa di luar kelompok)
| Reviewer | NPM | Tanggal | Skor | Bukti |
|---|---|---|---|---|
| R1. Ardi Nugrahanto (Informatika) | (isi) | 19 Des 2026 | 27/30 | `bukti_peer_review/LEMBAR_PEER_REVIEW_R1_Ardi_Nugrahanto.docx` |
| R2. Afsha Dwi Saputra (Informatika) | (isi) | 19 Des 2026 | 27/30 | `bukti_peer_review/LEMBAR_PEER_REVIEW_R2_Afsha_Dwi_Saputra.docx` |

Skor R1: diagram 4, perbedaan DM vs 2-way 5, alur 5, implementasi 4, hasil uji 4, perbandingan 5.
Skor R2: diagram 3, perbedaan 5, alur 5, implementasi 5, hasil uji 4, perbandingan 5.

## Umpan balik dan tindak lanjut
| No | Reviewer | Temuan | Tindak lanjut | Bukti |
|---|---|---|---|---|
| 1 | R1 | Ukuran blok README (16 B) berbeda dari kode (32 B); CSV tidak sama dengan hasil program | Pada versi final semuanya 16 B dan CSV identik dengan hasil program; R2 juga menjalankan ulang dan menemukan hasil identik. Selisih yang dilaporkan R1 tidak dapat kami reproduksi (kemungkinan salinan berbeda versi; perlu dikonfirmasi ke R1). Dicegah dengan uji otomatis. | `test_12`, `test_13`, `test_14` |
| 2 | R1 | Diagram blok dan eksperimen victim buffer tidak ada di ZIP | Disertakan dan keberadaannya diuji. | `diagram_blok.svg`, `test_16` |
| 3 | R1 | Dasar biaya relatif kurang jelas | Rumus, contoh hitung, dan tabel rincian. | README "Model biaya relatif", `results/model_biaya.csv`, `test_15` |
| 4 | R1, R2 | Bandingkan beberapa ukuran victim buffer | Sweep 0, 1, 2, 4, 8 entri. | `results/hasil_victim_size.csv` |
| 5 | R2 | `victim_entries` belum divalidasi tipenya; `tag_bits` bisa nol atau negatif | Validasi ditambahkan. | `cache_sim.py`, `test_19` |
| 6 | R2 | Biaya victim buffer belum memuat bit penunjuk FIFO; LRU eksak vs PLRU belum dicatat | `bit_fifo` ditambahkan (Usulan 1684 menjadi 1686 bit); catatan LRU eksak vs PLRU. | `test_15`, `test_20` |
| 7 | R2 | `test_06` dan `test_07` belum menguji swap dan eviksi FIFO penuh | Uji diperketat. | `test_cache.py` |
| 8 | R2 | Belum ada uji `access(True)` dan `reset()` | Uji ditambahkan. | `test_17`, `test_18` |
| 9 | R2 | Tambahkan klasifikasi 3C | Diimplementasikan. | `results/klasifikasi_3c.csv`, `test_21` |
| 10 | R2 | Bandingkan dengan 4-way LRU tanpa victim buffer | Dilakukan. | `results/hasil_alternatif_4way.csv`, `test_22` |
| 11 | R2 | Kebijakan tulis, workload stride/trace, argparse (opsional) | **Belum dikerjakan**; dicatat sebagai pengembangan lanjut. | README |

## Revisi desain
- **Aspek yang direvisi:** model biaya desain usulan, validasi dan pengujian, serta kesimpulan trade-off.
- **Sebelum:** ukuran victim buffer 4 entri dipilih tanpa pengujian; biaya tidak memuat penunjuk FIFO (1684 bit); tidak ada pembanding dengan menaikkan asosiatifitas; jenis miss tidak dipisahkan.
- **Sesudah:**
  - Biaya usulan menjadi **1686 bit** (ditambah penunjuk FIFO 2 bit).
  - Sweep: 1 entri cukup untuk konflik 3 blok; 1 sampai 2 entri membuat AMAT acak lebih buruk (11,348 dan 11,184 vs 11,036); 4 entri adalah ukuran terkecil yang lebih baik (10,846). Ukuran **4 dipertahankan**.
  - Klasifikasi 3C: pada konflik 3 blok seluruh 2997 miss non-compulsory adalah conflict miss dan semuanya diselamatkan victim buffer.
  - Pembanding 4-way LRU: untuk konflik murni 4-way **lebih baik** (AMAT 1,020 vs 3,019, pembanding 4 vs 6), sedangkan victim buffer unggul pada workload acak (hit rate 53,46% vs 49,78%). **Kesimpulan diubah**: victim buffer bernilai untuk pola campuran, bukan pilihan terbaik untuk konflik murni.
- **Catatan jujur:** struktur desain usulan tidak berubah; yang berubah adalah model biaya, dasar pemilihan parameter, pengujian, dan kesimpulan.
- **Commit terkait:** (isi tautan commit setelah diunggah ke GitHub)
