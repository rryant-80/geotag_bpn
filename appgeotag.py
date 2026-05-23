import streamlit as st
from PIL import Image, ImageDraw
from pyproj import Transformer
from geopy.geocoders import Nominatim
import datetime
import io
import math

# Konfigurasi halaman browser
st.set_page_config(page_title="Geotag BPN - Nasional", page_icon="📸", layout="centered")

st.title("📸 Geotag Camera BPN - Skala Nasional")
st.write("Aplikasi foto lapangan otomatis mendeteksi Zona TM-3 seluruh Indonesia & Alamat Detail.")

# --- FUNGSI DETEKSI OTOMATIS ZONA TM-3 NASIONAL ---
def dapatkan_epsg_tm3(lon, lat):
    """
    Fungsi untuk menentukan kode EPSG TM-3 secara otomatis berdasarkan posisi bujur (longitude)
    dan lintang (Utara/Selatan Khatulistiwa) di seluruh Indonesia.
    """
    # Rumus dasar pembagian nomor zona utama (6 derajat per zona UTM, lalu dibagi 2 untuk TM-3)
    # Indonesia dimulai dari sekitar 95 derajat BT (Zona 46) hingga 141 derajat BT (Zona 54)
    zona_angka = int(math.floor((lon - 90) / 6) + 46)
    
    # Amankan batas zona jika ada koordinat yang agak bergeser keluar batas Indonesia
    zona_angka = max(46, min(54, zona_angka))
    
    # Tentukan apakah posisi berada di Utara atau Selatan Khatulistiwa (Ekuator)
    # Di sistem TM-3 BPN: .1 berarti Utara Khatulistiwa, .2 berarti Selatan Khatulistiwa
    if lat >= 0:
        posisi = "Utara"
        # Pemetaan kode EPSG resmi TM-3 untuk Utara Khatulistiwa (Zona 46.1 s/d 54.1)
        mapping_epsg = {46: 23883, 47: 23885, 48: 23887, 49: 23889, 50: 23891, 51: 23893, 52: 23895, 53: 23897, 54: 23899}
    else:
        posisi = "Selatan"
        # Pemetaan kode EPSG resmi TM-3 untuk Selatan Khatulistiwa (Zona 46.2 s/d 54.2)
        mapping_epsg = {46: 23884, 47: 23886, 48: 23888, 49: 23890, 50: 23892, 51: 23894, 52: 23896, 53: 23898, 54: 23800}
        
    kode_epsg = mapping_epsg.get(zona_angka, 23891) # Default ke Palu jika tidak kecocokan
    nama_zona = f"TM-3 {zona_angka}.{1 if posisi == 'Utara' else 2}"
    
    return kode_epsg, nama_zona

# --- FUNGSI MENCARI ALAMAT DETAIL ---
def cari_alamat_detail(lat, lon):
    try:
        # Menggunakan user_agent unik agar tidak diblokir oleh server OpenStreetMap
        geolocator = Nominatim(user_agent="bpn_geotag_camera_app")
        lokasi = geolocator.reverse((lat, lon), timeout=10)
        if lokasi:
            return lokasi.address
        return "Alamat tidak ditemukan"
    except Exception:
        return "Gagal memuat alamat (Koneksi internet tidak stabil)"


# --- BAGIAN 1: INPUT KOORDINAT GPS ---
st.subheader("📍 Posisi Koordinat GPS")

# Contoh default awal kita taruh di Palu, silakan ganti koordinat daerah mana saja di Indonesia untuk tes!
lat = st.number_input("Latitude (Lintang)", value=-0.897400, format="%.6f")
lon = st.number_input("Longitude (Bujur)", value=119.876300, format="%.6f")

# Jalankan mesin deteksi zona otomatis
epsg_tujuan, nama_zona_tm3 = dapatkan_epsg_tm3(lon, lat)

# --- BAGIAN 2: PROSES TRANSFORMASI KOORDINAT ---
transformer = Transformer.from_crs("EPSG:4326", f"EPSG:{epsg_tujuan}", always_xy=True)
x_tm3, y_tm3 = transformer.transform(lon, lat)

# Mengambil data alamat secara real-time
alamat_lengkap = cari_alamat_detail(lat, lon)

# Tampilkan informasi deteksi sistem di layar aplikasi
st.subheader("📐 Deteksi Otomatis Sistem Proyeksi")
st.success(f"Lokasi terdeteksi masuk dalam cakupan wilayah **{nama_zona_tm3}** (EPSG: {epsg_tujuan})")

col1, col2 = st.columns(2)
with col1:
    st.metric(label="Koordinat X (Easting)", value=f"{x_tm3:.3f} m")
with col2:
    st.metric(label="Koordinat Y (Northing)", value=f"{y_tm3:.3f} m")

st.text_area("📌 Alamat Lokasi Terlacak:", value=alamat_lengkap, height=70)


# --- BAGIAN 3: PROSES PENGERJAAN FOTO & WATERMARK ---
st.subheader("📷 Ambil Foto Objek")
foto_diambil = st.camera_input("Ambil Foto")

if foto_diambil:
    img = Image.open(foto_diambil)
    draw = ImageDraw.Draw(img)
    lebar, tinggi = img.size
    
    waktu_sekarang = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    # Bungkus text alamat agar kalau terlalu panjang bisa otomatis turun ke bawah (Word Wrap sederhana)
    alamat_pendek = alamat_lengkap[:100] + "..." if len(alamat_lengkap) > 100 else alamat_lengkap
    
    teks_watermark = (
        f"KEMENTERIAN ATR/BPN\n"
        f"Waktu: {waktu_sekarang}\n"
        f"Lat/Lon: {lat:.6f}, {lon:.6f}\n"
        f"TM3-X : {x_tm3:.3f} m | Y: {y_tm3:.3f} m\n"
        f"Sistem: {nama_zona_tm3}\n"
        f"Loc  : {alamat_pendek}"
    )
    
    # Membuat kotak latar belakang tulisan di bagian bawah foto
    tinggi_kotak = 200
    lebar_kotak = lebar - 20 if lebar < 600 else 550
    draw.rectangle(
        [10, tinggi - tinggi_kotak, lebar_kotak, tinggi - 10], 
        fill=(0, 0, 0, 170)
    )
    
    # Cetak teks informasi final ke atas foto
    draw.text((25, tinggi - tinggi_kotak + 15), teks_watermark, fill=(255, 255, 255))
    
    st.success("Watermark Nasional Berhasil Dicetak!")
    st.image(img, caption="Hasil Akhir Foto Geotag TM-3", use_container_width=True)
    
    # --- BAGIAN 4: SIMPAN HASIL JADI ---
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    byte_im = buf.getvalue()
    
    st.download_button(
        label="💾 Simpan Foto Ber-Watermark ke Device",
        data=byte_im,
        file_name=f"BPN_TM3_{nama_zona_tm3.replace(' ', '_')}_{waktu_sekarang.replace(' ', '_').replace(':', '-')}.jpg",
        mime="image/jpeg"
    )