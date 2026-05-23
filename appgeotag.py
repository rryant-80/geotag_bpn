import streamlit as st
from PIL import Image, ImageDraw
from pyproj import Transformer, CRS
from geopy.geocoders import Nominatim
import datetime
import io

# ==============================================================================
# CONFIGURASI HALAMAN UTAMA STREAMLIT
# ==============================================================================
st.set_page_config(page_title="Geotag BPN - TM3 Nasional", page_icon="📸", layout="centered")

st.title("📸 Geotag Camera BPN - Skala Nasional")
st.write("Aplikasi verifikasi foto satker lapangan dengan output proyeksi TM-3 Badan Pertanahan Nasional.")

# ==============================================================================
# FUNGSI DETEKSI OTOMATIS PARAMETER TM-3 BERDASARKAN ATURAN BAKU BPN
# ==============================================================================
def dapatkan_proj_string_tm3(lon, lat):
    """
    Mencari Meridian Sentral dan Nama Zona TM-3 BPN berdasarkan tabel batas bujur nasional.
    Sesuai kaidah pemetaan ATR/BPN, rentang zonasi melangkah maju setiap 1.5 derajat.
    """
    # Aturan Baku Batas Geografis Rentang Bujur Zona TM-3 BPN Indonesia
    tabel_zona_tm3 = [
        {"zona": "46.1", "bujur_min": 95.0,  "bujur_max": 96.0,  "cm": 95.5},
        {"zona": "46.2", "bujur_min": 96.0,  "bujur_max": 99.0,  "cm": 97.5},
        {"zona": "47.1", "bujur_min": 99.0,  "bujur_max": 102.0, "cm": 100.5},
        {"zona": "47.2", "bujur_min": 102.0, "bujur_max": 105.0, "cm": 103.5},
        {"zona": "48.1", "bujur_min": 105.0, "bujur_max": 108.0, "cm": 106.5},
        {"zona": "48.2", "bujur_min": 108.0, "bujur_max": 111.0, "cm": 109.5},
        {"zona": "49.1", "bujur_min": 111.0, "bujur_max": 114.0, "cm": 112.5},
        {"zona": "49.2", "bujur_min": 114.0, "bujur_max": 117.0, "cm": 115.5},
        {"zona": "50.1", "bujur_min": 117.0, "bujur_max": 118.5, "cm": 118.5}, 
        {"zona": "50.2", "bujur_min": 118.5, "bujur_max": 120.0, "cm": 118.5}, # Area Kota Palu murni masuk ke sini
        {"zona": "51.1", "bujur_min": 120.0, "bujur_max": 121.5, "cm": 121.5},
        {"zona": "51.2", "bujur_min": 121.5, "bujur_max": 123.0, "cm": 121.5},
        {"zona": "52.1", "bujur_min": 123.0, "bujur_max": 124.5, "cm": 124.5},
        {"zona": "52.2", "bujur_min": 124.5, "bujur_max": 126.0, "cm": 124.5},
        {"zona": "53.1", "bujur_min": 126.0, "bujur_max": 129.0, "cm": 127.5},
        {"zona": "53.2", "bujur_min": 129.0, "bujur_max": 132.0, "cm": 130.5},
    ]
    
    # Cari zona yang cocok berdasarkan nilai longitude input
    zona_terpilih = None
    for z in tabel_zona_tm3:
        if z["bujur_min"] <= lon < z["bujur_max"]:
            zona_terpilih = z
            break
            
    if not zona_terpilih:
        if lon < 95.0:
            zona_terpilih = tabel_zona_tm3[0]
        else:
            zona_terpilih = tabel_zona_tm3[-1]
            
    meridian_sentral = zona_terpilih["cm"]
    nama_zona = f"TM-3 {zona_terpilih['zona']}"
    
    # Aturan False Northing BPN:
    false_northing = 1500000.0 if lat < 0 else 0.0
    
    # PROJ string murni TM-3 BPN Nasional
    proj_string = (
        f"+proj=tmerc +lat_0=0 +lon_0={meridian_sentral} "
        f"+k=0.9999 +x_0=200000 +y_0={false_northing} "
        f"+ellipse=WGS84 +datum=WGS84 +units=m +no_defs"
    )
    
    return proj_string, nama_zona

