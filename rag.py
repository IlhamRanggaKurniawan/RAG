import hashlib
import os
import re
import json
from pathlib import Path

import chromadb
from google import genai
from pypdf import PdfReader

DOKUMEN = Path(__file__).parent / "dokumen_rag"
SAMPAH = re.compile(r"^(WONOSOBO\s+/|RAG-\d+|Korpus RAG|DATA SIMULASI|\d{2}$)")

BASE = Path(__file__).parent
MODEL_EMBED = "gemini-embedding-2"
MODEL_LLM = "gemini-flash-latest"

client = genai.Client(http_options={"api_version": "v1beta"})

def baca_pdf() : 
    halaman = []
    for file in sorted(DOKUMEN.glob("*.pdf")) :
        for nomor, page in enumerate(PdfReader(file).pages, start=1) :
            baris = [b.strip() for b in page.extract_text().split("\n")]
            baris = [b for  b in baris if b and not SAMPAH.match(b)]
            if baris :
                halaman.append({"file": file.name, "halaman": nomor, "baris": baris})
    return halaman

def buat_chunk(halaman, ukuran=500, overlap=2) :
    chunks = []
    for h in halaman:
        kepala = "\n".join(h["baris"][:2])
        isi = h["baris"][2:]
        awal = 0
        while awal < len(isi) :
            akhir = awal

            while akhir < len(isi) and len("\n".join(isi[awal:akhir + 1])) <= ukuran :
                akhir += 1

            akhir = max(akhir, awal + 1)

            chunks.append({
                "id": f"{h["file"]}-h{h["halaman"]}-{awal}",
                "file": h["file"],
                "halaman": h["halaman"],
                "teks": kepala + "\n" + "\n".join(isi[awal:akhir])
            })

            if akhir == len(isi):
                break

            awal = max(akhir - overlap, awal + 1)
    return chunks

def embed(teks):
    hasil = client.models.embed_content(model=MODEL_EMBED, contents=teks)
    return hasil.embeddings[0].values

def siapkan_indeks():
    chunks = buat_chunk(baca_pdf())
    sidik = hashlib.md5((MODEL_EMBED + str(chunks)).encode()).hexdigest()[:12]
    db = chromadb.PersistentClient(path=str(BASE / "db"))
    koleksi = db.get_or_create_collection(
        f"wisata_{sidik}", 
        embedding_function=None,
        configuration={"hnsw": {"space": "cosine"}}
    )

    sudah_ada = set(koleksi.get()["ids"])
    for c in chunks:
        if c["id"] not in sudah_ada:
            koleksi.add(
                ids=[c["id"]],
                embeddings=[embed(f"title: {c['file']} | text: {c['teks']}")],
                documents=[c["teks"]],
                metadatas=[{"file": c["file"], "halaman": c["halaman"]}])
    return koleksi

def cari(koleksi, pertanyaan, k=10):
    hasil = koleksi.query(
        query_embeddings=[embed(f"task: question answering | query: {pertanyaan}")],
        n_results=min(k, koleksi.count())
    )
    return [{"teks" : t, **m} for t,m in zip(hasil["documents"][0], hasil["metadatas"][0])]

ATURAN = """Kamu asisten informasi wisata Wonosobo. Jawab ringkas dalam bahasa Indonesia.
1. Gunakan HANYA isi KONTEKS. Dilarang menebak.
2. Jika informasi tidak ada atau di luar cakupan, tolak dengan sopan. status = "tidak_ada".
3. Jika hanya sebagian tersedia, jawab itu dan sebutkan yang belum ada. status = "sebagian".
4. Jika data bertentangan, pakai yang edisinya lebih baru. Jika tidak bisa dipastikan, sebutkan konfliknya.
5. sumber = nomor potongan yang benar-benar dipakai.
"""

SKEMA = {
    "type": "OBJECT",
    "properties": {
        "status": {"type": "STRING", "enum": ["lengkap", "sebagian", "tidak_ada"]},
        "jawaban": {"type": "STRING"},
        "sumber": {"type": "ARRAY", "items": {"type": "INTEGER"}},
    },
    "required": ["status", "jawaban", "sumber"],
}

def jawab(koleksi, pertanyaan) :
    potongan = cari(koleksi, pertanyaan)
    konteks = "\n\n".join(
        f"[{i}] ({p["file"]}, halaman {p["halaman"]})\n{p["teks"]}"
        for i,p in enumerate(potongan, start=1)
    )

    res = client.models.generate_content(
        model=MODEL_LLM,
        contents=f"KONTEKS:\n{konteks}\n\nPERTANYAAN: {pertanyaan}",
        config={"system_instruction": ATURAN, "temperature" : 0, "response_mime_type": "application/json", "response_schema" : SKEMA}
    )
    data = json.loads(res.text)
    
    sumber = []
    if data["status"] != "tidak_ada":
        for i in data["sumber"]:
            if 1 <= i <= len(potongan):
                p = potongan[i - 1]
                s = f"{p['file']} (halaman {p['halaman']})"
                if s not in sumber:
                    sumber.append(s)
    return {"status": data["status"], "jawaban": data["jawaban"], "sumber": sumber}

if __name__ == "__main__":
    koleksi = siapkan_indeks()
    for q in ["Berapa harga masuk Telaga Menjer?",
              "Berapa tarif masuk Curug Sikarim?",
              "Siapa juara Piala Dunia 2018?"]:
        print(q, jawab(koleksi, q))