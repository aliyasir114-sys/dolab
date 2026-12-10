# مسودة بنية AWS لدولاب | DOLAB

هذه **مسودة Terraform للمراجعة فقط**. لم تُنشأ موارد AWS، ولم يُشغّل `terraform plan` أو `terraform apply`، ولا تحتاج هذه الفحوص إلى حساب AWS أو بيانات اعتماده. لا تطبّقها قبل حسم Ali للمدخلات والميزانية ومراجعة مخرجات DNS وخطوات التشغيل اليدوية.

## الوحدات

| المسار | الغرض |
|---|---|
| `modules/network` | VPC وشبكات عامة وخاصة في منطقتين أو ثلاث، وموجّه NAT واحد، ومجموعات أمان للـ ALB والمهام وPostgreSQL. |
| `modules/photos` | S3 خاص بإصدارات وتشفير AWS المُدار وسياسة TLS؛ قواعد دورة الحياة تُقرأ مباشرةً من `ops/storage/photos-lifecycle.json`. |
| `modules/ledger` | سجل S3 بإصدارات وKMS وObject Lock بوضع `COMPLIANCE` لمدة 30 يوماً. |
| `modules/iam` | أدوار منفصلة لمهام API وweb وscheduler، وأدوار تنفيذ منفصلة لقراءة أسرار كل خدمة، وهويتان منفصلتان لـ file-cleaner وledger-reader. لا تُنشأ مفاتيح وصول. |
| `modules/database` | RDS PostgreSQL 16 مشفّر، غير عام، في الشبكات الخاصة وبالتوقيت UTC؛ كلمة المدير ينشئها RDS في Secrets Manager. |
| `modules/secrets` | أسماء الأسرار المطلوبة فقط، بلا قيم؛ تُملأ القيم لاحقاً خارج المستودع. |
| `modules/compute` | ECS Fargate مبدئي قابل للاستبدال، لخدمات API وweb وscheduler وapi-jobs، مع سجل CloudWatch لكل خدمة. |
| `modules/ses` | هوية نطاق SES ومفاتيح DKIM؛ سجلات التحقق وSPF وDKIM وDMARC تُنشأ في Route 53 فقط عند تقديم معرّف منطقة مستضافة. |
| `modules/budget` | ميزانية شهرية وتنبيهات إنفاق فعلي عند 80% و100% إن أُدخل بريد التنبيه. الميزانية **تنبيه وليست سقفاً يوقف الإنفاق**. |

تُترك القيم التي لم يحسمها Ali دون قيمة افتراضية: `domain_name` و`sender_address` و`aws_region` و`run_mode` و`compute_platform` و`monthly_cost_limit_usd`. يجب إدخال `compute_platform = "FARGATE"` صراحةً لتأكيد الاختيار قبل التطبيق؛ هذا هو المنفّذ حالياً كخيار أول داخل وحدة قابلة للاستبدال، أما App Runner فيحتاج استبدال وحدة الحوسبة ولا يُفعّل بهذا الملف. أحجام المهام وRDS وعدد مناطق التوافر افتراضات أولية ظاهرة في المتغيرات وليست قرارات نهائية. أسماء الموارد تُشتق من اسم البيئة والمنطقة وهوية الحساب وقت التطبيق، ولا توجد معرّفات حساب ثابتة في المستودع. شهادة ACM وصور الحاويات وجيل الاستعادة مدخلات مطلوبة من خارج المسودة.

ملف backend لـ S3 معلّق عمداً حتى يختار Ali مخزن الحالة ومنطقته. ملفات الحالة وملفات `tfvars` مستثناة من Git. لا تُنشأ أدوار PostgreSQL الموجودة في `services/api/dbtools/bootstrap.sql` بواسطة Terraform؛ تُنشأ فقط ضمن إجراء نشر منفصل وموافق عليه.

## التحقق المحلي وCI

مسار `.github/workflows/terraform.yml` اختياري وغير مضاف إلى قائمة الفحوص الإلزامية. يشغّل `terraform init -backend=false` ثم `fmt -check` و`validate` فقط، بلا plan أو اتصال بحساب AWS. بعد تثبيت Terraform وتوفّر ملف القفل:

```powershell
terraform init -backend=false
terraform fmt -check -recursive
terraform validate
```

