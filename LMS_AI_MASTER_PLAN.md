# AI DESTEKLİ LMS — PROFESSIONAL PROJECT MASTER PLAN

**Proje Adı:** AI-Powered Learning Management System  
**Proje Klasörü:** `lms-yapayzeka-final`  
**Proje Türü:** Full-Stack AI Education Platform  
**Geliştirme Ortamı:** Google Antigravity  
**Backend:** Python + FastAPI  
**Frontend:** Streamlit  
**Veritabanı:** SQLite  
**AI Entegrasyonu:** Google Gemini + Groq  
**Versiyon:** 1.0.0  
**Proje Durumu:** Geliştirme Planı

---

# 1. PROJE VİZYONU

## 1.1 Projenin Amacı

Bu projenin amacı, Python ile geliştirilmiş temel bir LMS (Learning Management System) uygulamasını, modern yapay zeka teknolojileriyle desteklenen, kullanıcı dostu, güvenli ve gerçek dünyada kullanılabilecek bir eğitim yönetim platformuna dönüştürmektir.

Sistem yalnızca kurs oluşturma ve öğrenci kaydetme işlemlerini gerçekleştirmeyecek; aynı zamanda yapay zeka yardımıyla öğrenme deneyimini kişiselleştirecektir.

Platform üç temel kullanıcı grubuna hizmet edecektir:

1. Yönetici (Admin)
2. Eğitmen (Instructor)
3. Öğrenci (Student)

Her kullanıcı rolü kendisine özel bir arayüze, yetkilere ve iş akışlarına sahip olacaktır.

## 1.2 Ürün Hedefleri

- Kullanıcıların güvenli şekilde kayıt ve giriş yapabilmesi.
- Eğitmenlerin kurs oluşturabilmesi ve yönetebilmesi.
- Öğrencilerin kurslara kayıt olabilmesi.
- Eğitim içeriklerinin sistem üzerinden sunulması.
- Öğrencilerin öğrenme ilerlemelerinin takip edilmesi.
- AI ile ders içeriklerinin özetlenmesi.
- AI ile öğrencilerin yazılı cevaplarının analiz edilmesi.
- AI destekli soru ve quiz oluşturulması.
- AI destekli kişisel öğrenme asistanı sunulması.
- Yönetici panelinde sistem istatistiklerinin görüntülenmesi.
- Uygulamanın GitHub üzerinden yönetilmesi ve buluta deploy edilmesi.

## 1.3 Projenin Portföy Değeri

Bu proje tamamlandığında aşağıdaki teknik becerileri gösterecektir:

- Python yazılım geliştirme
- Nesne yönelimli programlama
- REST API geliştirme
- FastAPI mimarisi
- Streamlit arayüz geliştirme
- SQL ve veritabanı tasarımı
- Authentication ve Authorization
- LLM API entegrasyonu
- Prompt engineering
- NLP uygulamaları
- Environment variable yönetimi
- Git ve GitHub
- Test yazımı
- Deployment
- Teknik dokümantasyon

**CV açıklaması:**

"Python, FastAPI, Streamlit ve SQLite kullanarak rol tabanlı kullanıcı yönetimi, kurs yönetimi, öğrenme takibi ve Gemini/Groq API entegrasyonuna sahip yapay zeka destekli bir LMS platformu geliştirdim. Uygulamayı test ederek bulut ortamında yayına aldım."

Bu açıklama, yalnızca ilgili özellikler gerçekten tamamlandıktan sonra kullanılmalıdır.

---

# 2. PROJE KAPSAMI

## 2.1 Temel LMS Özellikleri

### Kullanıcı Yönetimi

- Kullanıcı kaydı
- Kullanıcı girişi
- Güvenli şifre saklama
- Rol bazlı yetkilendirme
- Profil görüntüleme
- Profil güncelleme
- Kullanıcı durum yönetimi
- Oturum kapatma

### Kurs Yönetimi

- Kurs oluşturma
- Kurs düzenleme
- Kurs silme veya arşivleme
- Kurs kategorileri
- Kurs açıklamaları
- Kurs seviyeleri
- Kurs eğitmeni
- Kurs yayın durumu
- Kurs listeleme
- Kurs arama ve filtreleme

### Ders ve İçerik Yönetimi

- Kurslara ders ekleme
- Ders sıralama
- Metin tabanlı içerikler
- Video bağlantıları
- Doküman bağlantıları
- Ders açıklamaları
- Ders tamamlandı işaretleme
- İçerik yayınlama ve güncelleme

### Öğrenci Yönetimi

- Kursa kayıt olma
- Kayıtlı kursları görüntüleme
- Dersleri takip etme
- İlerleme yüzdesi
- Tamamlanan dersler
- Quiz sonuçları
- Kişisel öğrenme paneli

---

# 3. KULLANICI ROLLERİ VE YETKİLER

## 3.1 Admin

Admin sistemin genel yönetiminden sorumludur.

Yetkiler:

- Kullanıcıları görüntüleme
- Kullanıcı rollerini yönetme
- Kullanıcıları aktif/pasif yapma
- Tüm kursları görüntüleme
- Kursları yönetme
- Sistem istatistiklerini görüntüleme
- AI kullanım istatistiklerini görüntüleme
- Sistem ayarlarını yönetme

## 3.2 Instructor

Eğitmen kendi eğitim içeriklerinden sorumludur.

Yetkiler:

- Kendi kurslarını oluşturma
- Kendi kurslarını düzenleme
- Kurslara ders ekleme
- Ders içeriklerini yönetme
- AI ile içerik özeti oluşturma
- AI ile quiz hazırlama
- Kendi kurslarına kayıtlı öğrencileri görüntüleme
- Öğrenci ilerlemesini takip etme
- Öğrenci cevaplarını AI ile değerlendirme

Eğitmen başka bir eğitmenin kursunu değiştiremez.

## 3.3 Student

Öğrenci platformun öğrenme özelliklerini kullanır.

Yetkiler:

- Kursları keşfetme
- Kurslara kayıt olma
- Dersleri görüntüleme
- Ders tamamlama
- Quiz çözme
- AI öğrenme asistanını kullanma
- AI ders özeti oluşturma
- Kendi ilerlemesini görüntüleme
- Kendi quiz geçmişini görüntüleme

