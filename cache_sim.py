"""
Simulator Cache Memory - Project Akhir Organisasi dan Arsitektur Komputer

Desain yang dibandingkan (total kapasitas sama: 64 blok x 16 byte = 1 KB):
  1. BASELINE : Direct-Mapped (1-way)
  2. ANTARA   : 2-way Set Associative, penggantian LRU (untuk analisis ablasi)
  3. USULAN   : 2-way Set Associative LRU + Victim Buffer 4 entri (kontribusi orisinal)

Asumsi model (batas simulasi):
  - Simulasi fungsional tingkat blok, bukan waktu fisik. Siklus adalah MODEL relatif.
  - Hanya membaca (read-only); kebijakan tulis tidak dimodelkan.
  - Alamat byte 32-bit, ukuran blok 16 byte.
  - Latensi model: hit utama = 1 siklus, hit victim = 3 siklus (cek utama + cek victim + tukar),
    miss = 1 + 1 (cek victim, bila ada) + 20 siklus penalti memori.
"""
import csv
import math
import os
import random
from collections import OrderedDict

ADDR_BITS = 32
BLOCK_SIZE = 16          # byte
TOTAL_BLOCKS = 64        # 64 x 16 B = 1 KB
HIT_TIME = 1
VICTIM_HIT_TIME = 3
VICTIM_PROBE_TIME = 1
MISS_PENALTY = 20


def is_pow2(n):
    return isinstance(n, int) and not isinstance(n, bool) and n > 0 and (n & (n - 1)) == 0


class Cache:
    """Cache set-associative generik. ways=1 berarti direct-mapped."""

    def __init__(self, name, total_blocks=TOTAL_BLOCKS, ways=1,
                 block_size=BLOCK_SIZE, victim_entries=0, addr_bits=ADDR_BITS):
        if not (is_pow2(total_blocks) and is_pow2(ways) and is_pow2(block_size)):
            raise ValueError("total_blocks, ways, block_size harus pangkat 2")
        if ways > total_blocks:
            raise ValueError("ways tidak boleh melebihi total_blocks")
        if not isinstance(victim_entries, int) or isinstance(victim_entries, bool):
            raise TypeError("victim_entries harus bilangan bulat (bukan bool atau float)")
        if victim_entries < 0:
            raise ValueError("victim_entries tidak boleh negatif")
        if not isinstance(addr_bits, int) or isinstance(addr_bits, bool):
            raise TypeError("addr_bits harus bilangan bulat")
        self.name = name
        self.total_blocks = total_blocks
        self.ways = ways
        self.block_size = block_size
        self.victim_entries = victim_entries
        self.addr_bits = addr_bits
        self.num_sets = total_blocks // ways
        self.offset_bits = int(math.log2(block_size))
        self.index_bits = int(math.log2(self.num_sets))
        self.tag_bits = addr_bits - self.index_bits - self.offset_bits
        if self.tag_bits < 1:
            raise ValueError("addr_bits terlalu kecil: tag_bits harus minimal 1 "
                             "(addr_bits > index_bits + offset_bits)")
        self.reset()

    def reset(self):
        # setiap set: OrderedDict tag -> True; urutan pertama = paling lama tak dipakai (LRU)
        self.sets = [OrderedDict() for _ in range(self.num_sets)]
        self.victim = OrderedDict()   # block_address -> True (urutan pertama = tertua)
        self.accesses = 0
        self.hits = 0
        self.victim_hits = 0
        self.misses = 0
        self.cycles = 0

    # ---------------------------------------------------------------- akses
    def access(self, addr):
        """Memproses satu akses baca. Mengembalikan 'hit', 'victim_hit', atau 'miss'."""
        if not isinstance(addr, int) or isinstance(addr, bool):
            raise TypeError("alamat harus bilangan bulat")
        if addr < 0 or addr >= (1 << self.addr_bits):
            raise ValueError("alamat di luar rentang %d bit" % self.addr_bits)

        block_addr = addr >> self.offset_bits
        index = block_addr % self.num_sets
        tag = block_addr // self.num_sets
        s = self.sets[index]
        self.accesses += 1

        if tag in s:                                   # hit di cache utama
            s.move_to_end(tag)
            self.hits += 1
            self.cycles += HIT_TIME
            return "hit"

        if self.victim_entries and block_addr in self.victim:   # hit di victim buffer
            del self.victim[block_addr]
            self._install(s, index, tag)               # tukar: blok naik, korban turun
            self.victim_hits += 1
            self.cycles += VICTIM_HIT_TIME
            return "victim_hit"

        self.misses += 1                               # miss: ambil dari memori
        self._install(s, index, tag)
        self.cycles += HIT_TIME + MISS_PENALTY + (VICTIM_PROBE_TIME if self.victim_entries else 0)
        return "miss"

    def _install(self, s, index, tag):
        if len(s) >= self.ways:
            old_tag, _ = s.popitem(last=False)         # korban LRU
            if self.victim_entries:
                self._push_victim(old_tag * self.num_sets + index)
        s[tag] = True

    def _push_victim(self, block_addr):
        if len(self.victim) >= self.victim_entries:
            self.victim.popitem(last=False)            # buang yang tertua (FIFO)
        self.victim[block_addr] = True

    # ---------------------------------------------------------------- metrik
    @property
    def hit_rate(self):
        return (self.hits + self.victim_hits) / self.accesses if self.accesses else 0.0

    @property
    def main_hit_rate(self):
        return self.hits / self.accesses if self.accesses else 0.0

    @property
    def amat(self):
        return self.cycles / self.accesses if self.accesses else 0.0

    def cost(self):
        """Biaya relatif (bit metadata dan pembanding), di luar bit data yang sama untuk semua desain.

        Model biaya (semua dalam bit, per cache):
          bit_tag_utama = total_blocks x tag_bits          tag_bits = addr_bits - index_bits - offset_bits
          bit_valid     = total_blocks x 1                 satu bit valid per blok
          bit_lru       = num_sets x ceil(log2(ways!))     1 bit per set untuk 2-way, 0 untuk direct-mapped
          bit_victim    = victim_entries x (addr_bits - offset_bits + 1)
                          (victim buffer fully associative: menyimpan alamat blok penuh + 1 bit valid)
          bit_fifo      = ceil(log2(victim_entries)) bila entri > 1, selain itu 0
                          (penunjuk kepala antrean FIFO pada victim buffer melingkar)
          bit_metadata  = jumlah kelimanya

        Catatan: bit_lru memakai LRU eksak. Untuk 2-way hasilnya 1 bit/set, sama dengan tree-PLRU.
        Untuk 4-way, LRU eksak = 5 bit/set, sedangkan tree-PLRU hanya 3 bit/set, sehingga biaya
        4-way pada model ini sedikit terlalu tinggi (konservatif).
          pembanding_tag = ways + victim_entries           jumlah pembanding tag yang bekerja paralel
        """
        lru_bits_per_set = math.ceil(math.log2(math.factorial(self.ways))) if self.ways > 1 else 0
        bit_tag = self.total_blocks * self.tag_bits
        bit_valid = self.total_blocks
        bit_lru = self.num_sets * lru_bits_per_set
        bit_victim = self.victim_entries * ((self.addr_bits - self.offset_bits) + 1)
        bit_fifo = math.ceil(math.log2(self.victim_entries)) if self.victim_entries > 1 else 0
        return {
            "bit_metadata": bit_tag + bit_valid + bit_lru + bit_victim + bit_fifo,
            "pembanding_tag": self.ways + self.victim_entries,
            "bit_tag_utama": bit_tag,
            "bit_valid": bit_valid,
            "bit_lru": bit_lru,
            "bit_victim": bit_victim,
            "bit_fifo": bit_fifo,
        }


