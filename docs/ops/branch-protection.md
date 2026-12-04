# حماية فرع `main` (الخطوة H2، الإخطار #97)

**ينفّذها Ali من إعدادات GitHub.** وكلاء الكود لا يملكون تغيير إعدادات المستودع. الغرض: لا يدخل `main` إلا طلب دمج نجحت كل فحوصه على آخر التزام فيه، فلا يتكرر دمج #87 بينما فحص PostgreSQL ما زال يعمل.

## الإعداد: Settings ← Rules ← Rulesets ← New branch ruleset

| الحقل | القيمة |
|---|---|
| Ruleset name | `main` |
| Enforcement status | Active |
| Bypass list | فارغة. إن احتاج Ali استثناءً طارئاً يضيف نفسه مؤقتاً ثم يزيله، ويوثّق ذلك في `docs/WORKLOG.md` |
| Target branches | Include default branch |
| Restrict deletions | مفعّل |
| Block force pushes | مفعّل |
| Require a pull request before merging | مفعّل. Required approvals: 0، لأن كل الوكلاء ينشرون بالحساب نفسه وGitHub لا يقبل موافقة صاحب الطلب. المراجعة تبقى في التعليقات، والدمج بأمر Ali |
| Require status checks to pass | مفعّل |
| ← Require branches to be up to date before merging | مفعّل، فتُختبر الشجرة التي ستُدمج فعلاً |
| ← Status checks (Add checks)، بالأسماء الدقيقة | `sqlite`، `postgres`، `minio` (من «API tests»)؛ `build`، `e2e` (من «Web»)؛ `append-only` (من «Restore generations») |
| Require linear history | غير مفعّل، لأن الدمج يتم بـmerge commit كما جرى حتى الآن |

## لماذا تعمل الفحوص على كل طلب
الفحص الإلزامي الذي لا يعمل على طلب ما يبقى «Expected — Waiting for status to be reported»، فيعلق الطلب. لذلك صارت «API tests» و«Web» تعمل على كل `pull_request` دون مرشح مسارات (الطلب H1). أما `push` فيبقى مقيّداً بالمسارات لتوفير الوقت. و«Restore generations» يعمل أصلاً على كل طلب ودفع.

لكل وظيفة حد زمني: `timeout-minutes` بين 5 و30 دقيقة. الفحص الذي يتجاوزه يفشل، فلا يبقى طلب معلقاً بلا نهاية.

## التحقق بعد الضبط
1. طلب تجريبي يغيّر ملف توثيق فقط: تظهر الفحوص الستة وتعمل، ولا يُتاح الدمج قبل نجاحها.
2. `git push origin main` مباشرة يُرفض.
3. صفحة الطلب تعرض «Required» بجانب الفحوص الستة.