## 3.4 Yetki Matrisi

| Özellik | Admin | Instructor | Student |
|---|---|---|---|
| Kullanıcı yönetimi | Evet | Hayır | Hayır |
| Kurs oluşturma | Evet | Evet | Hayır |
| Kurs düzenleme | Evet | Kendi kursu | Hayır |
| Ders ekleme | Evet | Kendi kursu | Hayır |
| Kursa kayıt | İsteğe bağlı | İsteğe bağlı | Evet |
| Quiz çözme | İsteğe bağlı | İsteğe bağlı | Evet |
| AI özetleme | Evet | Evet | Evet |
| AI quiz üretme | Evet | Evet | Hayır |
| AI öğrenme asistanı | Evet | Evet | Evet |
| Sistem analitiği | Evet | Hayır | Hayır |
| Kendi ilerlemesi | Evet | Evet | Evet |

Tüm yetki kontrolleri FastAPI backend üzerinde uygulanmalıdır. Streamlit arayüzünde buton gizlemek tek başına güvenlik sağlamaz.

---

# 4. GENEL SİSTEM MİMARİSİ

## 4.1 Mimari Yaklaşım

Proje modüler, katmanlı ve API merkezli bir mimariye sahip olacaktır.

```text
             KULLANICI
                 |
                 v
       STREAMLIT FRONTEND
                 |
                 v
           FASTAPI API
                 |
       +---------+---------+
       |         |         |
       v         v         v
    AUTH      LMS CORE   AI SERVICE
       |         |         |
       |         |         +----> GEMINI API
       |         |         |
       |         |         +----> GROQ API
       |         |
       v         v
        DATABASE LAYER
                 |
                 v
             SQLITE
```

## 4.2 Katmanların Sorumlulukları

### Streamlit

- Kullanıcı arayüzü
- Formlar
- Dashboard
- Kurs sayfaları
- Quiz ekranları
- AI asistanı ekranı
- Backend API ile iletişim

### FastAPI

- REST endpoint'leri
- Kullanıcı doğrulama
- Yetkilendirme
- Veri doğrulama
- Kurs işlemleri
- Öğrenci kayıt işlemleri
- Quiz işlemleri
- AI isteklerinin yönetimi

### AI Service

- Gemini entegrasyonu
- Groq entegrasyonu
- Prompt yönetimi
- AI yanıtlarını doğrulama
- AI hata yönetimi
- Token kullanım bilgileri
- AI sağlayıcı seçimi

### Database

- Kullanıcı kayıtları
- Kurs bilgileri
- Ders içerikleri
- Öğrenci kayıtları
- İlerleme kayıtları
- Quiz sonuçları
- AI kullanım geçmişi

## 4.3 Temel Mimari Kurallar

1. Streamlit doğrudan veritabanına erişmemelidir.
2. Veritabanı işlemleri backend katmanında yapılmalıdır.
3. AI API anahtarları frontend tarafına gönderilmemelidir.
4. Kullanıcı yetkileri backend üzerinde doğrulanmalıdır.
5. AI servisleri LMS iş mantığından ayrılmalıdır.
6. API yanıtları standart ve tutarlı olmalıdır.
7. Kodlar modüler ve yeniden kullanılabilir olmalıdır.
8. Kullanıcı girdileri doğrulanmalıdır.
9. Hatalar kontrollü biçimde yönetilmelidir.
10. Sistem yerel ortamda çalıştıktan sonra deploy edilmelidir.

---

# 5. PROJE KLASÖR YAPISI

Mevcut dosya yapısı korunacak ve profesyonel bir projeye uygun biçimde genişletilecektir.

```text
lms-yapayzeka-final/
│
├── app.py
├── ai_service.py
├── database.py
├── models.py
├── requirements.txt
├── .env
├── .env.example
├── .gitignore
├── README.md
│
├── backend/
│   ├── __init__.py
│   ├── main.py
│   │
│   ├── api/
│   │   ├── __init__.py
│   │   ├── auth.py
│   │   ├── users.py
│   │   ├── courses.py
│   │   ├── lessons.py
│   │   ├── enrollments.py
│   │   ├── progress.py
│   │   ├── quizzes.py
│   │   ├── ai.py
│   │   └── analytics.py
│   │
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py
│   │   ├── security.py
│   │   ├── dependencies.py
│   │   └── exceptions.py
│   │
│   ├── services/
│   │   ├── __init__.py
│   │   ├── auth_service.py
│   │   ├── course_service.py
│   │   ├── lesson_service.py
│   │   ├── enrollment_service.py
│   │   ├── progress_service.py
│   │   ├── quiz_service.py
│   │   └── analytics_service.py
│   │
│   └── schemas/
│       ├── __init__.py
│       ├── auth.py
│       ├── user.py
│       ├── course.py
│       ├── lesson.py
│       ├── enrollment.py
│       ├── quiz.py
│       └── ai.py
│
├── frontend/
│   ├── __init__.py
│   │
│   ├── pages/
│   │   ├── 1_Dashboard.py
│   │   ├── 2_Courses.py
│   │   ├── 3_My_Learning.py
│   │   ├── 4_AI_Assistant.py
│   │   ├── 5_Quizzes.py
│   │   ├── 6_Instructor.py
│   │   ├── 7_Admin.py
│   │   └── 8_Profile.py
│   │
│   ├── components/
│   │   ├── navbar.py
│   │   ├── sidebar.py
│   │   ├── course_card.py
│   │   ├── progress_card.py
│   │   ├── quiz_component.py
│   │   └── ai_chat.py
│   │
│   ├── services/
│   │   └── api_client.py
│   │
│   └── styles/
│       └── theme.py
│
├── ai/
│   ├── __init__.py
│   ├── providers/
│   │   ├── __init__.py
│   │   ├── base_provider.py
│   │   ├── gemini_provider.py
│   │   └── groq_provider.py
│   │
│   ├── prompts/
│   │   ├── summary_prompt.py
│   │   ├── quiz_prompt.py
│   │   ├── feedback_prompt.py
│   │   └── tutor_prompt.py
│   │
│   └── utils/
│       ├── response_parser.py
│       └── token_tracker.py
│
├── tests/
│   ├── conftest.py
│   ├── test_auth.py
│   ├── test_courses.py
│   ├── test_enrollments.py
│   ├── test_progress.py
│   ├── test_quizzes.py
│   ├── test_ai_service.py
│   └── test_permissions.py
│
├── scripts/
│   ├── init_db.py
│   └── seed_data.py
│
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API.md
│   ├── DATABASE.md
│   ├── AI_FEATURES.md
│   ├── SECURITY.md
│   └── DEPLOYMENT.md
│
├── .streamlit/
│   └── config.toml
│
└── .github/
    └── workflows/
        └── tests.yml
```