# ==============================================================================
# FUNGSI: REVERSE GEOCODING ALAMAT INDONESIA
# ==============================================================================
def cari_alamat_detail(lat, lon):
    try:
        geolocator = Nominatim(user_agent="bpn_geotag_camera_v6")
        lokasi = geolocator.reverse((lat, lon), timeout=10, language="id")
        
        if lokasi and "address" in lokasi.raw:
            komponen = lokasi.raw["address"]
            
            jalan = komponen.get("road", "Tanpa Nama Jalan")
            kel_desa = komponen.get("village", komponen.get("suburb", komponen.get("municipality", "Tidak terdeteksi")))
            kecamatan = komponen.get("city_district", komponen.get("subdistrict", "Tidak terdeteksi"))
            kab_kota = komponen.get("city", komponen.get("regency", komponen.get("county", "Tidak terdeteksi")))
            
            if "Kecamatan" in kel_desa:
                alamat_format = f"{jalan}, Kec. {kecamatan}, {kab_kota}"
            else:
                alamat_format = f"{jalan}, Des/Kel. {kel_desa}, Kec. {kecamatan}, {kab_kota}"
                
            return alamat_format
            
        return "Alamat tidak ditemukan di peta"
    except Exception:
        return "Gagal memuat alamat (Pastikan internet aktif)"

# ==============================================================================
# PANEL UTAMA: ANTARMUKA INPUT KOORDINAT GPS
# ==============================================================================
st.subheader("📍 Posisi Koordinat GPS")
st.info("Gunakan panel di bawah ini untuk input koordinat lapangan.")

# Default titik awal berada di Kota Palu, Sulawesi Tengah
lat = st.number_input("Latitude (Lintang)", value=-0.897400, format="%.6f")
lon = st.number_input("Longitude (Bujur)", value=119.876300, format="%.6f")

# Menjalankan kalkulasi parameter TM-3 berdasarkan tabel rigid BPN yang baru
proj_tm3_custom, nama_zona_tm3 = dapatkan_proj_string_tm3(lon, lat)
alamat_lengkap = cari_alamat_detail(lat, lon)

# ==============================================================================
# PANEL KEDUA: FORMULA TRANSFORMASI KOORDINAT
# ==============================================================================
crs_asal = CRS.from_epsg(4326)
crs_tujuan = CRS.from_string(proj_tm3_custom)

# Transformasi spasial (Longitude, Latitude) -> (X/Easting, Y/Northing)
transformer = Transformer.from_crs(crs_asal, crs_tujuan, always_xy=True)
x_tm3, y_tm3 = transformer.transform(lon, lat)

st.subheader("📐 Hasil Analisis Sistem Proyeksi")
st.success(f"Lokasi terdeteksi masuk dalam cakupan **{nama_zona_tm3}**")

col1, col2 = st.columns(2)
with col1:
    st.metric(label="Koordinat X TM-3 (Easting)", value=f"{x_tm3:.3f} m")
with col2:
    st.metric(label="Koordinat Y TM-3 (Northing)", value=f"{y_tm3:.3f} m")

st.text_area("📌 Struktur Alamat Lokasi Terlacak:", value=alamat_lengkap, height=70)

# ==============================================================================
# PANEL KETIGA: PROSES WATERMARK FOTO KAMERA
# ==============================================================================
st.subheader("📷 Ambil Foto Objek Pelaporan")
foto_diambil = st.camera_input("Klik tombol di bawah untuk mengambil foto")

if foto_diambil:
    img = Image.open(foto_diambil)
    draw = ImageDraw.Draw(img)
    lebar, tinggi = img.size
    
    waktu_sekarang = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    if len(alamat_lengkap) > 75:
        alamat_baris1 = alamat_lengkap[:75]
        alamat_baris2 = alamat_lengkap[75:]
        lokasi_teks = f"Loc  : {alamat_baris1}\n       {alamat_baris2}"
        tinggi_kotak = 220
    else:
        lokasi_teks = f"Loc  : {alamat_lengkap}"
        tinggi_kotak = 200
        
    teks_watermark = (
        f"KEMENTERIAN ATR/BPN\n"
        f"Waktu: {waktu_sekarang}\n"
        f"Lat/Lon: {lat:.6f}, {lon:.6f}\n"
        f"TM3-X : {x_tm3:.3f} m | Y: {y_tm3:.3f} m\n"
        f"Sistem: {nama_zona_tm3}\n"
        f"{lokasi_teks}"
    )
    
    lebar_kotak = lebar - 20 if lebar < 620 else 600
    draw.rectangle(
        [10, tinggi - tinggi_kotak, lebar_kotak, tinggi - 10], 
        fill=(0, 0, 0, 170)
    )
    
    draw.text((25, tinggi - tinggi_kotak + 15), teks_watermark, fill=(255, 255, 255))
    
    st.subheader("🖼️ Pratinjau Foto Hasil Akhir")
    st.image(img, caption="Foto Ber-Watermark Siap Simpan", use_container_width=True)
    
    # ==============================================================================
    # PANEL KEEMPAT: EKSPOR FILE KE DEVICE
    # ==============================================================================
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    byte_im = buf.getvalue()
    
    st.download_button(
        label="💾 Simpan Foto Ber-Watermark ke Device",
        data=byte_im,
        file_name=f"BPN_TM3_{nama_zona_tm3.replace(' ', '_')}_{waktu_sekarang.replace(' ', '_').replace(':', '-')}.jpg",
        mime="image/jpeg"
    )