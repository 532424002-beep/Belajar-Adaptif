import json
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st

from adaptasi import hitung_fitur, pilih_latihan, prediksi

DIR = Path(__file__).parent
RIWAYAT = DIR / "data" / "riwayat.csv"
HALAMAN = ["Utama", "Materi", "Kuis", "Hasil", "Rekomendasi"]

st.set_page_config(page_title="Belajar Adaptif", layout="wide")
st.markdown("""<style>
[data-testid="stSidebar"]{background:#0f172a}
[data-testid="stSidebar"] h2{color:#fff}
[data-testid="stSidebar"] button[kind="secondary"]{background:transparent;color:#fff;border:0}
</style>""", unsafe_allow_html=True)

SOAL = pd.read_csv(DIR / "data" / "soal.csv")
MATERI = json.loads((DIR / "data" / "materi.json").read_text(encoding="utf-8"))
ss = st.session_state
AWAL = dict(hal="Utama", nama="", modul=1, terbuka=1, jawab={}, no=0,
            mulai=None, hasil={})
for k, v in AWAL.items():
    ss.setdefault(k, v.copy() if isinstance(v, dict) else v)


def ke(hal, **ubah):
    ss.update(ubah, hal=hal)


def kuis_baru(modul):
    for k in [k for k in ss if str(k).startswith((f"q_M{modul}", f"l_M{modul}"))]:
        del ss[k]
    ke("Kuis", modul=modul, jawab={}, no=0, mulai=time.time())


def opsi(r, key, pilih=None):
    huruf = list("ABCD")
    return st.radio("Pilihan jawaban", huruf, key=key, label_visibility="collapsed",
                    index=huruf.index(pilih) if pilih else None,
                    format_func=lambda h: f"{h}\\. {r[h]}")


def simpan(nama, modul, fitur, kelas, sumber):
    baris = dict(waktu=datetime.now().isoformat(timespec="seconds"), nama=nama,
                 modul=modul, **fitur, prediksi=kelas, sumber=sumber)
    pd.DataFrame([baris]).to_csv(RIWAYAT, mode="a", index=False,
                                 header=not RIWAYAT.exists())


def percobaan_ke(nama, modul):
    if not RIWAYAT.exists():
        return 1
    d = pd.read_csv(RIWAYAT)
    return int(((d["nama"].astype(str) == nama) & (d["modul"] == modul)).sum()) + 1


def kirim(soal):
    m = ss.modul
    detik = time.time() - ss.mulai
    f = hitung_fitur(soal, ss.jawab, detik, percobaan_ke(ss.nama, m))
    kelas, sumber = prediksi(f)
    simpan(ss.nama, m, f, kelas, sumber)
    ss.hasil[m] = dict(fitur=f, kelas=kelas, sumber=sumber,
                       detik=int(detik), jawab=dict(ss.jawab))
    if kelas != "rendah":
        ss.terbuka = max(ss.terbuka, min(m + 1, 3))
    ke("Hasil", mulai=None)


@st.fragment(run_every=1)
def timer():
    if ss.mulai:
        d = int(time.time() - ss.mulai)
        st.caption(f"Waktu berjalan {d // 60:02d}:{d % 60:02d}")


with st.sidebar:
    st.header("Belajar Adaptif")
    for h in HALAMAN:
        st.button(h, key=f"nav_{h}", on_click=ke, args=(h,), width="stretch",
                  type="primary" if ss.hal == h else "secondary",
                  disabled=h != "Utama" and not ss.nama)

m = ss.modul
materi = MATERI[str(m)]
soal = SOAL[SOAL["modul"] == m].reset_index(drop=True)

if ss.hal == "Utama":
    st.title(f"Halo, {ss.nama or 'siswa'}")
    st.write("Pelajari Sistem Komputer dan Perangkat Keras. Isi nama, lalu pilih modul.")
    nama = st.text_input("Nama atau kode siswa", value=ss.nama).strip()
    if nama != ss.nama:
        ss.update(nama=nama, modul=1, terbuka=1, jawab={}, hasil={}, mulai=None, no=0)
        for k in [k for k in ss if str(k).startswith(("q_", "l_"))]:
            del ss[k]
        st.rerun()
    for i, kol in enumerate(st.columns(3), 1):
        with kol.container(border=True):
            buka = i <= ss.terbuka
            st.subheader(f"Modul {i}")
            st.write(MATERI[str(i)]["judul"])
            st.caption(f"10 soal, {'terbuka' if buka else 'terkunci'}")
            st.button(f"Mulai Modul {i}", key=f"mulai{i}", type="primary",
                      disabled=not (buka and nama), on_click=ke, args=("Materi",),
                      kwargs=dict(modul=i, mulai=None, jawab={}, no=0))