## 5.1 Mevcut Dosyaların Korunması

Aşağıdaki dosyalar projede mutlaka korunmalıdır:

**app.py**

Streamlit uygulamasının ana giriş noktasıdır. Sayfa yönlendirmelerini, başlangıç konfigürasyonunu ve oturum durumunu yönetir.

**ai_service.py**

AI servisinin ana erişim katmanıdır. Gemini ve Groq işlemlerini `ai/` klasöründeki sağlayıcı sınıflarına yönlendirir.

**database.py**

SQLite bağlantısını, SQLAlchemy oturum yönetimini ve veritabanı başlangıç işlemlerini yönetir.

**models.py**

SQLAlchemy ORM modellerini içerir. Modeller ileride ayrı dosyalara taşınabilecek şekilde düzenli tutulmalıdır.

**requirements.txt**

Projenin Python bağımlılıklarını içerir.

**.env**

Yerel ortamda gizli anahtarları ve yapılandırma değişkenlerini saklar.

**README.md**

Projenin tanıtımını, kurulumunu ve kullanımını açıklar.

### Önemli

Antigravity, mevcut çalışan kodları silerek projeyi sıfırdan oluşturmamalıdır.

Öncelikle mevcut dosyaları analiz etmeli, ardından geriye dönük uyumluluğu mümkün olduğunca koruyarak geliştirmelidir.

---

# 6. VERİTABANI TASARIMI

## 6.1 Veritabanı Teknolojisi

Başlangıç veritabanı SQLite olacaktır.

ORM için SQLAlchemy kullanılacaktır.

Veritabanı şeması daha sonra PostgreSQL'e taşınabilecek şekilde tasarlanmalıdır.

## 6.2 Users Tablosu

```text
users
-----
id
full_name
email
password_hash
role
is_active
created_at
updated_at
```

Kurallar:

- `id` primary key olmalıdır.
- `email` unique olmalıdır.
- Şifreler düz metin saklanmamalıdır.
- Rol değeri `admin`, `instructor` veya `student` olmalıdır.
- Yeni kayıt olan kullanıcı varsayılan olarak `student` rolü almalıdır.
- Admin rolü kullanıcı tarafından seçilememelidir.

## 6.3 Courses Tablosu

```text
courses
-------
id
title
description
category
level
instructor_id
thumbnail_url
status
created_at
updated_at
```

Kurs durumları:

- draft
- published
- archived

## 6.4 Lessons Tablosu

```text
lessons
-------
id
course_id
title
content
video_url
document_url
position
is_published
created_at
updated_at
```

Her ders bir kursa bağlı olacaktır.

Derslerin sıralaması `position` alanıyla yönetilecektir.

## 6.5 Enrollments Tablosu

```text
enrollments
-----------
id
user_id
course_id
enrolled_at
status
```

Aynı öğrenci aynı kursa birden fazla aktif kayıt oluşturamamalıdır.

`user_id` ve `course_id` birleşimi için unique constraint kullanılmalıdır.

## 6.6 Lesson Progress Tablosu

```text
lesson_progress
---------------
id
user_id
lesson_id
is_completed
completed_at
```

Bir öğrenci için her dersin tek bir ilerleme kaydı olmalıdır.

Kurs ilerlemesi:

```text
Progress (%) =
Completed Published Lessons
/
Total Published Lessons
*
100
```

Ders sayısı sıfırsa ilerleme yüzde sıfır kabul edilmelidir.

## 6.7 Quizzes Tablosu

```text
quizzes
-------
id
course_id
lesson_id
title
created_by
is_ai_generated
created_at
```

## 6.8 Questions Tablosu

```text
questions
---------
id
quiz_id
question_text
question_type
options_json
correct_answer
explanation
points
```

İlk sürümde çoktan seçmeli sorular desteklenecektir.

## 6.9 Quiz Attempts Tablosu

```text
quiz_attempts
-------------
id
quiz_id
user_id
score
max_score
started_at
completed_at
```

## 6.10 Quiz Answers Tablosu

```text
quiz_answers
------------
id
attempt_id
question_id
student_answer
is_correct
earned_points
ai_feedback
```

## 6.11 AI Usage Logs Tablosu

```text
ai_usage_logs
-------------
id
user_id
feature
provider
model_name
input_tokens
output_tokens
status
created_at
```

Bu tablo sayesinde AI özelliklerinin kullanım sıklığı takip edilecektir.

Hassas öğrenci metinleri varsayılan olarak bu tabloda saklanmamalıdır.

---

# 7. AUTHENTICATION VE GÜVENLİK

## 7.1 Authentication

Kullanıcı giriş sistemi FastAPI üzerinden geliştirilecektir.

Tercih edilen yaklaşım:

- OAuth2 Password Flow
- JWT Access Token
- Güvenli parola hashleme
- Rol tabanlı yetkilendirme

Parola hashleme için Argon2id kullanılmalıdır.

## 7.2 API Güvenliği

- Korunan endpoint'lerde token doğrulaması
- Yetkisiz erişimlerde 401
- Yetki yetersizliğinde 403
- Kullanıcı girdilerinin Pydantic ile doğrulanması
- SQLAlchemy üzerinden güvenli sorgular
- Login endpoint'inde rate limiting
- AI endpoint'lerinde kullanım limitleri
- Hata mesajlarında gizli bilgilerin gösterilmemesi

## 7.3 Token Yönetimi

Token'lar Streamlit oturumunda kontrollü şekilde tutulmalıdır.

Token süresi dolduğunda yeniden giriş istenmelidir.

Token değerleri loglara yazılmamalıdır.

Üretim ortamında HTTPS kullanılmalıdır.

## 7.4 API Key Güvenliği

`.env` örneği:

