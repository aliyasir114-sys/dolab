# نسخة دولاب التجريبية الداخلية (الإخطار #103)

**للعرض والتجربة الداخلية فقط، ببيانات تجريبية.** لا تُستعمل صور أو بيانات أشخاص حقيقيين. ليست staging ولا إطلاقاً:
- لا نسخ احتياطي؛
- لا ضمانات حذف مثبتة (اختبار B7 لم يُجرَ)؛
- البريد غير موصول، فلا استعادة لكلمة المرور.

الإعداد: بيئة `development`، وSQLite، والصور وسجل الحذف على قرص محلي داخل حاوية Docker.

ما يمكن تجربته:
- إنشاء حساب والدخول؛
- الدولاب، وإضافة قطعة وصورها، وبطاقة القطعة؛
- الملف الشخصي؛
- التصدير؛
- حذف الحساب.

كل ذلك بالعربية والإنجليزية.

---

## أولاً: على جهازك

**تحتاج:** Docker Desktop (Windows أو macOS) أو Docker على Linux، وGit.

1. انسخ المستودع وادخل مجلد العرض:
   ```
   git clone https://github.com/aliyasir114-sys/dolab.git
   cd dolab/demo
   ```
2. أنشئ ملف الإعداد `.env` بسر عشوائي. على macOS أو Linux:
   ```
   printf 'DEMO_JWT_SECRET=%s\n' "$(python3 -c 'import secrets; print(secrets.token_urlsafe(48))')" > .env
   ```
   على Windows، أنشئ الملف `demo/.env` بسطر واحد: `DEMO_JWT_SECRET=` ثم أي نص عشوائي طويل.
3. شغّل:
   ```
   docker compose -f docker-compose.yml -f docker-compose.local.yml up -d --build
   ```
   أول مرة تأخذ بضع دقائق لبناء الصورتين.
4. افتح **http://localhost:3000** في Chrome أو Firefox. Safari قد يرفض كوكي الجلسة الآمن على `http://localhost`، فلا يبقى الدخول؛ لم يُختبر.

**الإيقاف:**
```
docker compose -f docker-compose.yml -f docker-compose.local.yml down
```
البيانات تبقى للمرة القادمة. لحذفها كلها، أضف `-v` إلى الأمر.

---

## ثانياً: على الإنترنت (خادم واحد على AWS)

**ينشئه Ali بحسابه**؛ وكلاء الكود لا يصلون إلى حساب AWS. الموقع كله خلف **اسم مستخدم وكلمة مرور**، ولا يظهر في محركات البحث. شارك كلمة المرور مع الفريق فقط.

### 1. أنشئ الخادم (EC2)
1. في AWS Console: EC2 ← **Launch instance**.
2. الإعدادات:

   | الحقل | القيمة |
   |---|---|
   | Name | `dolab-demo` |
   | AMI | Ubuntu Server 24.04 LTS |
   | Instance type | `t3.small` (نحو 15 دولاراً في الشهر إن بقي يعمل؛ أوقفه حين لا تحتاجه) |
   | Key pair | أنشئ واحداً واحفظه |
   | Storage | 20 GiB |
   | Region | الأقرب للفريق، مثل `me-central-1` (الإمارات) أو `eu-central-1` (فرانكفورت) |

3. **Network settings ← Security group**، ثلاث قواعد:

   | المنفذ | المصدر |
   |---|---|
   | SSH (22) | **My IP** فقط |
   | HTTP (80) | Anywhere، لشهادة HTTPS |
   | HTTPS (443) | Anywhere |

4. **ثبّت عنوان الخادم:** EC2 ← Elastic IPs ← Allocate، ثم Associate مع `dolab-demo`، وانسخ هذا العنوان، مثل `3.120.45.67`.
   - **لماذا:** دونه يتغير العنوان العام بعد كل إيقاف وتشغيل، فيتوقف الاسم `sslip.io` عن الوصول. وعنوان الـAPI مثبّت داخل صورة الموقع، فيحتاج تعديل `DEMO_DOMAIN` وإعادة البناء.
   - **التكلفة:** العنوان الثابت مجاني ما دام مرتبطاً بخادم يعمل، وبتكلفة صغيرة حين يكون الخادم موقوفاً.
   - **البديل:** نطاق حقيقي يشير إلى الخادم.

### 2. جهّز الخادم
اتصل به بـSSH، ثم:
```
sudo apt-get update && sudo apt-get install -y docker.io docker-compose-v2 git
sudo usermod -aG docker ubuntu
```
اخرج من SSH (`exit`) ثم اتصل من جديد، ليصبح Docker متاحاً دون `sudo`. ثم:
```
git clone https://github.com/aliyasir114-sys/dolab.git && cd dolab/demo
```

### 3. الإعداد
1. أنشئ تجزئة كلمة المرور. اختر كلمة مرور قوية:
   ```
   docker run --rm caddy:2 caddy hash-password --plaintext 'كلمة-المرور'
   ```
2. أنشئ `demo/.env` من `demo/.env.example`، وأزل `# ` من أول أسطر قسم «Online only»، ثم املأ:
   - **`DEMO_JWT_SECRET`:** نص عشوائي طويل.
   - **`DEMO_DOMAIN`:** نطاقك إن وُجد. وإلا عنوان الخادم مع `sslip.io`، مثل `3.120.45.67.sslip.io`. هذا الاسم يشير إلى العنوان نفسه، ويسمح بشهادة HTTPS دون شراء نطاق.
   - **`DEMO_PASSWORD_HASH`:** التجزئة من الخطوة 1، بين علامتي اقتباس مفردتين `'...'`.

### 4. التشغيل
```
docker compose -f docker-compose.yml -f docker-compose.online.yml up -d --build
```
افتح `https://<DEMO_DOMAIN>`، وأدخل اسم المستخدم (`dolab` افتراضياً) وكلمة المرور.

**التحديث بعد تغييرات جديدة:**
```
git pull && docker compose -f docker-compose.yml -f docker-compose.online.yml up -d --build
```

### 5. بعد العرض
- **للإيقاف المؤقت:** Stop instance. البيانات تبقى، والعنوان الثابت يبقى كما هو. التكلفة صغيرة: القرص والعنوان الثابت.
- **للحذف النهائي:** Terminate instance، ثم Release للعنوان الثابت. يحذف الخادم وكل بياناته التجريبية.

---

## لماذا هذا الإعداد آمن لعرض داخلي
- **منفذ واحد مكشوف:** Caddy فقط، على 80 و443. الخادم والموقع غير مكشوفين، وCaddy يوجّه `/v1` و`/health` إلى الخادم والباقي إلى الموقع.
- **كلمة مرور على كل شيء، وHTTPS تلقائي** من Let's Encrypt.
- **لا تزوير لعنوان الزائر:** الخادم لا يثق بعنوان الزائر الممرَّر إلا من عنوانين ثابتين: موقع العرض (`172.30.0.10`) وCaddy (`172.30.0.11`). لا يثق بالجهاز المضيف، ولا ببقية الشبكة.
- **لا أسرار في المستودع:** `demo/.env` لا يُرفع إلى Git.

## ما ليس في هذه النسخة
- Android (الخطوة G).
- المزامنة (الخطوة D).
- البريد عبر Amazon SES.
- PostgreSQL وS3، ومهام الحذف والمطابقة، والنسخ الاحتياطي.

هذه كلها في staging بعد E وG، بقرار Ali.
