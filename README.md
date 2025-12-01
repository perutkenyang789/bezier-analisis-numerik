# Auto Bézier Scanner
Program Python untuk mendeteksi tepi gambar secara otomatis dan mengubahnya menjadi ilustrasi vektor menggunakan Kurva Bézier dalam format PDF. Program ini dibuat untuk memenuhi Tugas Proyek Analisis Numerik.

## Persyaratan & Instalasi
### 1. Menyiapkan Virtual Environment (Disarankan)
Agar library tidak tercampur dengan sistem global, disarankan menggunakan virtual environment.

**Untuk Windows:**
```
python -m venv venv
venv\Scripts\activate
```

**Untuk Linux/macOS:**
```
python3 -m venv venv
source venv/bin/activate
```

### 2. Install Library
Install library yang dibutuhkan dengan perintah:
```
pip install opencv-python numpy matplotlib
```


## Cara Menjalankan
Jalankan program melalui terminal/command prompt dengan menyertakan nama file gambar yang ingin diproses:
```
python bezier.py nama_gambar.png
```

Catatan mengenai Gambar:
- Ganti `nama_gambar.png` dengan path/lokasi gambar target Anda.
- Format PNG sangat disarankan untuk hasil terbaik karena tidak memiliki artifact kompresi seperti JPG, sehingga deteksi garis lebih presisi. Namun, JPG dan format umum lainnya tetap dapat diproses.

## Output
Setelah program selesai berjalan, Anda akan mendapatkan:
- Visualisasi: Jendela plot yang menampilkan hasil tracing kurva (Garis Merah) di atas gambar asli.
- File PDF: File bernama `auto_trace_result.pdf` yang berisi grafik vektor dari gambar tersebut beserta operator PDF (`m`, `c`, `S`).