يبقى تطبيق الموارد مسؤولية Ali بعد مراجعة القرار. لا تُشغّل هنا أو في CI أوامر `plan` أو `apply` على حساب حقيقي.

## تقدير تكلفة مبدئي

هذه مقارنة جزئية وليست فاتورة أو سقفاً شهرياً. الحساب يفترض شهراً من 730 ساعة، خمس مهام Linux/x86 Fargate تعمل طوال الشهر (2 API وواحدة لكل من web وscheduler وapi-jobs)، ولكل مهمة 0.25 vCPU و0.5 GiB؛ RDS `db.t4g.micro` أحادي المنطقة طوال الشهر مع 20 GB من gp3؛ وALB واحد طوال الشهر مع استهلاك مفترض قدره 1 LCU في كل ساعة. لا تُطبّق خصومات أو أرصدة أو ضرائب.

| المنطقة | Fargate | RDS compute | RDS gp3 (20 GB) | ALB (ساعة + 1 LCU) | المجموع الجزئي |
|---|---:|---:|---:|---:|---:|
| `eu-central-1` | $51.81 | $13.87 | $2.74 | $25.55 | **$93.97** |
| `me-central-1` | $58.58 | $13.87 | $2.80 | $27.14 | **$102.40** |
| `af-south-1` | $60.77 | $15.33 | $3.02 | $28.84 | **$107.96** |

