# PDF Chat AI - Boshlash Ko'rsatmasi

## 🚀 Tezkor Boshlash

### 1. Tizim Talablari

- Docker va Docker Compose o'rnatilgan bo'lishi kerak
- Minimum 8GB RAM
- 10GB bo'sh disk maydoni

### 2. Muhit O'zgaruvchilarini Sozlash

```bash
# .env.example faylini .env ga nusxalash
cp .env.example .env

# .env faylini tahrirlang va quyidagilarni o'zgartiring:
# - OPENAI_API_KEY=your_actual_api_key
# - SECRET_KEY=your-random-secret-key
# - Boshqa kerakli sozlamalar
```

### 3. Ilovani Ishga Tushirish

```bash
# Barcha xizmatlarni ishga tushirish
docker-compose up -d

# Yoki ishlab chiqish rejimida
docker-compose up

# Loglarni kuzatish
docker-compose logs -f backend
```

### 4. Ilovaga Kirish

- **Frontend**: http://localhost:3000
- **Backend API**: http://localhost:8000
- **API Hujjatlari**: http://localhost:8000/api/v1/docs
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3001 (admin/admin)

## 📝 Foydalanish

### Hujjat Yuklash

1. Frontend sahifasiga kiring
2. "Hujjat yuklash" tugmasini bosing yoki faylni sudrab oling
3. PDF, DOCX, TXT yoki ZIP formatidagi faylni tanlang
4. Hujjat avtomatik ravishda ishlanadi (2-30 soniya)

### Chat

1. Ishlangan hujjatni tanlang
2. Savolingizni yozing:
   - "Bu hujjat nima haqida?"
   - "5-betda nima yozilgan?"
   - "Asosiy xulosalar nima?"
3. AI javob beradi va manbalarni ko'rsatadi

### API Orqali Foydalanish

```bash
# Hujjat yuklash
curl -X POST http://localhost:8000/api/v1/documents/upload \
  -F "file=@document.pdf"

# Chat
curl -X POST http://localhost:8000/api/v1/chat/ \
  -H "Content-Type: application/json" \
  -d '{
    "document_id": "your-document-id",
    "question": "Bu hujjat nima haqida?"
  }'
```

## 🛠️ Muammolarni Hal Qilish

### Backend Ishlamayapti

```bash
# Loglarni tekshiring
docker-compose logs backend

# Konteynerlarni qayta ishga tushiring
docker-compose restart backend
```

### Frontend Ishlamayapti

```bash
# Node modullarini o'rnatish
docker-compose exec frontend npm install

# Qayta ishga tushirish
docker-compose restart frontend
```

### Ma'lumotlar Bazasi Muammolari

```bash
# PostgreSQL loglarni tekshiring
docker-compose logs postgres

# Ma'lumotlar bazasini qayta yaratish
docker-compose down -v
docker-compose up -d
```

## 🔧 Rivojlantirish

### Backend Rivojlantirish

```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

### Frontend Rivojlantirish

```bash
cd frontend
npm install
npm run dev
```

## 📊 Monitoring

- **Prometheus**: http://localhost:9090
  - Backend metrikalarini kuzatish
  - CPU, xotira, so'rovlar

- **Grafana**: http://localhost:3001
  - Login: admin / admin
  - Dashboard import qiling

## 🧪 Test

```bash
# Backend testlar
cd backend
pytest tests/ -v

# Frontend testlar
cd frontend
npm test
```

## 🎯 Algoritim Funksiyalari

Ushbu tizim 10 ta ilg'or algoritimdan foydalanadi:

1. **Universal Document Ingestion** - Turli formatlarni qo'llab-quvvatlash
2. **Hierarchical Semantic Chunking** - Aqlli bo'laklash
3. **Metadata-Aware Embedding** - Kontekstli vektorlashtirish
4. **Large-Scale Vector Indexing** - FAISS optimallashtirish
5. **Semantic Query Understanding** - Savol niyatini aniqlash
6. **Hybrid Retrieval (RAG 2.0)** - Qo'shma qidiruv
7. **Cross-Encoder Re-Ranking** - Aniqlikni oshirish
8. **Long-Document Reasoning** - Katta hujjatlar uchun
9. **Self-Healing Code** - Avtomatik tuzatish
10. **Continuous Self-Learning** - O'zini o'zi rivojlantirish

## 🔐 Xavfsizlik

- Ishlab chiqarishda `SECRET_KEY` ni o'zgartiring
- API kalitlarini xavfsiz saqlang
- HTTPS dan foydalaning
- CORS sozlamalarini tekshiring

## 📞 Yordam

Muammo yuzaga kelsa:
- Issues: GitHub repository
- Email: support@pdfai.uz
- Telegram: @pdfai_support

## 📄 Litsenziya

MIT License - Batafsil ma'lumot uchun LICENSE faylini ko'ring.
