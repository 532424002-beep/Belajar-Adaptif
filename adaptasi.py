"""Fitur, prediksi, dan aturan adaptasi."""
from pathlib import Path
import joblib
import pandas as pd

MODEL = Path(__file__).parent / "model.pkl"
FITUR = ["skor_modul", "benar_mudah", "benar_sedang", "benar_sulit",
         "rata_waktu", "jumlah_percobaan"]


def hitung_fitur(soal, jawaban, detik, percobaan):
    benar = soal[soal["id"].map(jawaban) == soal["kunci"]]
    f = {"skor_modul": 100 * len(benar) / len(soal),
         "rata_waktu": detik / len(soal), "jumlah_percobaan": percobaan}
    for t in ("mudah", "sedang", "sulit"):
        f[f"benar_{t}"] = int((benar["tingkat"] == t).sum())
    return f


def prediksi(fitur):
    """Kembalikan (kelas, sumber). Tanpa model.pkl, dipakai ambang skor."""
    if MODEL.exists():
        model = joblib.load(MODEL)
        kolom = list(getattr(model, "feature_names_in_", FITUR))
        kelas = str(model.predict(pd.DataFrame([fitur])[kolom])[0]).lower()
        if kelas not in ("rendah", "sedang", "tinggi"):
            raise ValueError(f"Label model harus rendah/sedang/tinggi, bukan {kelas!r}")
        return kelas, "Model Random Forest"
    s = fitur["skor_modul"]
    kelas = "rendah" if s < 60 else "sedang" if s < 80 else "tinggi"
    return kelas, "Simulasi ambang skor (model.pkl belum ada)"


def pilih_latihan(kelas, soal, jawaban):
    """Kembalikan (soal latihan, subtopik terlemah)."""
    benar = soal["id"].map(jawaban) == soal["kunci"]
    lemah = int(benar.groupby(soal["subtopik"]).mean().idxmin())
    if kelas == "rendah":
        return soal[soal["tingkat"] == "mudah"], lemah
    if kelas == "tinggi":
        return soal[soal["tingkat"] == "sulit"], lemah
    s = soal.assign(beda=soal["subtopik"] != lemah, benar=benar)
    s = s[s["tingkat"] != "sulit"].sort_values(["beda", "benar"], kind="stable")
    return s.head(5), lemah