```env
APP_ENV=development
DATABASE_URL=sqlite:///./lms.db

GEMINI_API_KEY=your_gemini_api_key
GROQ_API_KEY=your_groq_api_key

JWT_SECRET_KEY=replace_with_a_strong_random_secret
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=30

AI_PROVIDER=gemini
AI_MODEL=configure_supported_model

BACKEND_URL=http://localhost:8000
```

Gerçek API anahtarları GitHub'a yüklenmemelidir.

`.env.example` yalnızca örnek değişken adlarını içermelidir.

Deployment ortamında platformun secret yönetim sistemi kullanılmalıdır.

---

# 8. FASTAPI BACKEND TASARIMI

## 8.1 API Standartları

Base URL:

```text
/api/v1
```

FastAPI dokümantasyonu:

```text
/docs
/redoc
```

## 8.2 Authentication Endpoint'leri

| Method | Endpoint | İşlev |
|---|---|---|
| POST | /auth/register | Kullanıcı kaydı |
| POST | /auth/login | Giriş |
| GET | /auth/me | Aktif kullanıcı |
| POST | /auth/logout | İstemci oturumunu sonlandırma |

JWT kullanıldığında logout işlemi varsayılan olarak istemcide token silinmesiyle yapılır. Sunucu tarafında anında iptal istenirse token revocation mekanizması eklenmelidir.

## 8.3 Course Endpoint'leri

| Method | Endpoint | İşlev |
|---|---|---|
| GET | /courses | Kurs listesi |
| GET | /courses/{id} | Kurs detayı |
| POST | /courses | Kurs oluşturma |
| PATCH | /courses/{id} | Kurs güncelleme |
| DELETE | /courses/{id} | Kurs arşivleme |
| GET | /courses/my | Eğitmenin kursları |

## 8.4 Lesson Endpoint'leri

```text
GET    /courses/{id}/lessons
POST   /courses/{id}/lessons
GET    /lessons/{id}
PATCH  /lessons/{id}
DELETE /lessons/{id}
```

## 8.5 Enrollment Endpoint'leri

```text
POST /enrollments
GET  /enrollments/me
GET  /enrollments/course/{id}
```

## 8.6 Progress Endpoint'leri

```text
POST /progress/lessons/{id}/complete
GET  /progress/courses/{id}
GET  /progress/me
```

## 8.7 Quiz Endpoint'leri

```text
GET  /quizzes/{id}
POST /quizzes
POST /quizzes/{id}/submit
GET  /quizzes/{id}/results
GET  /quizzes/my-attempts
```

## 8.8 AI Endpoint'leri

```text
POST /ai/summarize
POST /ai/generate-quiz
POST /ai/analyze-answer
POST /ai/tutor
GET  /ai/usage
```

Tüm AI endpoint'leri authentication ve yetki kontrolünden geçmelidir.

---

# 9. AI ENTEGRASYON MİMARİSİ

## 9.1 Desteklenen Sağlayıcılar

İlk sürümde iki AI sağlayıcısı desteklenecektir:

1. Google Gemini
2. Groq

Model isimleri kod içerisine sabitlenmemelidir.

Model seçimi konfigürasyon üzerinden yapılmalıdır.

## 9.2 Provider Pattern

Her sağlayıcı ortak bir arayüz uygulamalıdır.

```python
class BaseAIProvider:
    def generate(self, prompt: str) -> str:
        raise NotImplementedError
```

Gemini ve Groq sağlayıcıları bu arayüzü uygulayacaktır.

## 9.3 AI Service Sorumlulukları

- Aktif sağlayıcıyı belirleme
- Prompt hazırlama
- Sağlayıcıya istek gönderme
- Yanıtı alma
- Yanıt formatını doğrulama
- Hata durumlarını yönetme
- Kullanım istatistiklerini kaydetme

## 9.4 Sağlayıcı Hataları

Aşağıdaki durumlar ele alınmalıdır:

- API anahtarı eksik
- API anahtarı geçersiz
- Kota aşımı
- Timeout
- Model kullanılamıyor
- Yanıt formatı geçersiz
- Ağ bağlantısı hatası

Alternatif sağlayıcıya geçiş yalnızca ilgili sağlayıcı yapılandırılmışsa yapılmalıdır.

Hata durumunda kullanıcıya anlaşılır bir mesaj gösterilmelidir.

---

# 10. AI ÖZELLİKLERİ

## 10.1 AI Ders Özeti

### Amaç

Uzun ders içeriklerini öğrencinin kolay anlayabileceği kısa ve düzenli özetlere dönüştürmek.

### Girdi

- Ders başlığı
- Ders içeriği
- İstenen özet uzunluğu
- Öğrenci seviyesi

### Çıktı

- Kısa özet
- Anahtar kavramlar
- Önemli bilgiler
- Öğrenme kazanımları

### Örnek

Kullanıcı:

"Bu Python dersini başlangıç seviyesinde özetle."

AI:

- Python değişkenleri veri saklamak için kullanılır.
- Temel veri tipleri int, float, str ve bool'dur.
- Değişken tanımlarken tür belirtmek zorunlu değildir.

### Kurallar

AI yalnızca yetkili kullanıcının erişebildiği ders içeriğini işlemelidir.

Özet, orijinal dersin yerine geçmemelidir.

---

## 10.2 AI Quiz Generator

### Amaç

Ders içeriklerinden otomatik çoktan seçmeli sorular üretmek.

### Girdi

- Ders içeriği
- Soru sayısı
- Zorluk seviyesi
- Dil

### Çıktı

Her soru için:

```json
{
  "question": "Python'da liste hangi sembolle tanımlanır?",
  "options": [
    "{}",
    "[]",
    "()",
    "<>"
  ],
  "correct_answer": 1,
  "explanation": "Python listeleri köşeli parantez ile tanımlanır.",
  "difficulty": "easy"
}
```

### Kurallar

- JSON formatı Pydantic ile doğrulanmalıdır.
- Soru sayısı sınırlandırılmalıdır.
- Doğru cevap geçerli seçeneklerden biri olmalıdır.
- Boş soru kabul edilmemelidir.
- AI tarafından üretilen quiz eğitmen tarafından gözden geçirilmelidir.
- Sorular kaydedilmeden önce doğrulanmalıdır.

---

