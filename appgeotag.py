import streamlit as st

# Mengatur judul halaman aplikasi di browser
st.set_page_config(page_title="Geotag BPN - TM3", page_icon="📸")

st.title("📸 Aplikasi Geotag Kamera BPN (TM-3)")
st.write("Halo! Aplikasi berhasil berjalan dan terhubung dengan VS Code.")

# Tombol uji coba kamera perangkat
foto = st.camera_input("Silakan tes kamera HP / Laptop Anda:")
if foto:
    st.success("Kamera berhasil mendeteksi dan mengambil gambar!")