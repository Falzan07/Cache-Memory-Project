# Proposal (1 halaman)

**Judul project:** Perancangan dan Simulasi Cache 2-Way LRU dengan Victim Buffer untuk Mengurangi Conflict Miss
**Anggota/NPM:** 1. ____________ (Architecture designer)  2. ____________ (Simulation engineer)  3. ____________ (Performance analyst)

| Komponen | Isian kelompok |
|---|---|
| Workload, masalah dan desain awal | Pola akses memori: sekuensial, acak, dan konflik (2 dan 3 blok pada set yang sama). Masalah: cache direct-mapped (64 blok x 16 B) mengalami conflict miss saat beberapa blok aktif berbagi index. Desain awal: direct-mapped. |
| Asumsi awal dan bukti yang dibutuhkan | Asumsi: menaikkan asosiatifitas ke 2-way cukup untuk mengatasi konflik. Bukti: hit rate dan AMAT model pada tiga workload atau lebih, dengan cache kosong sebagai kondisi awal. |
| Spesifikasi, diagram blok dan simulator | Input: urutan alamat byte 32-bit (baca saja). Output: hit, victim hit, atau miss per akses, plus statistik. Simulator: Python (`cache_sim.py`). Diagram: `diagram_blok.svg`. |
| Dua alternatif desain dan pilihan awal | A: 2-way set associative LRU. B: 2-way LRU + victim buffer 4 entri. Pilihan awal: B, karena A tidak menolong ketika blok yang berebut lebih banyak dari jumlah way. |
| Kontribusi inovasi dan metrik kinerja | Kontribusi: victim buffer pada cache 2-way dengan mekanisme tukar (swap). Metrik: hit rate, AMAT (siklus model relatif), bit metadata, dan jumlah pembanding tag. |