elif ss.hal == "Materi":
    st.title(f"Modul {m}: {materi['judul']}")
    st.write("Baca materi sebelum mengerjakan kuis.")
    for s in materi["subtopik"] + [dict(judul="Contoh", isi=materi["contoh"])]:
        with st.container(border=True):
            st.subheader(s["judul"])
            st.write(s["isi"])
    st.button("Lanjut ke Kuis", type="primary", on_click=kuis_baru, args=(m,))

elif ss.hal == "Kuis":
    st.title(f"Kuis Modul {m}")
    if not ss.mulai:
        st.write("10 soal pilihan ganda. Waktu dihitung sejak kuis dimulai.")
        st.button("Mulai kuis", type="primary", on_click=kuis_baru, args=(m,))
    else:
        r = soal.iloc[ss.no]
        timer()
        st.progress((ss.no + 1) / len(soal), f"Soal {ss.no + 1} dari {len(soal)}")
        with st.container(border=True):
            st.write(r["soal"])
        pilih = opsi(r, f"q_{r['id']}", ss.jawab.get(r["id"]))
        if pilih:
            ss.jawab[r["id"]] = pilih
        a, b, _ = st.columns([1, 1, 4])
        a.button("Sebelumnya", disabled=ss.no == 0,
                 on_click=ke, args=("Kuis",), kwargs=dict(no=ss.no - 1))
        if ss.no < len(soal) - 1:
            b.button("Berikutnya", type="primary",
                     on_click=ke, args=("Kuis",), kwargs=dict(no=ss.no + 1))
        else:
            b.button("Kirim jawaban", type="primary", on_click=kirim, args=(soal,),
                     disabled=len(ss.jawab) < len(soal))
        st.caption(f"{len(ss.jawab)} dari {len(soal)} soal terjawab")

elif m not in ss.hasil:
    st.title(ss.hal)
    st.info("Belum ada hasil untuk modul ini. Kerjakan kuisnya dulu.")
    st.button("Buka materi", type="primary", on_click=ke, args=("Materi",))

elif ss.hal == "Hasil":
    h = ss.hasil[m]
    st.title(f"Hasil Kuis Modul {m}")
    a, b, c = st.columns(3)
    a.metric("Skor", f"{h['fitur']['skor_modul']:.0f} / 100")
    b.metric("Prediksi kemampuan", h["kelas"].title())
    b.caption(h["sumber"])
    c.metric("Waktu", f"{h['detik'] // 60} mnt {h['detik'] % 60} dtk")
    c.caption(f"Percobaan ke-{h['fitur']['jumlah_percobaan']}")
    st.subheader("Umpan balik")
    salah = soal[soal["id"].map(h["jawab"]) != soal["kunci"]]
    if salah.empty:
        st.success("Semua jawaban benar.")
    for _, r in salah.iterrows():
        with st.expander(r["soal"]):
            st.write(f"Jawabanmu: {r[h['jawab'][r['id']]]}")
            st.write(f"Jawaban benar: {r[r['kunci']]}")
            st.write(r["penjelasan"])
    st.button("Lihat Rekomendasi", type="primary", on_click=ke, args=("Rekomendasi",))

else:
    h = ss.hasil[m]
    kelas = h["kelas"]
    latihan, lemah = pilih_latihan(kelas, soal, h["jawab"])
    st.title("Langkah Belajar Berikutnya")
    st.write(f"Jalur kamu: **{kelas.title()}**")
    with st.container(border=True):
        if kelas == "rendah":
            st.subheader("Penjelasan dasar")
            st.write(materi["analogi"])
            for s in materi["subtopik"]:
                st.write(f"**{s['judul']}.** {s['isi']}")
        elif kelas == "sedang":
            s = materi["subtopik"][lemah - 1]
            st.subheader(f"Ringkasan: {s['judul']}")
            st.write(s["isi"])
        else:
            st.subheader("Pengayaan")
            st.write(materi["pengayaan"])
    st.subheader(f"Latihan {len(latihan)} soal")
    for _, r in latihan.iterrows():
        st.write(r["soal"])
        p = opsi(r, f"l_{r['id']}")
        if p == r["kunci"]:
            st.success(r["penjelasan"])
        elif p:
            st.error("Belum tepat. Coba lagi.")
    if kelas == "rendah":
        st.warning("Ulangi kuis ini sampai minimal tingkat Sedang.")
        st.button("Kuis ulang", type="primary", on_click=kuis_baru, args=(m,))
    elif m < 3:
        st.button(f"Lanjut ke Modul {m + 1}", type="primary", on_click=ke,
                  args=("Materi",), kwargs=dict(modul=m + 1, mulai=None, jawab={}, no=0))
    else:
        st.success("Semua modul selesai.")