## 10.3 AI Answer Analysis

### Amaç

Öğrencilerin açık uçlu cevaplarına açıklayıcı geri bildirim sağlamak.

### Girdi

- Soru
- Referans cevap
- Öğrenci cevabı
- Değerlendirme kriterleri

### Çıktı

```json
{
  "score": 80,
  "strengths": [
    "Temel kavram doğru açıklanmış."
  ],
  "improvements": [
    "Bir örnek eklenebilir."
  ],
  "feedback": "Cevap genel olarak doğru ancak daha ayrıntılı olabilir."
}
```

### Kurallar

- Puan 0 ile 100 arasında olmalıdır.
- AI değerlendirmesi öneri niteliğinde olmalıdır.
- Kritik notlandırma kararlarında eğitmen onayı aranmalıdır.
- AI geri bildirimi açıklanabilir olmalıdır.

---

## 10.4 AI Learning Assistant

### Amaç

Öğrencinin ders sırasında soru sorabileceği bir öğrenme asistanı geliştirmek.

### Örnek Kullanım

Öğrenci:

"Python'da for ve while arasındaki fark nedir?"

AI:

"For döngüsü genellikle belirli bir koleksiyon üzerinde işlem yapmak için kullanılır. While döngüsü ise bir koşul doğru olduğu sürece çalışır."

### Özellikler

- Ders odaklı soru-cevap
- Konu açıklama
- Örnek oluşturma
- Kavram karşılaştırma
- Adım adım problem çözme
- Öğrencinin seviyesine göre açıklama

### Sınırlar

- Öğrencinin erişemediği kurs içerikleri kullanılmamalıdır.
- AI tarafından üretilen bilgiler kesin doğru kabul edilmemelidir.
- Prompt injection girişimlerine karşı sistem talimatları korunmalıdır.
- AI yanıtları ile ders kaynakları birbirinden ayırt edilebilmelidir.

İlk sürümde asistan, seçilen dersin içeriği ve kullanıcı sorusuyla çalışacaktır.

İleriki sürümlerde RAG tabanlı bilgi erişimi eklenebilir.

---

# 11. STREAMLIT FRONTEND TASARIMI

## 11.1 Tasarım Hedefi

Arayüz modern bir eğitim SaaS platformu görünümünde olmalıdır.

Tasarım özellikleri:

- Temiz ve sade
- Profesyonel
- Kolay gezinilebilir
- Tutarlı renk sistemi
- Kart tabanlı düzen
- Anlaşılır ikonlar
- Okunabilir tipografi
- Responsive yerleşim
- Açık ve koyu tema desteği

## 11.2 Renk Sistemi

Önerilen renkler:

```text
Primary:       #2563EB
Secondary:     #0F172A
Accent:        #14B8A6
Background:    #F8FAFC
Surface:       #FFFFFF
Text:          #0F172A
Muted Text:    #64748B
Success:       #16A34A
Warning:       #F59E0B
Error:         #DC2626
```

## 11.3 Giriş Ekranı

Bileşenler:

- LMS logosu
- E-posta alanı
- Şifre alanı
- Giriş butonu
- Kayıt ol bağlantısı
- Hata mesajları
- Yükleniyor durumu

## 11.4 Dashboard

Dashboard kullanıcı rolüne göre değişmelidir.

### Student Dashboard

Kartlar:

- Kayıtlı kurslar
- Tamamlanan dersler
- Ortalama quiz puanı
- Öğrenme ilerlemesi

Ek bölümler:

- Öğrenmeye devam et
- Son aktiviteler
- Önerilen kurslar
- AI asistanına hızlı erişim

### Instructor Dashboard

Kartlar:

- Toplam kurs
- Toplam öğrenci kaydı
- Yayındaki kurslar
- Oluşturulan quizler

Ek bölümler:

- Kurs yönetimi
- Öğrenci ilerlemesi
- AI içerik araçları

### Admin Dashboard

Kartlar:

- Toplam kullanıcı
- Toplam kurs
- Toplam kayıt
- AI istek sayısı

Ek bölümler:

- Kullanıcı yönetimi
- Kurs denetimi
- Sistem aktivitesi
- AI kullanım istatistikleri

## 11.5 Kurs Kartları

Her kurs kartında:

- Kurs görseli
- Kurs başlığı
- Kategori
- Seviye
- Eğitmen adı
- Ders sayısı
- İlerleme durumu
- Detay butonu

## 11.6 Ders Ekranı

Ders ekranı şu bölümlerden oluşmalıdır:

- Kurs başlığı
- Ders listesi
- Aktif ders içeriği
- Video veya doküman bağlantısı
- AI ile özetle butonu
- AI asistana sor butonu
- Dersi tamamla butonu
- Sonraki ders butonu

## 11.7 AI Asistan Ekranı

- Sohbet geçmişi
- Kullanıcı mesaj alanı
- AI cevap alanı
- Aktif ders bilgisi
- Yükleniyor göstergesi
- Hata bildirimleri
- Sohbeti temizleme

## 11.8 Quiz Ekranı

- Quiz başlığı
- Soru sayısı
- Çoktan seçmeli sorular
- Cevap gönderme
- Sonuç ekranı
- Puan bilgisi
- Doğru/yanlış analizi
- Açıklamalar

---

# 12. İŞ AKIŞLARI

## 12.1 Öğrenci Akışı

```text
Kayıt Ol
   |
   v
Giriş Yap
   |
   v
Dashboard
   |
   v
Kursları Keşfet
   |
   v
Kursa Kaydol
   |
   v
Dersleri Görüntüle
   |
   +----> AI Özet Al
   |
   +----> AI Asistana Sor
   |
   v
Dersi Tamamla
   |
   v
Quiz Çöz
   |
   v
Sonuçları Görüntüle
   |
   v
İlerlemeyi Takip Et
```

## 12.2 Eğitmen Akışı

```text
Giriş Yap
   |
   v
Instructor Dashboard
   |
   v
Kurs Oluştur
   |
   v
Ders Ekle
   |
   v
AI ile Quiz Üret
   |
   v
Soruları Kontrol Et
   |
   v
Kursu Yayınla
   |
   v
Öğrenci İlerlemesini İzle
```

## 12.3 Admin Akışı

