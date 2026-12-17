CARA MENJALANKAN
1. Ekstrak zip, buka terminal di folder "belajar".
2. pip install -r requirements.txt
3. streamlit run app.py

MODEL
Taruh model.pkl (Random Forest Tugas 4) di folder yang sama dengan app.py.
Fitur: skor_modul, benar_mudah, benar_sedang, benar_sulit, rata_waktu, jumlah_percobaan.
Label: rendah, sedang, tinggi. Tanpa model.pkl, aplikasi memakai ambang skor (simulasi).

Riwayat siswa tersimpan di data/riwayat.csv.
