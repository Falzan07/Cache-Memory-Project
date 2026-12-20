"""Uji fungsional cache. Jalankan: python test_cache.py -v"""
import csv
import os
import unittest
from cache_sim import (Cache, CACHE_BYTES, BLOCK_SIZE, TOTAL_BLOCKS, make_baseline, make_intermediate,
                       make_proposed, make_4way, run_experiment, cost_table, classify_3c, run_3c, WORKLOADS)
from eksperimen_victim_size import run_sweep, run_alternatif

BASE = os.path.dirname(os.path.abspath(__file__))


def baca_csv(rel):
    with open(os.path.join(BASE, rel), encoding="utf-8") as f:
        return list(csv.DictReader(f))


def sama(rows_baru, rows_csv):
    if len(rows_baru) != len(rows_csv):
        return False
    return all(str(v) == o[k] for n, o in zip(rows_baru, rows_csv) for k, v in n.items())


class TestCache(unittest.TestCase):

    def test_01_cold_miss_lalu_hit(self):
        c = make_baseline()
        self.assertEqual(c.access(0), "miss")
        self.assertEqual(c.access(0), "hit")

    def test_02_spatial_locality_offset_berbeda_satu_blok(self):
        c = make_baseline()
        c.access(0)
        for off in (4, 8, BLOCK_SIZE - 1):          # kasus batas: byte terakhir blok
            self.assertEqual(c.access(off), "hit")
        self.assertEqual(c.access(BLOCK_SIZE), "miss")   # blok berikutnya

    def test_03_direct_mapped_konflik(self):
        c = make_baseline()
        a, b = 0, CACHE_BYTES                        # index sama, tag beda
        c.access(a); c.access(b)
        self.assertEqual(c.access(a), "miss")        # a sudah terusir

    def test_04_two_way_menghindari_konflik_dua_blok(self):
        c = make_intermediate()
        a, b = 0, CACHE_BYTES
        c.access(a); c.access(b)
        self.assertEqual(c.access(a), "hit")
        self.assertEqual(c.access(b), "hit")

    def test_05_urutan_lru(self):
        c = make_intermediate()
        a, b, d = 0, CACHE_BYTES, 2 * CACHE_BYTES    # tiga blok, satu set
        c.access(a); c.access(b)
        c.access(a)                                  # a terbaru, b menjadi LRU
        c.access(d)                                  # d mengusir b
        self.assertEqual(c.access(a), "hit")
        self.assertEqual(c.access(b), "miss")

    def test_06_victim_buffer_swap_penuh(self):
        c = make_proposed()
        a, b, d = 0, CACHE_BYTES, 2 * CACHE_BYTES
        blk = lambda x: x >> c.offset_bits
        c.access(a); c.access(b); c.access(d)          # d mengusir a (LRU) ke victim buffer
        self.assertEqual(list(c.victim), [blk(a)])
        self.assertEqual(c.access(a), "victim_hit")    # a naik, korban LRU (b) turun
        self.assertNotIn(blk(a), c.victim)             # a keluar dari victim buffer
        self.assertIn(blk(b), c.victim)                # b kini ada di victim buffer
        self.assertEqual(c.access(a), "hit")           # a kini hit di cache utama
        self.assertEqual(c.access(b), "victim_hit")    # b dapat diselamatkan lagi

    def test_07_victim_buffer_penuh_fifo(self):
        c = Cache("uji", ways=1, victim_entries=2)
        blk = lambda i: (i * CACHE_BYTES) >> c.offset_bits
        for i in range(4):
            c.access(i * CACHE_BYTES)                  # semua index 0; b0 terbuang dari victim
        self.assertEqual(list(c.victim), [blk(1), blk(2)])
        self.assertEqual(c.access(2 * CACHE_BYTES), "victim_hit")   # blok lain masih ada
        self.assertEqual(c.access(0), "miss")                       # b0 sudah terbuang

    def test_08_alamat_batas_atas_dan_bawah(self):
        c = make_baseline()
        self.assertEqual(c.access(0), "miss")
        self.assertEqual(c.access(2**32 - 1), "miss")   # alamat valid terbesar
        self.assertEqual(c.access(2**32 - 1), "hit")

    def test_09_input_tidak_valid(self):
        c = make_baseline()
        with self.assertRaises(ValueError):
            c.access(-1)
        with self.assertRaises(ValueError):
            c.access(2**32)
        with self.assertRaises(TypeError):
            c.access("abc")

    def test_10_konfigurasi_tidak_valid(self):
        with self.assertRaises(ValueError):
            Cache("x", total_blocks=48)              # bukan pangkat 2
        with self.assertRaises(ValueError):
            Cache("x", total_blocks=4, ways=8)       # ways > blok

    def test_11_konsistensi_statistik(self):
        c = make_proposed()
        for i in range(500):
            c.access((i * 36) % 5000)
        self.assertEqual(c.accesses, c.hits + c.victim_hits + c.misses)

    # ---- uji konsistensi spesifikasi, dokumen, dan hasil (menjawab peer review) ----
    def test_12_ukuran_blok_konsisten_kode_dan_readme(self):
        self.assertEqual(BLOCK_SIZE, 16)
        self.assertEqual(TOTAL_BLOCKS, 64)
        for c in (make_baseline(), make_intermediate(), make_proposed()):
            self.assertEqual(c.block_size, 16)
        with open(os.path.join(BASE, "README.md"), encoding="utf-8") as f:
            readme = f.read()
        self.assertIn("blok 16 byte", readme)
        self.assertNotIn("32 byte", readme)

    def test_13_csv_eksperimen_sama_dengan_hasil_program(self):
        self.assertTrue(sama(run_experiment(), baca_csv("results/hasil_eksperimen.csv")))

    def test_14_csv_victim_size_sama_dengan_hasil_program(self):
        self.assertTrue(sama(run_sweep(), baca_csv("results/hasil_victim_size.csv")))

    def test_15_rincian_biaya_konsisten(self):  # diperbarui: bit FIFO
        rows = cost_table()
        for r in rows:
            jumlah = r["bit_tag_utama"] + r["bit_valid"] + r["bit_lru"] + r["bit_victim"] + r["bit_fifo"]
            self.assertEqual(jumlah, r["bit_metadata_total"])
        self.assertEqual([r["bit_metadata_total"] for r in rows], [1472, 1568, 1686])
        self.assertTrue(sama(rows, baca_csv("results/model_biaya.csv")))

    def test_16_file_pendukung_yang_disebut_readme_tersedia(self):
        for rel in ("diagram_blok.svg", "eksperimen_victim_size.py", "results/hasil_eksperimen.csv",
                    "results/hasil_victim_size.csv", "results/model_biaya.csv",
                    "results/klasifikasi_3c.csv", "results/hasil_alternatif_4way.csv", "docs/proposal.md",
                    "docs/logbook.md", "docs/peer_review.md", "docs/penggunaan_ai.md"):
            self.assertTrue(os.path.exists(os.path.join(BASE, rel)), rel)

    # ---- uji tambahan dari peer review (reviewer 2) ----
    def test_17_access_bool_dan_float_ditolak(self):
        c = make_baseline()
        with self.assertRaises(TypeError):
            c.access(True)
        with self.assertRaises(TypeError):
            c.access(1.5)
        self.assertEqual(c.accesses, 0)               # akses tidak valid tidak mengubah statistik

    def test_18_reset_mengosongkan_semua_keadaan(self):
        c = make_proposed()
        for a in (0, CACHE_BYTES, 2 * CACHE_BYTES, 0):
            c.access(a)
        c.reset()
        self.assertEqual((c.accesses, c.hits, c.victim_hits, c.misses, c.cycles), (0, 0, 0, 0, 0))
        self.assertEqual(len(c.victim), 0)
        self.assertTrue(all(len(s) == 0 for s in c.sets))
        self.assertEqual(c.access(0), "miss")

    def test_19_validasi_konfigurasi_tambahan(self):
        with self.assertRaises(TypeError):
            Cache("x", victim_entries=True)
        with self.assertRaises(TypeError):
            Cache("x", victim_entries=2.0)
        with self.assertRaises(ValueError):
            Cache("x", victim_entries=-1)
        with self.assertRaises(ValueError):
            Cache("x", ways=True)                     # bool bukan pangkat 2 yang sah
        with self.assertRaises(ValueError):
            Cache("x", addr_bits=10)                  # tag_bits = 10 - 6 - 4 = 0
        self.assertEqual(Cache("x", addr_bits=11).tag_bits, 1)   # batas terkecil yang sah

    def test_20_bit_penunjuk_fifo(self):
        ekspektasi = {0: 0, 1: 0, 2: 1, 4: 2, 8: 3}
        for n, bits in ekspektasi.items():
            self.assertEqual(Cache("x", ways=2, victim_entries=n).cost()["bit_fifo"], bits)

    def test_21_klasifikasi_3c(self):
        for r in run_3c():
            self.assertEqual(r["miss_total"], r["compulsory"] + r["capacity"] + r["conflict"])
        hasil = {(r["workload"], r["desain"][:6]): r for r in run_3c()}
        b3 = hasil[("konflik-3blok", "Baseli")]
        self.assertEqual((b3["compulsory"], b3["conflict"]), (3, 2997))
        u3 = hasil[("konflik-3blok", "Usulan")]
        self.assertEqual((u3["compulsory"], u3["conflict"], u3["victim_hit"]), (3, 0, 2997))
        seq = hasil[("sekuensial", "Baseli")]
        self.assertEqual((seq["compulsory"], seq["capacity"], seq["conflict"]), (1024, 0, 0))
        self.assertTrue(sama(run_3c(), baca_csv("results/klasifikasi_3c.csv")))

    def test_22_pembanding_4way_dan_csv(self):
        c = make_4way()
        for a in WORKLOADS["konflik-3blok"]():
            c.access(a)
        self.assertGreater(c.hit_rate, 0.99)           # 3 blok muat pada 4 way
        self.assertTrue(sama(run_alternatif(), baca_csv("results/hasil_alternatif_4way.csv")))


if __name__ == "__main__":
    unittest.main()