```text
Giriş Yap
   |
   v
Admin Dashboard
   |
   +----> Kullanıcı Yönetimi
   |
   +----> Kurs Yönetimi
   |
   +----> Sistem İstatistikleri
   |
   +----> AI Kullanım Takibi
```

---

# 13. KULLANILACAK KÜTÜPHANELER

Temel Python bağımlılıkları:

```text
streamlit
fastapi
uvicorn[standard]
sqlalchemy
pydantic
pydantic-settings
python-dotenv
httpx
python-multipart
PyJWT
pwdlib[argon2]
google-genai
groq
pandas
plotly
pytest
pytest-asyncio
```

Geliştirme sırasında uyumlu sürümler doğrulanmalı ve dağıtıma çıkmadan önce bağımlılıklar kilitlenmelidir.

Kullanılmayan kütüphaneler projeye eklenmemelidir.

---

# 14. TEST STRATEJİSİ

## 14.1 Authentication Testleri

- Kullanıcı kaydı başarılı
- Aynı e-posta ile tekrar kayıt engelleniyor
- Yanlış şifre reddediliyor
- Geçerli token kabul ediliyor
- Geçersiz token reddediliyor
- Yetkisiz kullanıcı korunan endpoint'e erişemiyor

## 14.2 Course Testleri

- Eğitmen kurs oluşturabiliyor
- Öğrenci kurs oluşturamıyor
- Eğitmen yalnızca kendi kursunu düzenleyebiliyor
- Kurs listesi doğru dönüyor
- Arşivlenen kurs yeni kayıtlara kapatılıyor

## 14.3 Enrollment Testleri

- Öğrenci kursa kaydolabiliyor
- Aynı kursa tekrar kayıt engelleniyor
- Öğrenci kendi kurslarını görebiliyor
- Başka öğrencinin özel verilerine erişemiyor

## 14.4 Quiz Testleri

- Quiz soruları doğru yükleniyor
- Cevaplar doğru değerlendiriliyor
- Puan hesaplaması doğru
- Sonuçlar veritabanına kaydediliyor
- Öğrenci başka öğrencinin sonucuna erişemiyor

## 14.5 AI Testleri

- Geçerli istek işleniyor
- Eksik API key kontrol ediliyor
- Timeout yönetiliyor
- Geçersiz JSON reddediliyor
- AI kullanım kaydı oluşturuluyor
- Sağlayıcı hataları kontrollü ele alınıyor

Testlerde gerçek AI API çağrıları yerine mock provider kullanılmalıdır.

---

# 15. GELİŞTİRME AŞAMALARI

## PHASE 1 — PROJECT FOUNDATION

Hedef: Projenin teknik temelini oluşturmak.

Görevler:

- Mevcut projeyi analiz et
- Klasör yapısını oluştur
- Python sanal ortamını yapılandır
- requirements.txt hazırla
- .env.example oluştur
- .gitignore oluştur
- FastAPI başlangıcını oluştur
- Streamlit başlangıcını oluştur
- SQLite bağlantısını oluştur
- Health check endpoint'i ekle

**Kabul kriteri:** Streamlit ve FastAPI yerel ortamda hatasız açılmalı, API veritabanına bağlanabilmelidir.

## PHASE 2 — AUTHENTICATION

Görevler:

- User modeli
- Kayıt sistemi
- Login sistemi
- Şifre hashleme
- JWT doğrulama
- Rol kontrolü
- Streamlit login ekranı
- Oturum yönetimi

**Kabul kriteri:** Üç rolün yetkileri backend üzerinde doğrulanmalı, yetkisiz erişimler engellenmelidir.

## PHASE 3 — LMS CORE

Görevler:

- Course modeli
- Lesson modeli
- Enrollment modeli
- Course CRUD
- Lesson CRUD
- Kurs kayıt sistemi
- Kurs listeleme
- Kurs detay ekranı
- Eğitmen paneli

**Kabul kriteri:** Eğitmen kurs oluşturup yayınlayabilmeli, öğrenci yayınlanmış kursa kaydolabilmelidir.

## PHASE 4 — LEARNING PROGRESS

Görevler:

- Ders tamamlama
- İlerleme hesaplama
- Öğrenci dashboard
- Öğrenme geçmişi
- İlerleme kartları

**Kabul kriteri:** Öğrencinin tamamladığı dersler ve kurs ilerleme yüzdesi doğru görüntülenmelidir.

## PHASE 5 — AI INTEGRATION

Görevler:

- Gemini provider
- Groq provider
- AI service
- Prompt şablonları
- Ders özetleme
- AI quiz oluşturma
- Cevap analizi
- AI tutor
- AI kullanım kayıtları

**Kabul kriteri:** En az bir yapılandırılmış AI sağlayıcısıyla tüm temel AI özellikleri çalışmalı, hatalar güvenli şekilde ele alınmalıdır.

## PHASE 6 — QUIZ SYSTEM

Görevler:

- Quiz modelleri
- Soru yönetimi
- Quiz çözme
- Puan hesaplama
- Sonuç ekranı
- Quiz geçmişi
- AI quiz üretim bağlantısı

**Kabul kriteri:** Öğrenci quiz çözebilmeli ve sonucu kalıcı olarak kaydedilmelidir.

## PHASE 7 — PROFESSIONAL UI

Görevler:

- Tasarım sistemi
- Sidebar
- Navbar
- Dashboard kartları
- Kurs kartları
- Grafikler
- AI sohbet ekranı
- Hata ve loading durumları
- Rol bazlı navigasyon

**Kabul kriteri:** Tüm ana iş akışları tutarlı ve anlaşılır bir arayüzle tamamlanabilmelidir.

## PHASE 8 — TESTING AND SECURITY

Görevler:

- Unit testler
- API integration testleri
- Yetki testleri
- AI mock testleri
- Hata yönetimi
- API key güvenliği
- Rate limiting
- Veri doğrulama
- Kod temizliği

**Kabul kriteri:** Kritik testler başarılı olmalı ve bilinen yüksek riskli güvenlik açıkları giderilmelidir.

## PHASE 9 — DEPLOYMENT

Görevler:

- GitHub repository
- README
- Environment configuration
- Backend deployment
- Frontend deployment
- HTTPS
- Production API URL
- Smoke test
- Demo hesapları veya demo verileri

