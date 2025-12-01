import cv2
import numpy as np
import matplotlib.pyplot as plt
import sys
import os

def create_pdf_with_formulas(filename, contours_bezier, width, height):
    """
    Membuat file PDF vektor dari data Bézier yang dihasilkan secara otomatis.
    """
    pdf_content = [
        "%PDF-1.4",
        "1 0 obj", "<< /Type /Catalog /Pages 2 0 R >>", "endobj",
        "2 0 obj", "<< /Type /Pages /Kids [3 0 R] /Count 1 >>", "endobj",
        "3 0 obj",
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} {height}] /Resources << >> /Contents 4 0 R >>",
        "endobj",
        "4 0 obj",
        f"<< /Length {5} >>", 
        "stream"
    ]

    stream_content = []
    # Transformasi koordinat (Flip Y karena PDF origin di kiri bawah)
    stream_content.append(f"1 0 0 -1 0 {height} cm")
    stream_content.append("1 w") # Ketebalan garis
    stream_content.append("0 0 0 RG") # Stroke hitam
    
    # Header Rumus di Terminal
    print("\n=== CONTOH RUMUS MATEMATIS KURVA (5 Segmen Pertama) ===")
    print("Format Umum: B(t) = (1-t)³P0 + 3(1-t)²tP1 + 3(1-t)t²P2 + t³P3")
    
    count_formula = 0
    
    for contour in contours_bezier:
        # Pindah ke titik awal kontur
        start_pt = contour[0][0]
        stream_content.append(f"{start_pt[0]:.2f} {start_pt[1]:.2f} m")
        
        for segment in contour:
            p0, p1, p2, p3 = segment
            
            # Tulis ke PDF
            stream_content.append(f"{p1[0]:.2f} {p1[1]:.2f} {p2[0]:.2f} {p2[1]:.2f} {p3[0]:.2f} {p3[1]:.2f} c")
            
            # Cetak Rumus untuk beberapa sampel
            if count_formula < 5:
                print(f"Segmen {count_formula+1}:")
                print(f"  x(t) = (1-t)^3({p0[0]:.1f}) + 3(1-t)^2t({p1[0]:.1f}) + 3(1-t)t^2({p2[0]:.1f}) + t^3({p3[0]:.1f})")
                print(f"  y(t) = (1-t)^3({p0[1]:.1f}) + 3(1-t)^2t({p1[1]:.1f}) + 3(1-t)t^2({p2[1]:.1f}) + t^3({p3[1]:.1f})")
                count_formula += 1

        stream_content.append("S") # Stroke path

    if count_formula >= 5:
        print("... (dan seterusnya untuk ratusan segmen lainnya) ...")

    stream_text = "\n".join(stream_content)
    pdf_content[11] = f"<< /Length {len(stream_text)} >>"
    pdf_content.append(stream_text)
    pdf_content.append("endstream")
    pdf_content.append("endobj")
    
    # Trailer minimal
    pdf_content += ["xref", "0 5", "0000000000 65535 f ", "0000000010 00000 n ", "0000000060 00000 n ", 
                    "0000000110 00000 n ", "0000000220 00000 n ", "trailer", 
                    "<< /Size 5 /Root 1 0 R >>", "startxref", "400", "%%EOF"]
    
    try:
        with open(filename, 'w') as f:
            f.write("\n".join(pdf_content))
        print(f"\n[SUKSES] PDF disimpan ke: {filename}")
    except Exception as e:
        print(f"[ERROR] Gagal simpan PDF: {e}")

def custom_edge_detection(image, threshold=30):
    """
    Mendeteksi tepi berdasarkan perbedaan kontras pixel tetangga.
    Logika: Edge jika |Pixel(x,y) - Pixel(x+1, y)| > T atau |Pixel(x,y) - Pixel(x, y+1)| > T
    """
    # Konversi ke Grayscale
    gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY).astype(float)
    h, w = gray.shape
    
    # Hitung selisih dengan tetangga kanan (Horizontal Diff)
    # diff_x[i, j] = |img[i, j] - img[i, j+1]|
    diff_x = np.abs(gray[:, :-1] - gray[:, 1:])
    
    # Hitung selisih dengan tetangga bawah (Vertical Diff)
    # diff_y[i, j] = |img[i, j] - img[i+1, j]|
    diff_y = np.abs(gray[:-1, :] - gray[1:, :])
    
    # Buat kanvas kosong untuk edges
    edges = np.zeros((h, w), dtype=np.uint8)
    
    # Gabungkan (Logika OR: jika beda kanan ATAU beda bawah cukup besar)
    # Kita pakai slicing agar cepat (vektorisasi), menghindari loop lambat python
    mask_x = diff_x > threshold
    mask_y = diff_y > threshold
    
    # Isi edges (padding 1 pixel di kanan/bawah diabaikan untuk simplifikasi)
    edges[:, :-1][mask_x] = 255
    edges[:-1, :][mask_y] = 255
    
    return edges