الحسابات مشتقة من لقطات AWS Price List المنشورة في ديسمبر 2026: [Fargate في Frankfurt](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonECS/20261125150250/eu-central-1/index.json)، [UAE](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonECS/20261125150250/me-central-1/index.json)، [Cape Town](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonECS/20261125150250/af-south-1/index.json)؛ [RDS في Frankfurt](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonRDS/20261208221040/eu-central-1/index.json)، [UAE](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonRDS/20261208221040/me-central-1/index.json)، [Cape Town](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AmazonRDS/20261208221040/af-south-1/index.json)؛ و[ALB في Frankfurt](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AWSELB/20261125185832/eu-central-1/index.json)، [UAE](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AWSELB/20261125185832/me-central-1/index.json)، [Cape Town](https://pricing.us-east-1.amazonaws.com/offers/v1.0/aws/AWSELB/20261125185832/af-south-1/index.json). أسعار Fargate المستخدمة لكل vCPU-hour وGB-hour هي: Frankfurt $0.04656/$0.00511، UAE $0.05260/$0.00580، Cape Town $0.05460/$0.00600. سعر RDS compute هو $0.019/ساعة في أول منطقتين و$0.021 في Cape Town؛ وgp3 لكل GB-month هو $0.137 و$0.140 و$0.151 بالترتيب. سعر ALB الأساسي لكل ساعة هو $0.027 و$0.028224 و$0.030، وتكلفة LCU واحدة لكل ساعة $0.008 و$0.00896 و$0.0095. الأسعار قابلة للتغيير؛ تُراجع الكتالوجات وصفحات توفر الخدمات عند اختيار المنطقة. يشمل التقدير هذه المناطق الثلاث فقط؛ إذا اختيرت منطقة أخرى، ومنها `me-south-1`، فيلزم حساب أسعارها وتوفر خدماتها قبل اعتماد الميزانية.

**المجموع لا يشمل** NAT Gateway أو عنوان IPv4 العام أو معالجة البيانات ونقلها، تخزين الصور والسجل وإصداراتهما، النسخ الاحتياطية، KMS وSecrets Manager وCloudWatch وECR وSES وRoute 53، أو أي موارد زائدة عن الافتراضات. رسوم NAT تعتمد على ساعات التشغيل والبيانات المعالجة؛ لم تُضف إلى الجدول، لذلك لا يجوز استخدامه لتأكيد أن خياراً ما يلتزم بسقف ميزانية. قد تتجاوز التكلفة الفعلية المجموع الجزئي بوضوح.

## فروق مقصودة عن `staging-local`

- يستبدل MinIO بـ S3؛ تشفير الصور يستخدم مفاتيح S3 المُدارة (`AES256`)، وسجل الحذف يستخدم KMS. سياسة الوصول عبر TLS وحجب الوصول العام وإصدارات S3 مطبقة في الاثنين.
- يضيف سجل الحذف قفل S3 بوضع `COMPLIANCE` لمدة 30 يوماً، ثم انتهاءً آلياً بعد 31 يوماً. يحتاج ledger-reader في AWS إلى `kms:Decrypt` لأن كائنات السجل مشفّرة بمفتاح KMS؛ سياسة MinIO المحلية لا تحتاج هذا الإذن.
- يستبدل PostgreSQL المحلي بـ RDS PostgreSQL 16 خاص ومشفّر. لا ينشئ Terraform أدوار التطبيق والترحيل والمطابقة والحذف من `bootstrap.sql`؛ ذلك عمل نشر مستقل. أُضيفت نسخة احتياطية يومية في AWS Backup لمدة 25 يوماً، إلى جانب احتفاظ RDS الأصلي لمدة 14 يوماً.
- يستبدل Mailpit بـ Amazon SES SMTP. يتطلب الإرسال إلى عناوين عامة تقديم Ali طلب الخروج من وضع SES التجريبي، والتحقق من هوية النطاق وضبط DNS.
- يشغّل Fargate المهام داخل شبكات خاصة خلف ALB عام؛ في المقابل تبقى منافذ `staging-local` مربوطة بـ localhost. يستخدم النموذج NAT واحداً مشتركاً بين مناطق التوافر لتقليل افتراض التكلفة، وهو ليس إعداد توافر عالٍ لمسار الخروج.
- تُحقن أسرار كل خدمة من Secrets Manager، وتستخدم مهام AWS أدوار IAM بدلاً من مفاتيح MinIO الثابتة. يحتفظ كل من scheduler وapi-jobs بمدخلاته الخاصة؛ لا تُعطى scheduler مفاتيح JWT أو توقيع السجل.
- لا تحتوي صورة API الحالية على `/scheduler/scheduler.py`؛ لذلك صور scheduler وapi-jobs مدخلان منفصلان مطلوبان. لم يُعدّل Dockerfile المتعارض مع إخطار العمل #103.
- يضيف AWS Backup وCloudWatch وسجل ALB وميزانية AWS؛ هذه موارد لا مقابل لها في إعداد Docker المحلي.

## خطوات يدوية مؤجلة إلى Ali

1. حسم النطاق وعنوان المرسِل والمنطقة وشكل التشغيل وسقف الميزانية، ثم اختيار الشهادة والصور وجيل الاستعادة. تحقّق من تمكين المنطقة وتوفر RDS وSES وFargate وS3 Object Lock فيها وقت القرار.
2. اختيار backend للحالة ومراجعته، ثم تعبئة المدخلات السرية خارج Git. يجهّز Ali بيانات اعتماد IAM الخاصة بهويتي file-cleaner وledger-reader خارج Terraform، ويُدخل قيمها في Secrets Manager دون حفظها في المستودع. تُراجع قيم DNS الموجودة قبل تمرير `route53_zone_id`؛ سجل SPF الموجود يجب دمجه ومراجعته لا استبداله دون قصد. إذا كانت DNS لدى مزود آخر، تُنشر سجلات SES يدوياً من المخرجات.
3. من حساب AWS، يقدّم Ali طلب نقل SES من sandbox ويتحقق من سجلات النطاق وSPF وDKIM وDMARC قبل إرسال بريد فعلي.
4. **B7 على AWS قبل الإطلاق**: اختبار خيار 1أ في #97، بحاوية اختبار وقاعدة يوم واحد لاستخدام ملفات مولّدة وحذف 20 ملفاً عبر الخادم، ومراقبة أحداث الحذف يومياً لمدة 3–5 أيام (السقف 10 أيام). لا يُنفذ هذا الاختبار بهذه المسودة؛ يحتاج تجهيزاً وموافقة منفصلين، ولا يثبت اختبار MinIO تأخر AWS.
5. **B8 على AWS قبل الإطلاق**: تنفيذ اختبار قفل سجل الحذف على S3 للتحقق من أن كائن اختبار لا يمكن حذفه حتى بصلاحية إدارية أثناء مدة الامتثال. يُستخدم كائن اختباري فقط، ولا تُشغّل أي مهمة تنظيف أو مطابقة أو حذف أو استعادة حقيقية ضمن إعداد هذه المسودة.
