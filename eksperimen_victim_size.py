"""
Eksperimen sensitivitas: pengaruh ukuran victim buffer (0, 1, 2, 4, 8 entri)
pada desain 2-way LRU. Dipakai sebagai bukti revisi desain (lihat README dan docs/peer_review.md).
Jalankan: python eksperimen_victim_size.py
"""
import csv
import os
from cache_sim import Cache, WORKLOADS, make_baseline, make_intermediate, make_proposed, make_4way

UKURAN = (0, 1, 2, 4, 8)


def run_sweep():
    rows = []
    for wl_name, wl_fn in WORKLOADS.items():
        trace = wl_fn()
        for n in UKURAN:
            c = Cache("2-way + victim(%d)" % n, ways=2, victim_entries=n)
            for a in trace:
                c.access(a)
            cost = c.cost()
            rows.append({
                "workload": wl_name,
                "victim_entries": n,
                "hit_rate_%": round(100 * c.hit_rate, 2),
                "AMAT_siklus_model": round(c.amat, 3),
                "bit_metadata": cost["bit_metadata"],
                "pembanding_tag": cost["pembanding_tag"],
            })
    return rows


def run_alternatif():
    """Pembanding: desain usulan vs 4-way LRU tanpa victim buffer (kapasitas sama)."""
    rows = []
    for wl_name, wl_fn in WORKLOADS.items():
        trace = wl_fn()
        for factory in (make_baseline, make_intermediate, make_proposed, make_4way):
            c = factory()
            for a in trace:
                c.access(a)
            cost = c.cost()
            rows.append({
                "workload": wl_name,
                "desain": c.name,
                "hit_rate_%": round(100 * c.hit_rate, 2),
                "AMAT_siklus_model": round(c.amat, 3),
                "bit_metadata": cost["bit_metadata"],
                "pembanding_tag": cost["pembanding_tag"],
            })
    return rows


def main():
    rows = run_sweep()
    os.makedirs("results", exist_ok=True)
    with open("results/hasil_victim_size.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    alt = run_alternatif()
    with open("results/hasil_alternatif_4way.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(alt[0].keys()))
        w.writeheader()
        w.writerows(alt)
    print("Pembanding 4-way LRU:")
    for r in alt:
        print("  %-14s %-40s %7.2f %8.3f %6d %3d" % (r["workload"], r["desain"], r["hit_rate_%"],
              r["AMAT_siklus_model"], r["bit_metadata"], r["pembanding_tag"]))
    print()
    print("%-14s %7s %9s %10s %9s %7s" % ("Workload", "Victim", "HitRate%", "AMAT(mdl)", "BitMeta", "Pembdg"))
    for r in rows:
        print("%-14s %7d %9.2f %10.3f %9d %7d" % (r["workload"], r["victim_entries"], r["hit_rate_%"],
              r["AMAT_siklus_model"], r["bit_metadata"], r["pembanding_tag"]))


if __name__ == "__main__":
    main()