def get_bezier_control_points(p_prev, p_curr, p_next, smooth_factor=0.2):
    """
    Menghitung titik kontrol otomatis untuk membuat kurva mulus (Catmull-Rom like logic).
    P1 dan P2 dihitung berdasarkan garis singgung (tangent) dari titik tetangga.
    """
    # Vektor dari prev ke next
    dx = p_next[0] - p_prev[0]
    dy = p_next[1] - p_prev[1]
    
    # Panjang garis singgung
    dist = np.sqrt(dx**2 + dy**2)
    
    if dist == 0:
        return p_curr, p_curr # Tidak ada lengkungan

    # Normalisasi vektor
    ux = dx / dist
    uy = dy / dist
    
    # Jarak untuk kontrol point (heuristik)
    d_prev = np.sqrt((p_curr[0]-p_prev[0])**2 + (p_curr[1]-p_prev[1])**2)
    d_next = np.sqrt((p_next[0]-p_curr[0])**2 + (p_next[1]-p_curr[1])**2)
    
    # Control points
    # P1 (control kanan untuk segmen sebelumnya, tapi disini kita butuh control untuk segmen ini)
    # Logic: cp1 = curr + tangent * dist * factor
    
    return np.array([ux, uy])

def auto_trace_bezier(image_path):
    # 1. Load Gambar
    original_img = cv2.imread(image_path)
    if original_img is None:
        print("Error: Gambar tidak ditemukan.")
        return
    
    original_img = cv2.cvtColor(original_img, cv2.COLOR_BGR2RGB)
    height, width = original_img.shape[:2]

    # 2. Deteksi Tepi (Custom Logic)
    print("Mendeteksi kontras pixel...")
    edges = custom_edge_detection(original_img, threshold=40)

    # 3. Ekstraksi Kontur dari Edges
    # findContours menghubungkan pixel-pixel edge menjadi rantai
    contours, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    
    all_bezier_segments = []
    
    print(f"Ditemukan {len(contours)} kontur awal.")

    # 4. Proses setiap kontur menjadi Kurva Bézier
    for cnt in contours:
        # Filter noise kecil
        if cv2.contourArea(cnt) < 20 and len(cnt) < 10:
            continue
            
        # Simplifikasi Kontur (Ramer-Douglas-Peucker)
        # epsilon mengontrol detail. Semakin kecil, semakin detail (banyak titik).
        epsilon = 0.005 * cv2.arcLength(cnt, True) 
        approx = cv2.approxPolyDP(cnt, epsilon, True)
        
        points = approx[:, 0, :] # Reshape ke (N, 2)
        num_pts = len(points)
        
        if num_pts < 3:
            continue
            
        # Hitung Control Points untuk setiap segmen agar mulus
        # Kita menggunakan smoothing factor
        smooth_f = 0.3
        
        # Loop segmen
        contour_segments = []
        for i in range(num_pts):
            # Indeks titik (wrap around untuk closed contour)
            p0 = points[i]
            p3 = points[(i + 1) % num_pts]
            
            # Titik bantu untuk menghitung tangent
            p_prev = points[(i - 1) % num_pts]
            p_next = points[(i + 2) % num_pts]
            
            # Hitung Tangent di P0
            tangent0 = p3 - p_prev
            # P1 = P0 + (Tangent0 * factor)
            p1 = p0 + tangent0 * smooth_f
            
            # Hitung Tangent di P3
            tangent3 = p_next - p0
            # P2 = P3 - (Tangent3 * factor)
            p2 = p3 - tangent3 * smooth_f
            
            contour_segments.append([p0, p1, p2, p3])
        
        all_bezier_segments.append(contour_segments)

    print(f"Selesai memproses. Menghasilkan {len(all_bezier_segments)} jalur vektor utama.")

    # 5. Visualisasi Matplotlib
    fig, ax = plt.subplots(figsize=(10, 10))
    ax.imshow(original_img, alpha=0.3) # Gambar asli transparan
    ax.set_title("Hasil Auto-Tracing Bézier (Merah = Kurva, Biru = Titik Simpul)")
    ax.set_xlim(0, width)
    ax.set_ylim(height, 0)
    
    # Plot Kurva
    t = np.linspace(0, 1, 20)
    for contour in all_bezier_segments:
        for seg in contour:
            p0, p1, p2, p3 = seg
            
            # Evaluasi Polinomial (Horner) untuk plotting
            # x(t) = (1-t)^3 P0 + ...
            # Biar cepat di plot pakai basis monomial transformasi
            # Namun disini kita pakai matrix multiplication standard agar ringkas di code plot
            
            curve_pts = np.zeros((len(t), 2))
            for j, val in enumerate(t):
                b0 = (1-val)**3
                b1 = 3*(1-val)**2 * val
                b2 = 3*(1-val) * val**2
                b3 = val**3
                curve_pts[j] = b0*p0 + b1*p1 + b2*p2 + b3*p3
            
            ax.plot(curve_pts[:, 0], curve_pts[:, 1], 'r-', linewidth=1)
            # ax.plot(p0[0], p0[1], 'b.', markersize=2) # Titik simpul

    plt.show()
    
    # 6. Simpan PDF
    out_file = "auto_trace_result.pdf"
    create_pdf_with_formulas(out_file, all_bezier_segments, width, height)

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Gunakan: python auto_bezier.py <nama_gambar>")
    else:
        auto_trace_bezier(sys.argv[1])