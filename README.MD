# Project A - RAG chatbot

## Persiapan
    pip install -r requirements.txt

API key lewat variabel lingkungan:

    $env:GEMINI_API_KEY="..."        # PowerShell

## Cara menjalankan
Letakkan 10 PDF di `dokumen_rag`, lalu:

    python rag.py            # uji 3 pertanyaan
    streamlit run app.py     # GUI

Model: `gemini-flash-latest` (LLM), `gemini-embedding-2` (embedding), ChromaDB (indeks vektor, cosine).

Alur: PDF -> teks per halaman -> buang baris kop -> chunk ~500 karakter (overlap 2 baris,
judul dan tanggal edisi ikut di tiap chunk) -> embedding -> ChromaDB -> ambil 10 chunk
-> Gemini menjawab dalam JSON (status, jawaban, nomor sumber).

Indeks dibuat ulang otomatis jika isi dokumen berubah (restart aplikasi).

### Hasil uji (periksa dan isi sendiri)
| Pertanyaan | Hasil |
|---|---|
| Daya tarik Bukit Sikunir | |
| Harga masuk Telaga Menjer | |
| Fasilitas Agrowisata Tambi | |
| Tarif Curug Sikarim | |
| Tiket Menjer dan aturan perahu | |
| Juara Piala Dunia 2018 | |

### Keterbatasan
- Penolakan pertanyaan dan pemilihan data terbaru bergantung pada LLM, tidak dijamin 100%.
- Butuh internet dan kuota API.
- PDF berupa hasil pindaian (gambar) tidak terbaca.
- Setiap pertanyaan diproses sendiri, tanpa ingatan percakapan.