# -------------------------------------------------------------------- desain
def make_baseline():
    return Cache("Baseline: Direct-Mapped", ways=1)


def make_intermediate():
    return Cache("Antara: 2-way LRU", ways=2)


def make_proposed():
    return Cache("Usulan: 2-way LRU + Victim Buffer(4)", ways=2, victim_entries=4)


def make_4way():
    """Alternatif pembanding (bukan bagian DESIGNS): 4-way LRU tanpa victim buffer."""
    return Cache("Alternatif: 4-way LRU", ways=4)


# ------------------------------------------------------------------ workload
CACHE_BYTES = TOTAL_BLOCKS * BLOCK_SIZE   # 1024


def wl_sequential(n=4096):
    """Akses sekuensial per word (4 byte): menguji lokalitas spasial."""
    return [i * 4 for i in range(n)]


def wl_random(n=5000, region=2048, seed=42):
    """Akses acak (seed tetap) dalam area 2 KB = 2x kapasitas cache."""
    rng = random.Random(seed)
    return [rng.randrange(0, region, 4) for _ in range(n)]


def wl_pingpong(n=2000):
    """Dua blok bergantian yang jatuh di set yang sama (konflik 2 blok)."""
    return [(i % 2) * CACHE_BYTES for i in range(n)]


def wl_cyclic3(n=3000):
    """Tiga blok berputar yang jatuh di set yang sama (konflik 3 blok > 2 way)."""
    return [(i % 3) * CACHE_BYTES for i in range(n)]


WORKLOADS = {
    "sekuensial": wl_sequential,
    "acak": wl_random,
    "konflik-2blok": wl_pingpong,
    "konflik-3blok": wl_cyclic3,
}
DESIGNS = [make_baseline, make_intermediate, make_proposed]