**Kabul kriteri:** Canlı uygulamada giriş, kurs görüntüleme, kayıt, ilerleme ve AI özellikleri uçtan uca çalışmalıdır.

---

# 16. DEPLOYMENT STRATEJİSİ

## 16.1 GitHub

Repository adı:

```text
ai-powered-lms
```

Repository içerisinde bulunması gerekenler:

- Kaynak kod
- README.md
- requirements.txt
- .env.example
- Testler
- Mimari dokümanlar
- Kurulum talimatları
- Ekran görüntüleri

## 16.2 Deployment Mimarisi

```text
GitHub Repository
       |
       +----> Streamlit Frontend
       |
       +----> FastAPI Backend
                    |
                    +----> Database
                    |
                    +----> Gemini / Groq
```

Streamlit ve FastAPI ayrı servisler olarak yayınlanabilir.

Önemli: SQLite dosyası kalıcı disk sunmayan bir platformda veri kaybına neden olabilir. Gerçek çok kullanıcılı production dağıtımında kalıcı depolama sağlayan bir ortam veya PostgreSQL tercih edilmelidir.

## 16.3 Production Kontrolleri

- HTTPS aktif
- Secret'lar platform üzerinden tanımlı
- Debug bilgileri kapalı
- API URL doğru
- CORS yalnızca gerekli origin'lere açık
- Veritabanı kalıcı
- Hata logları çalışıyor
- Health endpoint çalışıyor
- AI API çağrıları çalışıyor
- Demo akışı test edilmiş

---

# 17. README.MD STANDARDI

README aşağıdaki bölümleri içermelidir:

1. Proje başlığı
2. Proje açıklaması
3. Özellikler
4. Kullanılan teknolojiler
5. Mimari diyagram
6. Ekran görüntüleri
7. Kurulum
8. Environment değişkenleri
9. Veritabanı kurulumu
10. Backend başlatma
11. Frontend başlatma
12. API dokümantasyonu
13. Test komutları
14. Deployment
15. Geliştirme yol haritası

## Yerel Çalıştırma

```bash
python -m venv .venv
```

Sanal ortam aktif edildikten sonra:

```bash
pip install -r requirements.txt
```

Veritabanı:

```bash
python -m scripts.init_db
```

Backend:

```bash
uvicorn backend.main:app --reload
```

Frontend:

```bash
streamlit run app.py
```

Adresler:

```text
Frontend:
http://localhost:8501

Backend:
http://localhost:8000

API Docs:
http://localhost:8000/docs
```

---

# 18. ANTIGRAVITY GELİŞTİRME TALİMATLARI

Bu bölüm Antigravity'nin proje üzerinde çalışırken izlemesi gereken temel kuralları tanımlar.

## 18.1 Genel Kurallar

1. Mevcut proje yapısını koru.
2. Çalışan kodu gereksiz yere yeniden yazma.
3. Kodları modüler geliştir.
4. Her modülün tek bir ana sorumluluğu olsun.
5. FastAPI ile Streamlit katmanlarını ayır.
6. Streamlit üzerinden doğrudan SQL sorgusu çalıştırma.
7. API key'leri kaynak koda yazma.
8. Python type hint kullan.
9. Pydantic şemaları kullan.
10. Tekrarlanan kodları ortak fonksiyonlara taşı.
11. Hataları kullanıcı dostu şekilde göster.
12. Test edilebilir kod yaz.
13. Her aşamadan sonra testleri çalıştır.
14. Çalışan özellikleri bozma.
15. Gereksiz bağımlılık ekleme.
16. Yeni özellikleri küçük ve doğrulanabilir adımlarla geliştir.
17. Her aşamanın sonunda yapılan değişiklikleri raporla.
18. Tamamlanmamış özellikleri tamamlandı olarak işaretleme.

## 18.2 Kod Kalitesi

Kod standartları:

- PEP 8
- Type hints
- Anlaşılır fonksiyon isimleri
- Kısa ve odaklı fonksiyonlar
- Açıklayıcı hata mesajları
- Merkezi konfigürasyon
- Güvenli veritabanı işlemleri
- Katmanlar arası bağımlılıkların kontrolü

## 18.3 Mimari Disiplin

Antigravity aşağıdaki ayrımı korumalıdır:

```text
Frontend
    |
    v
API Routes
    |
    v
Business Services
    |
    +----> Database
    |
    +----> AI Services
```

Frontend yalnızca API ile iletişim kurmalıdır.

API route'ları iş mantığıyla aşırı doldurulmamalıdır.

İş mantığı servis katmanında tutulmalıdır.

## 18.4 Her Faz Sonunda Rapor

Her geliştirme aşaması sonunda aşağıdaki bilgiler sunulmalıdır:

```text
PHASE:
STATUS:

CREATED FILES:
MODIFIED FILES:

IMPLEMENTED FEATURES:

TEST RESULTS:

KNOWN ISSUES:

NEXT PHASE:
```

Test çalıştırılmadıysa açıkça belirtilmelidir.

---

# 19. ANTIGRAVITY MASTER PROMPT

Aşağıdaki talimatlar Antigravity'ye projenin ana geliştirme görevi olarak verilebilir.

## ROLE

You are a senior Python software engineer, FastAPI backend architect, Streamlit UI developer, database designer, AI integration engineer, and software quality specialist.

Your mission is to transform an existing Python LMS project into a professional, modular, secure, AI-powered Learning Management System.

## PROJECT CONTEXT

The project is called `lms-yapayzeka-final`.

The existing root files must be preserved:

- app.py
- ai_service.py
- database.py
- models.py
- requirements.txt
- .env
- README.md

You may extend the project structure with backend, frontend, AI, tests, scripts, and documentation folders.

Do not delete existing working functionality without a clear technical reason.

## CORE TECHNOLOGIES

- Python
- FastAPI
- Streamlit
- SQLite
- SQLAlchemy
- Pydantic
- Gemini API
- Groq API
- JWT Authentication
- GitHub

## REQUIRED FEATURES

Implement:

1. Role-based authentication.
2. Admin dashboard.
3. Instructor dashboard.
4. Student dashboard.
5. Course management.
6. Lesson management.
7. Student enrollments.
8. Learning progress tracking.
9. Quiz management.
10. AI content summarization.
11. AI quiz generation.
12. AI answer analysis.
13. AI learning assistant.
14. AI usage monitoring.
15. Automated tests.
16. Deployment-ready configuration.

