import streamlit as st
from PIL import Image, ImageDraw, ImageFont
from pyproj import Transformer
import datetime
import io

# Konfigurasi halaman browser
st.set_page_config(page_title="Geotag BPN - TM3", page_icon="📸", layout="centered")

st.title("📸 Geotag Camera BPN - Proyeksi TM-3")
st.write("Aplikasi pengambilan foto satker Lapangan dengan output koordinat TM-3 Nasional.")

# --- BAGIAN 1: INPUT KOORDINAT GPS ---
st.subheader("📍 Koordinat Geografis (WGS84)")
st.info("Catatan: Di laptop, Anda bisa memasukkan koordinat manual untuk simulasi. Di HP lapangan, ini akan otomatis menangkap GPS.")

# Nilai default diatur ke area Kota Palu (-0.89, 119.87)
lat = st.number_input("Latitude (Lintang)", value=-0.897400, format="%.6f")
lon = st.number_input("Longitude (Bujur)", value=119.876300, format="%.6f")

# Mengunci sistem ke TM-3 Zona 50.1 (Sulawesi Tengah / Palu)
# EPSG untuk TM-3 50.1 adalah 23891
EPSG_WGS84 = "EPSG:4326"
EPSG_TM3_50_1 = "EPSG:23891"

# --- BAGIAN 2: PROSES TRANSFORMASI TM-3 ---
# Membuat mesin transformasi koordinat
transformer = Transformer.from_crs(EPSG_WGS84, EPSG_TM3_50_1, always_xy=True)

# Menghitung koordinat TM-3 (X = Easting, Y = Northing)
x_tm3, y_tm3 = transformer.transform(lon, lat)

# Tampilkan hasil transformasi di layar aplikasi
st.subheader("📐 Hasil Proyeksi TM-3 (Zona 50.1)")
col1, col2 = st.columns(2)
with col1:
    st.metric(label="Koordinat X (Easting)", value=f"{x_tm3:.3f} m")
with col2:
    st.metric(label="Koordinat Y (Northing)", value=f"{y_tm3:.3f} m")


# --- BAGIAN 3: KAMERA & WATERMARK ---
st.subheader("📷 Ambil Foto Objek / Batas Tanah")
foto_diambil = st.camera_input("Klik tombol di bawah untuk mengambil foto")

if foto_diambil:
    # 1. Buka foto menggunakan library Pillow (PIL)
    img = Image.open(foto_diambil)
    
    # 2. Buat objek untuk menggambar di atas foto
    draw = ImageDraw.Draw(img)
    lebar, tinggi = img.size
    
    # 3. Siapkan teks informasi yang akan dicetak
    waktu_sekarang = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    teks_watermark = (
        f"KEMENTERIAN ATR/BPN\n"
        f"Waktu: {waktu_sekarang}\n"
        f"Lat/Lon: {lat:.6f}, {lon:.6f}\n"
        f"TM3-X : {x_tm3:.3f} m\n"
        f"TM3-Y : {y_tm3:.3f} m\n"
        f"Zona  : TM-3 50.1 (Sulteng)"
    )
    
    # 4. Membuat kotak latar belakang (background hitam transparan) agar teks terbaca jelas
    # Posisi kotak diatur di pojok kiri bawah gambar
    tinggi_kotak = 180
    lebar_kotak = 420
    draw.rectangle(
        [10, tinggi - tinggi_kotak, lebar_kotak, tinggi - 10], 
        fill=(0, 0, 0, 160) # Warna hitam dengan transparansi
    )
    
    # 5. Mencetak teks ke atas foto dengan warna putih
    # Menggunakan font bawaan sistem default agar aman di semua OS
    draw.text((25, tinggi - tinggi_kotak + 15), teks_watermark, fill=(255, 255, 255))
    
    # 6. Tampilkan hasil foto yang sudah di-watermark ke layar Streamlit
    st.success("Watermark TM-3 Berhasil Dicetak!")
    st.image(img, caption="Pratinjau Hasil Foto Geotag", use_container_width=True)
    
    # --- BAGIAN 4: TOMBOL SIMPAN KE DEVICE ---
    # Mengubah file gambar PIL kembali menjadi bentuk bytes data agar bisa diunduh
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    byte_im = buf.getvalue()
    
    # Tombol unduh langsung ke memori lokal HP/Laptop
    st.download_button(
        label="💾 Simpan Foto Ber-Watermark ke Device",
        data=byte_im,
        file_name=f"BPN_TM3_{waktu_sekarang.replace(' ', '_').replace(':', '-')}.jpg",
        mime="image/jpeg"
    )