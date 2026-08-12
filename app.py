import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import date

import db

st.set_page_config(page_title="Money Management", page_icon="💰", layout="wide")
db.init_db()

# =========================================================
# STATE LOGIN
# =========================================================
if "user" not in st.session_state:
    st.session_state.user = None


def login_form():
    st.title("💰 Money Management")
    st.caption("Kelola pemasukan, pengeluaran, dan kantong keuanganmu.")

    tab_login, tab_register = st.tabs(["Masuk", "Daftar Akun Baru"])

    with tab_login:
        with st.form("form_login"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit = st.form_submit_button("Masuk", use_container_width=True)
            if submit:
                user = db.verify_user(username, password)
                if user:
                    st.session_state.user = user
                    st.rerun()
                else:
                    st.error("Username atau password salah.")

    with tab_register:
        with st.form("form_register"):
            nama = st.text_input("Nama Lengkap")
            new_username = st.text_input("Buat Username")
            new_password = st.text_input("Buat Password", type="password")
            confirm_password = st.text_input("Ulangi Password", type="password")
            submit_reg = st.form_submit_button("Daftar", use_container_width=True)
            if submit_reg:
                if not nama or not new_username or not new_password:
                    st.error("Semua kolom wajib diisi.")
                elif new_password != confirm_password:
                    st.error("Password tidak sama.")
                elif len(new_password) < 4:
                    st.error("Password minimal 4 karakter.")
                else:
                    ok, msg = db.create_user(new_username, new_password, nama)
                    if ok:
                        st.success(msg + " Silakan masuk lewat tab 'Masuk'.")
                    else:
                        st.error(msg)


if st.session_state.user is None:
    login_form()
    st.stop()

# =========================================================
# SETELAH LOGIN
# =========================================================
user = st.session_state.user
user_id = user["id"]

with st.sidebar:
    st.markdown(f"### 👋 Halo, {user['nama']}")
    if st.button("Keluar", use_container_width=True):
        st.session_state.user = None
        st.rerun()
    st.markdown("---")

# ---------- Ambil data kantong ----------
pockets = db.get_pockets(user_id)
pocket_names = {p["id"]: p["nama"] for p in pockets}

# =========================================================
# SIDEBAR: KELOLA KANTONG
# =========================================================
with st.sidebar.expander("👛 Kelola Kantong"):
    st.caption("Kantong = tempat uangmu berada, misal Cash, Rekening BCA, dll.")
    for p in pockets:
        st.write(f"- {p['nama']}")

    with st.form("form_kantong", clear_on_submit=True):
        nama_kantong = st.text_input("Nama Kantong Baru")
        saldo_awal = st.number_input("Saldo Awal (Rp)", min_value=0, step=10000)
        tambah_kantong = st.form_submit_button("Tambah Kantong")
        if tambah_kantong and nama_kantong:
            db.add_pocket(user_id, nama_kantong, saldo_awal)
            st.success(f"Kantong '{nama_kantong}' ditambahkan.")
            st.rerun()

    if len(pockets) > 1:
        hapus_pilihan = st.selectbox(
            "Hapus kantong",
            options=[p["id"] for p in pockets],
            format_func=lambda x: pocket_names[x],
            key="hapus_kantong_select"
        )
        if st.button("Hapus Kantong Terpilih"):
            db.delete_pocket(hapus_pilihan, user_id)
            st.warning("Kantong dan semua transaksinya dihapus.")
            st.rerun()

# =========================================================
# SIDEBAR: TAMBAH TRANSAKSI
# =========================================================
st.sidebar.markdown("---")
st.sidebar.header("➕ Tambah Transaksi")

with st.sidebar.form("form_transaksi", clear_on_submit=True):
    tipe = st.radio("Jenis", ["Pemasukan", "Pengeluaran"], horizontal=True)
    tanggal = st.date_input("Tanggal", value=date.today())
    kantong_id = st.selectbox(
        "Kantong",
        options=[p["id"] for p in pockets],
        format_func=lambda x: pocket_names[x]
    )

    if tipe == "Pemasukan":
        kategori = st.selectbox(
            "Kategori",
            ["Gaji", "Bonus", "Hadiah", "Usaha Sampingan", "Investasi", "Lainnya"]
        )
        sumber_label = "Dari mana uang masuk?"
    else:
        kategori = st.selectbox(
            "Kategori",
            ["Makanan", "Transportasi", "Belanja", "Hiburan", "Kesehatan",
             "Pendidikan", "Tagihan", "Lainnya"]
        )
        sumber_label = "Dibelanjakan untuk apa? (opsional)"

    sumber = st.text_input(sumber_label)
    jumlah = st.number_input("Jumlah (Rp)", min_value=0, step=1000)
    catatan = st.text_input("Catatan tambahan (opsional)")

    submit_trans = st.form_submit_button("Simpan Transaksi", use_container_width=True)
    if submit_trans:
        if jumlah <= 0:
            st.error("Jumlah harus lebih dari 0.")
        else:
            db.add_transaction(user_id, kantong_id, tipe, tanggal, kategori, sumber, jumlah, catatan)
            st.success("Transaksi tersimpan!")
            st.rerun()

# =========================================================
# SIDEBAR: BACKUP DATA
# =========================================================
st.sidebar.markdown("---")
st.sidebar.header("💾 Simpan Data")
st.sidebar.caption("Data otomatis tersimpan ke database setiap kamu menambah transaksi. Unduh berkala untuk cadangan pribadi.")

all_trans = db.get_transactions(user_id)
if all_trans:
    df_backup = pd.DataFrame(all_trans)[
        ["tanggal", "nama_kantong", "tipe", "kategori", "sumber", "jumlah", "catatan"]
    ]
    csv_bytes = df_backup.to_csv(index=False).encode("utf-8")
    st.sidebar.download_button(
        "⬇️ Unduh Data (CSV)",
        data=csv_bytes,
        file_name=f"transaksi_{user['username']}_{date.today()}.csv",
        mime="text/csv",
        use_container_width=True
    )
else:
    st.sidebar.info("Belum ada transaksi untuk diunduh.")

# =========================================================
# DASHBOARD UTAMA
# =========================================================
st.title("📊 Dashboard Money Management")

if not all_trans:
    st.info("Belum ada transaksi. Tambahkan pemasukan/pengeluaran lewat sidebar di sebelah kiri.")
    st.stop()

df = pd.DataFrame(all_trans)
df["tanggal"] = pd.to_datetime(df["tanggal"])
df["Bulan"] = df["tanggal"].dt.to_period("M").astype(str)

# ---------- Filter bulan ----------
bulan_list = sorted(df["Bulan"].unique(), reverse=True)
bulan_pilihan = st.selectbox("Pilih Bulan", bulan_list)
df_bulan = df[df["Bulan"] == bulan_pilihan]

total_masuk = df_bulan.loc[df_bulan["tipe"] == "Pemasukan", "jumlah"].sum()
total_keluar = df_bulan.loc[df_bulan["tipe"] == "Pengeluaran", "jumlah"].sum()
selisih = total_masuk - total_keluar

# ---------- Ringkasan bulan ini ----------
col1, col2, col3 = st.columns(3)
col1.metric("Total Pemasukan", f"Rp {total_masuk:,.0f}")
col2.metric("Total Pengeluaran", f"Rp {total_keluar:,.0f}")
col3.metric(
    "Surplus / Defisit",
    f"Rp {selisih:,.0f}",
    delta=("Surplus ✅" if selisih >= 0 else "Defisit ⚠️"),
    delta_color=("normal" if selisih >= 0 else "inverse")
)

if selisih < 0:
    st.error(f"Bulan {bulan_pilihan} pengeluaranmu lebih besar dari pemasukan (minus Rp {abs(selisih):,.0f}).")
else:
    st.success(f"Bulan {bulan_pilihan} kamu surplus Rp {selisih:,.0f}. Pertahankan!")

st.markdown("---")

# ---------- Saldo per kantong (akumulasi semua waktu, bukan hanya bulan filter) ----------
st.subheader("👛 Saldo per Kantong (Saat Ini)")
saldo_cols = st.columns(len(pockets) if pockets else 1)
for i, p in enumerate(pockets):
    df_pocket = df[df["pocket_id"] == p["id"]]
    masuk_p = df_pocket.loc[df_pocket["tipe"] == "Pemasukan", "jumlah"].sum()
    keluar_p = df_pocket.loc[df_pocket["tipe"] == "Pengeluaran", "jumlah"].sum()
    saldo = p["saldo_awal"] + masuk_p - keluar_p
    saldo_cols[i].metric(p["nama"], f"Rp {saldo:,.0f}")

st.markdown("---")

# ---------- Grafik ----------
c1, c2 = st.columns(2)

with c1:
    st.subheader("Pengeluaran per Kategori (Bulan Ini)")
    df_keluar = df_bulan[df_bulan["tipe"] == "Pengeluaran"]
    if not df_keluar.empty:
        kat_sum = df_keluar.groupby("kategori")["jumlah"].sum().reset_index()
        fig_pie = px.pie(kat_sum, values="jumlah", names="kategori", hole=0.4)
        st.plotly_chart(fig_pie, use_container_width=True)
    else:
        st.info("Belum ada pengeluaran bulan ini.")

with c2:
    st.subheader("Sumber Pemasukan (Bulan Ini)")
    df_masuk = df_bulan[df_bulan["tipe"] == "Pemasukan"]
    if not df_masuk.empty:
        sumber_sum = df_masuk.groupby("kategori")["jumlah"].sum().reset_index()
        fig_pie2 = px.pie(sumber_sum, values="jumlah", names="kategori", hole=0.4)
        st.plotly_chart(fig_pie2, use_container_width=True)
    else:
        st.info("Belum ada pemasukan bulan ini.")

st.subheader("Tren Pemasukan vs Pengeluaran per Bulan")
tren_bulanan = df.groupby(["Bulan", "tipe"])["jumlah"].sum().reset_index()
fig_bar = px.bar(tren_bulanan, x="Bulan", y="jumlah", color="tipe", barmode="group", text_auto=".2s")
st.plotly_chart(fig_bar, use_container_width=True)

# ---------- Tabel transaksi ----------
st.subheader("📋 Rincian Transaksi Bulan Ini")
tabel = df_bulan.sort_values("tanggal", ascending=False)[
    ["tanggal", "nama_kantong", "tipe", "kategori", "sumber", "jumlah", "catatan", "id"]
].rename(columns={"nama_kantong": "Kantong", "tipe": "Jenis", "kategori": "Kategori",
                   "sumber": "Sumber/Untuk", "jumlah": "Jumlah", "catatan": "Catatan", "tanggal": "Tanggal"})
st.dataframe(tabel.drop(columns=["id"]), use_container_width=True, hide_index=True)

# ---------- Hapus transaksi ----------
with st.expander("🗑️ Hapus Transaksi"):
    opsi_hapus = st.selectbox(
        "Pilih transaksi yang mau dihapus",
        options=df_bulan["id"].tolist(),
        format_func=lambda i: (
            f"{df_bulan.loc[df_bulan['id'] == i, 'tanggal'].dt.strftime('%d-%m-%Y').values[0]} - "
            f"{df_bulan.loc[df_bulan['id'] == i, 'tipe'].values[0]} - "
            f"Rp {df_bulan.loc[df_bulan['id'] == i, 'jumlah'].values[0]:,.0f}"
        )
    )
    if st.button("Hapus Transaksi Ini"):
        db.delete_transaction(opsi_hapus, user_id)
        st.rerun()

    st.markdown("---")
    st.caption("Atau hapus SEMUA transaksi kamu (tidak bisa dibatalkan):")
    if st.button("🗑️ Hapus SEMUA Transaksi Saya"):
        db.delete_all_transactions(user_id)
        st.rerun()