## ARCHITECTURE REQUIREMENTS

- Use a modular FastAPI backend.
- Use Streamlit as the frontend.
- Use SQLAlchemy for database access.
- Use Pydantic for request and response validation.
- Use environment variables for secrets.
- Separate AI providers using a common interface.
- Apply authorization on the backend.
- Keep database operations out of Streamlit.
- Design the application for future PostgreSQL migration.

## UI REQUIREMENTS

Create a modern educational SaaS interface.

Use:

- Professional dashboard layouts
- Consistent spacing
- Clear navigation
- Role-based menus
- Course cards
- Progress indicators
- Charts
- AI chat interface
- Loading states
- Error states
- Accessible form labels

Avoid unnecessary visual complexity.

## SECURITY REQUIREMENTS

- Never hardcode API keys.
- Never commit .env files.
- Hash passwords securely.
- Validate all user inputs.
- Protect private API endpoints.
- Prevent unauthorized course modifications.
- Prevent cross-user data access.
- Handle AI provider errors safely.
- Do not expose internal stack traces to users.

## DEVELOPMENT WORKFLOW

Before writing code:

1. Inspect the existing repository.
2. Identify existing features.
3. Identify missing features.
4. Detect compatibility risks.
5. Propose a development plan.

Then implement the project phase by phase.

For each phase:

1. Explain the objective.
2. Identify files to create or modify.
3. Implement the functionality.
4. Add appropriate tests.
5. Run available checks.
6. Report results.
7. Continue only after the current phase is validated.

Do not generate the entire application as one uncontrolled code change.

## DEFINITION OF DONE

The project is complete only when:

- Users can register and log in.
- Roles are enforced.
- Instructors can create and manage courses.
- Students can enroll in courses.
- Lessons can be completed.
- Progress is calculated correctly.
- Quizzes can be taken and scored.
- AI features work with configured providers.
- API keys remain secure.
- Main tests pass.
- Frontend communicates with backend.
- Documentation is complete.
- Deployment configuration is ready.
- The live demo is verified.

## FIRST TASK

Start by inspecting the existing project files.

Do not immediately rewrite the project.

Provide:

1. Current architecture analysis.
2. Existing functionality inventory.
3. Missing functionality inventory.
4. Recommended file changes.
5. Phase 1 implementation plan.

After this analysis, begin Phase 1 only.

---

# 20. MVP VE GELECEK SÜRÜMLER

## MVP — Version 1.0

Zorunlu özellikler:

- Authentication
- Rol bazlı yetkilendirme
- Kurs yönetimi
- Ders yönetimi
- Öğrenci kayıtları
- İlerleme takibi
- Quiz sistemi
- AI özetleme
- AI quiz üretimi
- AI cevap analizi
- AI öğrenme asistanı
- Streamlit dashboard
- FastAPI backend
- SQLite
- GitHub
- Deployment

## Version 1.1

Gelişmiş özellikler:

- Kurs tamamlama sertifikası
- Kurs yorumları
- Kurs puanlama
- Bildirim sistemi
- Eğitmen performans raporları
- AI sohbet geçmişi
- Gelişmiş arama

## Version 2.0

İleri seviye özellikler:

- PostgreSQL
- Redis caching
- RAG destekli ders asistanı
- PDF içerik analizi
- Kişiselleştirilmiş kurs önerileri
- Gelişmiş öğrenme analitiği
- Çoklu dil desteği
- Kurumsal organizasyon yönetimi

Bu özellikler MVP tamamlanmadan eklenmemelidir.

---

# 21. PROJE BAŞARI KRİTERLERİ

Projenin başarılı kabul edilmesi için:

- Sistem yerel ortamda çalışmalıdır.
- Kullanıcı kayıt ve giriş işlemleri güvenli olmalıdır.
- Üç rol doğru çalışmalıdır.
- Kurs ve ders yönetimi tamamlanmalıdır.
- Öğrenci ilerlemesi doğru hesaplanmalıdır.
- Quiz sistemi çalışmalıdır.
- AI özellikleri gerçek API entegrasyonuyla çalışmalıdır.
- API anahtarları korunmalıdır.
- Arayüz tutarlı ve kullanılabilir olmalıdır.
- Kritik testler başarılı olmalıdır.
- GitHub dokümantasyonu tamamlanmalıdır.
- Deployment sonrası temel senaryolar doğrulanmalıdır.

## Nihai Demo Senaryosu

1. Admin sisteme giriş yapar.
2. Eğitmen hesabı hazırlanır.
3. Eğitmen yeni kurs oluşturur.
4. Kursa dersler ekler.
5. AI ile quiz oluşturur.
6. Quiz sorularını kontrol eder.
7. Kursu yayınlar.
8. Öğrenci sisteme kayıt olur.
9. Öğrenci kursa kaydolur.
10. Ders içeriğini okur.
11. AI ile ders özeti oluşturur.
12. AI asistana soru sorar.
13. Dersi tamamlar.
14. Quiz çözer.
15. Sonucunu görüntüler.
16. Dashboard üzerinden ilerlemesini takip eder.
17. Admin sistem istatistiklerini görüntüler.

Bu senaryo uçtan uca başarıyla çalıştığında proje, portföyde gösterilebilecek bütünlüklü bir AI destekli LMS ürünü haline gelmiş olacaktır.

---

# 22. SONUÇ

AI-Powered LMS projesi, temel bir Python kurs yönetim uygulamasından gerçek ürün mimarisine sahip, yapay zeka servisleriyle entegre edilmiş, rol tabanlı ve genişletilebilir bir eğitim platformuna dönüşecektir.

Projenin temel yaklaşımı:

**Önce çalışan LMS, ardından güvenli AI entegrasyonu, sonrasında profesyonel arayüz, test ve deployment.**

Bu yaklaşım sayesinde proje yalnızca bir yapay zeka demosu değil; kullanıcı, kurs, ders, quiz, öğrenme ilerlemesi ve AI yeteneklerini tek bir sistemde birleştiren profesyonel bir yazılım portföy projesi olacaktır.

**END OF PROJECT MASTER PLAN**