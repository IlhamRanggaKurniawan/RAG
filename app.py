import streamlit as st

from rag import jawab, siapkan_indeks


def tampilkan(hasil):
    st.write(hasil["jawaban"])
    if hasil["status"] == "tidak_ada":
        st.warning("Informasi tidak tersedia di dokumen.")
    else:
        if hasil["status"] == "sebagian":
            st.info("Sebagian informasi tidak tersedia.")
        st.caption("Sumber: " + "; ".join(hasil["sumber"]))


@st.cache_resource
def indeks():
    return siapkan_indeks()


st.title("Asisten Wisata Wonosobo")
koleksi = indeks()
riwayat = st.session_state.setdefault("riwayat", [])

for tanya, hasil in riwayat:
    st.chat_message("user").write(tanya)
    with st.chat_message("assistant"):
        tampilkan(hasil)

if tanya := st.chat_input("Tanya tentang wisata Wonosobo..."):
    st.chat_message("user").write(tanya)
    with st.chat_message("assistant"):
        try:
            hasil = jawab(koleksi, tanya)
        except Exception as e:
            st.error(f"Gagal: {e}")
        else:
            tampilkan(hasil)
            riwayat.append((tanya, hasil))