def classify_3c(cache, trace):
    """Klasifikasi miss 3C untuk satu desain pada satu workload (cache dimulai kosong).

    compulsory : referensi pertama ke blok tersebut.
    capacity   : bukan pertama, dan cache fully-associative LRU berkapasitas sama juga miss.
    conflict   : bukan pertama, tetapi cache fully-associative LRU berkapasitas sama hit.
    Hit di victim buffer bukan miss, sehingga tidak dihitung pada ketiganya.
    """
    cache.reset()
    shadow = OrderedDict()
    seen = set()
    comp = cap = conf = 0
    for a in trace:
        block = a >> cache.offset_bits
        shadow_hit = block in shadow
        if shadow_hit:
            shadow.move_to_end(block)
        else:
            shadow[block] = True
            if len(shadow) > cache.total_blocks:
                shadow.popitem(last=False)
        first = block not in seen
        seen.add(block)
        if cache.access(a) == "miss":
            if first:
                comp += 1
            elif not shadow_hit:
                cap += 1
            else:
                conf += 1
    return {"akses": cache.accesses, "miss_total": cache.misses, "victim_hit": cache.victim_hits,
            "compulsory": comp, "capacity": cap, "conflict": conf}


def run_3c():
    rows = []
    for wl_name, wl_fn in WORKLOADS.items():
        trace = wl_fn()
        for factory in DESIGNS:
            c = factory()
            r = classify_3c(c, trace)
            row = {"workload": wl_name, "desain": c.name}
            row.update(r)
            rows.append(row)
    return rows


def run_experiment():
    rows = []
    for wl_name, wl_fn in WORKLOADS.items():
        trace = wl_fn()
        for factory in DESIGNS:
            c = factory()                     # kondisi awal terkontrol: cache kosong
            for a in trace:
                c.access(a)
            cost = c.cost()
            rows.append({
                "workload": wl_name,
                "desain": c.name,
                "akses": c.accesses,
                "hit_utama": c.hits,
                "hit_victim": c.victim_hits,
                "miss": c.misses,
                "hit_rate_%": round(100 * c.hit_rate, 2),
                "AMAT_siklus_model": round(c.amat, 3),
                "bit_metadata": cost["bit_metadata"],
                "pembanding_tag": cost["pembanding_tag"],
            })
    return rows


def cost_table():
    """Rincian biaya relatif tiap desain (dasar perhitungan kolom bit_metadata)."""
    rows = []
    for factory in DESIGNS:
        c = factory()
        k = c.cost()
        data_bits = c.total_blocks * c.block_size * 8
        rows.append({
            "desain": c.name,
            "tag_bit_per_blok": c.tag_bits,
            "bit_tag_utama": k["bit_tag_utama"],
            "bit_valid": k["bit_valid"],
            "bit_lru": k["bit_lru"],
            "bit_victim": k["bit_victim"],
            "bit_fifo": k["bit_fifo"],
            "bit_metadata_total": k["bit_metadata"],
            "pembanding_tag": k["pembanding_tag"],
            "bit_data": data_bits,
            "metadata_per_data_%": round(100 * k["bit_metadata"] / data_bits, 2),
        })
    return rows


def main():
    rows = run_experiment()
    os.makedirs("results", exist_ok=True)
    path = os.path.join("results", "hasil_eksperimen.csv")
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    print("%-14s %-40s %8s %10s %7s %9s %9s" %
          ("Workload", "Desain", "HitRate%", "AMAT(mdl)", "Miss", "BitMeta", "Pembdg"))
    print("-" * 104)
    last = None
    for r in rows:
        if last and r["workload"] != last:
            print()
        last = r["workload"]
        print("%-14s %-40s %8.2f %10.3f %7d %9d %9d" %
              (r["workload"], r["desain"], r["hit_rate_%"], r["AMAT_siklus_model"],
               r["miss"], r["bit_metadata"], r["pembanding_tag"]))
    print("\nTersimpan di:", path)

    rows3c = run_3c()
    p3c = os.path.join("results", "klasifikasi_3c.csv")
    with open(p3c, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows3c[0].keys()))
        w.writeheader()
        w.writerows(rows3c)
    print("\nKlasifikasi miss 3C:")
    for r in rows3c:
        print("  %-14s %-40s miss=%5d  compulsory=%5d capacity=%5d conflict=%5d victim_hit=%5d" %
              (r["workload"], r["desain"], r["miss_total"], r["compulsory"], r["capacity"],
               r["conflict"], r["victim_hit"]))
    print("Tersimpan di:", p3c)

    cost_rows = cost_table()
    cpath = os.path.join("results", "model_biaya.csv")
    with open(cpath, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(cost_rows[0].keys()))
        w.writeheader()
        w.writerows(cost_rows)
    print("\nRincian biaya relatif (bit):")
    for r in cost_rows:
        print("  %-40s tag=%d valid=%d lru=%d victim=%d fifo=%d total=%d (%.2f%% dari bit data)" %
              (r["desain"], r["bit_tag_utama"], r["bit_valid"], r["bit_lru"], r["bit_victim"],
               r["bit_fifo"], r["bit_metadata_total"], r["metadata_per_data_%"]))
    print("Tersimpan di:", cpath)


if __name__ == "__main__":
    main()
